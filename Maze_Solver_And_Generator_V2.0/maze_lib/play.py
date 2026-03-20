import cv2
import pygame as pg
import math
from maze_lib.grid_astar import grid_astar, grid_astar_steps
from maze_lib.widget import rectangle_widget

BG_COLOR = (25, 25, 25)
LETTERBOX_COLOR = (255, 255, 255)
TOP_UI_PADDING = 100
BOTTOM_PADDING = 0

DRAW_COLOR = (0, 180, 240)
GEN_START_COLOR = (0, 220, 0)
GEN_END_COLOR = (220, 0, 0)

SEARCH_STEPS_PER_FRAME = 200
PATH_COLOR = (0, 0, 255)
PATH_COLOR_FADED = (0, 0, 255, 140)
PATH_HEAD_COLOR = (0, 200, 255)
VISITED_COLOR = (255, 200, 0, 200)
VISITED_ALPHA_SOLVING = 255
VISITED_ALPHA_DONE = 120

BRUSH_MIN = 3
BRUSH_MAX = 24
BRUSH_DEFAULT = 4

CELL_SIZE = 4


def _surface_to_binary(maze_surface): # returneaza o imagine binara si una pentru display
    rgb = pg.surfarray.array3d(maze_surface)
    rgb = rgb.swapaxes(0, 1)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    _, img_binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY) # Tot ce e mai deschis de gri 127 devine alb, in rest negru
    img_display = cv2.cvtColor(img_binary, cv2.COLOR_GRAY2BGR)
    return img_binary, img_display


def _draw_pill(surface, color, start, end, radius): # deseneaza o linie cu capete rotunjite
    if start == end:
        pg.draw.circle(surface, color, start, radius)
        return
    pg.draw.line(surface, color, start, end, radius * 2)
    pg.draw.circle(surface, color, start, radius)
    pg.draw.circle(surface, color, end, radius)


def get_collision_point(start, end, binary_map):
    """
    Verifica pixelii dintre start si end.
    Returneaza punctul maxim pana la care se poate desena fara a lovi un zid.
    """
    x1, y1 = start
    x2, y2 = end
    
    dist = math.hypot(x2 - x1, y2 - y1)
    if dist == 0:
        return start
    
    # Numarul de pasi de verificare
    steps = int(dist)+1
    if steps == 0: steps = 1
    
    final_pos = start
    
    for i in range(1, steps + 1):
        t = i / steps
        cx = int(x1 + (x2 - x1) * t)
        cy = int(y1 + (y2 - y1) * t)
        
        h, w = binary_map.shape
        # Verificam daca am iesit din imagine
        if not (0 <= cx < w and 0 <= cy < h):
            break
            
        # Verificam daca am lovit un zid 
        if binary_map[cy, cx] == 0:
            return final_pos # ne oprim imediat ce am lovit zidul
            
        final_pos = (cx, cy)
        
    return final_pos


def run_maze_play_game(
    maze_surface,
    start_fullscreen=False,
    windowed_size=None,
    start_marker=None,
    end_marker=None,
):
    img_binary, img_display = _surface_to_binary(maze_surface) # imaginea binara si cea pt afisare
    height, width = img_binary.shape

    pg.init()
    font = pg.font.SysFont(None, 24)

    if windowed_size is None:
        windowed_size = (1000, 800)
    default_windowed_size = windowed_size

    if start_fullscreen: # redimensionari
        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
        is_fullscreen = True
    else:
        screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
        is_fullscreen = False

    pg.display.set_caption("Maze Play")
    clock = pg.time.Clock()

    base_surface = pg.surfarray.make_surface(img_display.swapaxes(0, 1)) # suprafata de baza 

    walls_overlay = base_surface.copy() # suprafata cu ziduri, pastrez doar ce e negru
    walls_overlay.set_colorkey((255, 255, 255)) 
    walls_overlay = walls_overlay.convert_alpha()

    scale_factor = 1.0
    scaled_width = width
    scaled_height = height
    offset_x = 0
    offset_y = 0

    draw_surface = pg.Surface((width, height), pg.SRCALPHA) # suprafata pt desen
    draw_surface.fill((0, 0, 0, 0)) # transparenta

    visited_surface = pg.Surface((width, height), pg.SRCALPHA) #suprafata vizitata (apare cu galben)
    visited_surface_alpha = VISITED_ALPHA_SOLVING
    visited_surface.set_alpha(visited_surface_alpha)

    solution_path = []
    solution_path_screen = []

    def rebuild_solution_path_screen(): # resalvare path pt cand redimensionez fereastra
        nonlocal solution_path_screen
        if solution_path:
            solution_path_screen = [
                (int(point[0] * scale_factor) + offset_x,
                 int(point[1] * scale_factor) + offset_y)
                for point in solution_path
            ]
        else:
            solution_path_screen = []

    def update_view(window_w, window_h): # redimensionare fereastra
        nonlocal scale_factor, scaled_width, scaled_height, offset_x, offset_y
        available_height = max(1, window_h - TOP_UI_PADDING - BOTTOM_PADDING)
        scale_factor = min(
            window_w / width if width else 1.0,
            available_height / height if height else 1.0,
        )
        scaled_width = max(1, int(width * scale_factor))
        scaled_height = max(1, int(height * scale_factor))
        offset_x = (window_w - scaled_width) // 2
        offset_y = TOP_UI_PADDING + (available_height - scaled_height) // 2
        rebuild_solution_path_screen()

    update_view(*screen.get_size())

    btn_back_rect = pg.Rect(0, 0, 0, 0)
    color_normal = (200, 200, 200)
    color_hover = (160, 160, 160)

    mode = "DRAW" #pornesc pe modul draw
    brush_radius = BRUSH_DEFAULT
    drawing = False
    erasing = False
    last_pos = None

    start_pos_img = None
    end_pos_img = None
    solving = False
    solver_steps = None
    path_animating = False
    path_progress = 0
    step_count = 0
    error_message = ""
    error_timer = 0

    def reset_solver_state(clear_visited=False): # reseteaza starea solver-ului
        nonlocal start_pos_img, end_pos_img, solution_path, solution_path_screen
        nonlocal solving, solver_steps, path_animating, path_progress, step_count
        nonlocal visited_surface_alpha
        start_pos_img = None
        end_pos_img = None
        solution_path = []
        solution_path_screen = []
        solving = False
        solver_steps = None
        path_animating = False
        path_progress = 0
        step_count = 0
        visited_surface_alpha = VISITED_ALPHA_SOLVING
        if clear_visited:
            visited_surface.fill((0, 0, 0, 0))
        visited_surface.set_alpha(visited_surface_alpha)

    def save_snapshot(): # salveaza o poza cu starea curenta
        output_path = (
            "Maze_Solver_And_Generator_V2.0/mazes/maze_play.png"
        )
        save_surface = pg.Surface((width, height))
        save_surface.fill(LETTERBOX_COLOR)
        save_surface.blit(base_surface, (0, 0))
        save_surface.blit(visited_surface, (0, 0))
        save_surface.blit(draw_surface, (0, 0))
        
        # Adaugam zidurile in poza salvata
        save_surface.blit(walls_overlay, (0, 0))
        
        if solution_path:
            pg.draw.lines(save_surface, PATH_COLOR, False, solution_path, 2)
            pg.draw.circle(save_surface, PATH_HEAD_COLOR, solution_path[-1], 4)
        if start_marker:
            pg.draw.circle(save_surface, GEN_START_COLOR, start_marker, 5)
        if end_marker:
            pg.draw.circle(save_surface, GEN_END_COLOR, end_marker, 5)
        if start_pos_img:
            pg.draw.circle(
                save_surface, (0, 255, 0), start_pos_img, 4
            )
        if end_pos_img:
            pg.draw.circle(
                save_surface, (255, 0, 0), end_pos_img, 4
            )
        pg.image.save(save_surface, output_path)
        print(f"Saved: {output_path}")

    running = True
    while running:
        window_width, window_height = screen.get_size()
        back_text_w, back_text_h = font.size("BACK")
        btn_w = max(back_text_w + 24, int(window_width * 0.12))
        btn_h = back_text_h + 16
        btn_x = window_width - btn_w - 16
        btn_y = 10
        btn_back_rect = pg.Rect(btn_x, btn_y, btn_w, btn_h)

        for event in pg.event.get():
            if event.type == pg.QUIT: # inchid jocul
                pg.quit()
                exit()
            elif event.type == pg.VIDEORESIZE and not is_fullscreen: # redimensionarea ferestrei
                windowed_size = event.size
                screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                update_view(*windowed_size)
            elif event.type == pg.MOUSEWHEEL: # modific raza brush-ului
                if mode == "DRAW":
                    brush_radius = min(
                        BRUSH_MAX, max(BRUSH_MIN, brush_radius + event.y)
                    )
            elif event.type == pg.KEYDOWN:
                if event.key == pg.K_ESCAPE: # iesim din play
                    running = False
                elif event.key == pg.K_F11: # schimb tipul de fereastra
                    if not is_fullscreen:
                        windowed_size = (window_width, window_height)
                        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
                        is_fullscreen = True
                    else:
                        screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                        is_fullscreen = False
                    update_view(*screen.get_size())
                elif event.key == pg.K_F10: # default window
                    windowed_size = default_windowed_size
                    screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                    is_fullscreen = False
                    update_view(*screen.get_size())
                elif event.key == pg.K_h: # schimb modul de joc
                    mode = "HELP" if mode == "DRAW" else "DRAW"
                    if mode == "DRAW": # resetez solver-ul
                        solving = False
                        solver_steps = None
                        visited_surface.fill((0, 0, 0, 0))
                        visited_surface_alpha = 0
                        visited_surface.set_alpha(visited_surface_alpha)
                elif event.key == pg.K_s: # salvez o poza
                    save_snapshot()
            elif event.type == pg.MOUSEBUTTONDOWN:
                if event.button not in (1, 3): # accept doar click st/dr
                    continue
                if btn_back_rect.collidepoint(event.pos): # apas back si ma duc inapoi
                    running = False
                    continue
                if scale_factor <= 0:
                    continue
                img_pos = None
                mx, my = event.pos
                if (
                    offset_x <= mx < offset_x + scaled_width
                    and offset_y <= my < offset_y + scaled_height
                ):
                    img_pos = (
                        int((mx - offset_x) / scale_factor),
                        int((my - offset_y) / scale_factor),
                    )
                if img_pos is None:
                    continue
                    
                if mode == "DRAW":
                    drawing = True
                    erasing = event.button == 3 #cu click dreapta sterg
                    
                    # Daca incercam sa desenam (nu sa stergem) direct in zid, interzicem
                    if not erasing and img_binary[img_pos[1], img_pos[0]] == 0:
                        drawing = False
                        continue

                    last_pos = img_pos
                    color = (0, 0, 0, 0) if erasing else DRAW_COLOR
                    _draw_pill(draw_surface, color, last_pos, last_pos, brush_radius)
                else:
                    if solving: #nu intrerupem procesul de rezolvare
                        continue
                    if img_binary[img_pos[1], img_pos[0]] == 0: #daca e negru e zid
                        error_message = "ZID! Alege o zona alba."
                        error_timer = pg.time.get_ticks() + 1000
                        continue
                    test_path, _ = grid_astar(
                        img_binary, img_pos, img_pos, screen, scale_factor, CELL_SIZE
                    ) #punctul e accesibil daca exista drum de la el la el insusi
                    if test_path is None:
                        error_message = "INVALID! (In afara dinozaurului)"
                        error_timer = pg.time.get_ticks() + 1000
                        continue
                    if not start_pos_img:
                        start_pos_img = img_pos
                        error_message = ""
                    elif not end_pos_img:
                        end_pos_img = img_pos
                        solution_path = []
                        solution_path_screen = []
                        path_progress = 0
                        path_animating = False
                        step_count = 0
                        error_message = ""
                        visited_surface_alpha = VISITED_ALPHA_SOLVING
                        visited_surface.fill((0, 0, 0, 0))
                        visited_surface.set_alpha(visited_surface_alpha)
                        solver_steps = grid_astar_steps(
                            img_binary, start_pos_img, end_pos_img, CELL_SIZE
                        ) #drumul
                        solving = True
                    else:
                        reset_solver_state(clear_visited=True) # la al treilea click resetez solver-ul
            elif event.type == pg.MOUSEMOTION: # daca misc mouse-ul + modul draw = desenare
                if mode != "DRAW" or not drawing:
                    continue
                if scale_factor <= 0:
                    continue
                mx, my = event.pos
                if not (
                    offset_x <= mx < offset_x + scaled_width
                    and offset_y <= my < offset_y + scaled_height
                ):
                    continue
                
                # Pozitia tinta unde vrea mouse-ul sa ajunga
                target_pos = (
                    int((mx - offset_x) / scale_factor),
                    int((my - offset_y) / scale_factor),
                )
                
                color = (0, 0, 0, 0) if erasing else DRAW_COLOR
                
                if last_pos:
                    if erasing:
                        # La stergere nu ne pasa de ziduri
                        _draw_pill(draw_surface, color, last_pos, target_pos, brush_radius) 
                        last_pos = target_pos
                    else:
                        # Calculam unde se opreste linia daca loveste un zid
                        stop_pos = get_collision_point(last_pos, target_pos, img_binary)
                        
                        _draw_pill(draw_surface, color, last_pos, stop_pos, brush_radius)
                        
                        # Setam ultima pozitie la punctul de impact
                        # Astfel, daca mouse-ul e in zid, linia ramane lipita de marginea lui.
                        last_pos = stop_pos
                        
            elif event.type == pg.MOUSEBUTTONUP: # eliberez mouse-ul
                if event.button in (1, 3):
                    drawing = False
                    last_pos = None

        if solving and solver_steps:
            for _ in range(SEARCH_STEPS_PER_FRAME):
                try:
                    step_type, payload, steps = next(solver_steps) # iau urmatorul pas
                except StopIteration: # am terminat
                    solving = False
                    solver_steps = None
                    break

                step_count = steps
                if step_type == "visit": # desenez cu galben celula vizitata
                    vx, vy = payload
                    pg.draw.circle(
                        visited_surface,
                        VISITED_COLOR,
                        (int(vx), int(vy)),
                        2,
                    )
                elif step_type == "done": # am gasit drumul
                    solution_path = payload # salvam drumul final
                    rebuild_solution_path_screen()
                    path_progress = 0
                    path_animating = True
                    solving = False
                    solver_steps = None
                    error_message = ""
                    visited_surface.fill((0, 0, 0, 0))
                    visited_surface_alpha = 0
                    visited_surface.set_alpha(visited_surface_alpha)
                    break
                elif step_type == "fail":
                    solution_path = []
                    solution_path_screen = []
                    path_progress = 0
                    path_animating = False
                    error_message = "INVALID! Punct inaccesibil."
                    error_timer = pg.time.get_ticks() + 1000
                    start_pos_img = None
                    end_pos_img = None
                    solving = False
                    solver_steps = None
                    visited_surface.fill((0, 0, 0, 0))
                    visited_surface_alpha = 0
                    visited_surface.set_alpha(visited_surface_alpha) # actualizez transparenta
                    break

        if path_animating and solution_path_screen: # actualizez animatia de drum gasit
            path_progress = min(len(solution_path_screen), path_progress + 4)
            if path_progress >= len(solution_path_screen):
                path_progress = len(solution_path_screen)
                path_animating = False

        screen.fill(LETTERBOX_COLOR) # sterg ecranul
        
        if scaled_width == width and scaled_height == height: 
            screen.blit(base_surface, (offset_x, offset_y))
            if visited_surface.get_width() > 0:
                screen.blit(visited_surface, (offset_x, offset_y))
            screen.blit(draw_surface, (offset_x, offset_y))
            
            # Zidurile peste desen
            screen.blit(walls_overlay, (offset_x, offset_y))
            
        else:
            screen.blit(
                pg.transform.smoothscale(base_surface, (scaled_width, scaled_height)),
                (offset_x, offset_y),
            ) 
            if visited_surface.get_width() > 0: 
                visited_scaled = pg.transform.smoothscale(
                    visited_surface, (scaled_width, scaled_height)
                )
                screen.blit(visited_scaled, (offset_x, offset_y))
            draw_scaled = pg.transform.smoothscale( 
                draw_surface, (scaled_width, scaled_height)
            )
            screen.blit(draw_scaled, (offset_x, offset_y))

            # Zidurile scalate peste desen
            walls_scaled = pg.transform.smoothscale(
                walls_overlay, (scaled_width, scaled_height)
            )
            screen.blit(walls_scaled, (offset_x, offset_y))

        if solution_path_screen:
            if path_animating: # daca inca animeaza afisez o parte din drum
                display_path = solution_path_screen[:path_progress]
            else:
                display_path = solution_path_screen
            if len(display_path) > 1:
                if path_animating: 
                    pg.draw.lines(screen, PATH_COLOR, False, display_path, 2)
                else: # daca s-a terminat animatia, afisez cu efect de glow
                    path_overlay = pg.Surface(screen.get_size(), pg.SRCALPHA)
                    pg.draw.lines(
                        path_overlay, PATH_COLOR_FADED, False, display_path, 2
                    )
                    screen.blit(path_overlay, (0, 0))
            if display_path: # desenam capatul drumului
                pg.draw.circle(screen, PATH_HEAD_COLOR, display_path[-1], 4)

        marker_radius = max(2, int(4 * scale_factor)) 
        fixed_marker_radius = max(5, int(7 * scale_factor)) 
        if fixed_marker_radius < 1: fixed_marker_radius = 1
        
        if start_marker: # desenez marker-ul de start
            pg.draw.circle(
                screen,
                GEN_START_COLOR,
                (int(start_marker[0] * scale_factor) + offset_x,
                 int(start_marker[1] * scale_factor) + offset_y),
                fixed_marker_radius,
            )
        if end_marker:  # desenez marker-ul de stop
            pg.draw.circle(
                screen,
                GEN_END_COLOR,
                (int(end_marker[0] * scale_factor) + offset_x,
                 int(end_marker[1] * scale_factor) + offset_y),
                fixed_marker_radius,
            )
        if start_pos_img: # desenez punctul de start ales de utilizator
            pg.draw.circle(
                screen,
                (0, 255, 0),
                (int(start_pos_img[0] * scale_factor) + offset_x,
                 int(start_pos_img[1] * scale_factor) + offset_y),
                marker_radius,
            )
        if end_pos_img: # desenez punctul de stop ales de utilizator
            pg.draw.circle(
                screen,
                (255, 0, 0),
                (int(end_pos_img[0] * scale_factor) + offset_x,
                 int(end_pos_img[1] * scale_factor) + offset_y),
                marker_radius,
            )

        mode_bg = (60, 160, 90) if mode == "DRAW" else (40, 110, 190) # schimb culoarea UI-ului de mod
        mode_label = "MODE: DRAW" if mode == "DRAW" else "MODE: HELP"
        rectangle_widget(
            screen,
            font,
            mode_label,
            (10, 10),
            width=160,
            bg_color=mode_bg,
            text_color=(255, 255, 255),
        )
        if mode == "DRAW":
            hint_text = f"Draw | Wheel size ({brush_radius}) | H: Help | S: Save"
        else:
            hint_text = "Help | Click start/end | H: Draw | S: Save"
        hint_width = min(
            max(font.size(hint_text)[0] + 24, 200),
            max(260, screen.get_width() - 40),
        )
        rectangle_widget(
            screen,
            font,
            hint_text,
            (10, 45),
            width=hint_width,
            bg_color=(220, 220, 220),
            text_color=(0, 0, 0),
        )

        mouse_pos = pg.mouse.get_pos()
        is_hover = btn_back_rect.collidepoint(mouse_pos)
        current_bg = color_hover if is_hover else color_normal # schimb culoarea lui Back daca fac hover
        rectangle_widget(
            screen,
            font,
            "BACK",
            (btn_x, btn_y),
            width=btn_w,
            bg_color=current_bg,
            text_color=(0, 0, 0),
        )

        current_time = pg.time.get_ticks()
        if error_message and current_time < error_timer: # afisez mesaj de eroare
            msg_width = 320
            msg_x = (screen.get_width() - msg_width) // 2
            msg_y = screen.get_height() - 60
            rectangle_widget(
                screen,
                font,
                error_message,
                (msg_x, msg_y),
                width=msg_width,
                bg_color=(200, 50, 50),
                text_color=(255, 255, 255),
            )

        pg.display.flip()
        clock.tick(60) # 60 fps

    return
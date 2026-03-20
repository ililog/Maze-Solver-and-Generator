import cv2
import pygame as pg
from maze_lib.grid_astar import grid_astar, grid_astar_steps
from maze_lib.widget import rectangle_widget
import random

BG_COLOR = (25, 25, 25)
LETTERBOX_COLOR = (255, 255, 255)
SEARCH_STEPS_PER_FRAME = 60
PATH_POINTS_PER_FRAME = 4
VISITED_COLOR = (255, 200, 0, 200)
VISITED_ALPHA_SOLVING = 255
VISITED_ALPHA_DONE = 120
PATH_COLOR = (0, 0, 255)
PATH_HEAD_COLOR = (0, 200, 255)
TOP_UI_PADDING = 100
BOTTOM_PADDING = 100

def run_solver_game(start_fullscreen=False, windowed_size=None, maze_path=None, return_to_edit=False):
    if maze_path:
        filename = maze_path #am primit o imagine specifica
    else:
        filename_nr = random.randint(1, 9)
        filename = (
            "Maze_Solver_And_Generator_V2.0/mazes/maze"
            + str(filename_nr)
            + ".png"
        ) #selecteaza o imagine random din arhiva
    print("Loading Image...")
    maze_img = cv2.imread(filename, cv2.IMREAD_GRAYSCALE) # Load grayscale image
    if maze_img is None:
        print("Error: Image not found.")
        return False
    print("Image Loaded Successfully.")
    _, img_binary = cv2.threshold(maze_img, 127, 255, cv2.THRESH_BINARY) # Binarizarea imaginii
    img_display = cv2.cvtColor(img_binary, cv2.COLOR_GRAY2BGR) # Aceeasi imagine pentru afisare color

    pg.init()
    font = pg.font.SysFont(None, 26) # Font pentru widget-uri
    height, width = img_binary.shape # Dimensiunile imaginii

    TARGET_WIDTH = 1000  # Latimea ferestrei
    TARGET_HEIGHT = 800  # Inaltimea ferestrei

    #Redimensionarea ferestrei
    if windowed_size is None: 
        windowed_size = (TARGET_WIDTH, TARGET_HEIGHT)
    default_windowed_size = windowed_size
    if start_fullscreen:
        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
        is_fullscreen = True
    else:
        screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
        is_fullscreen = False
    pg.display.set_caption("Maze Solver")
    clock = pg.time.Clock()
    window_width, window_height = screen.get_size()

    base_surface = pg.surfarray.make_surface(
        img_display.swapaxes(0, 1)
    ) # Creez suprafata si o convertesc pentru Pygame din OpenCV

    scale_factor = 1.0
    scaled_width = width
    scaled_height = height
    offset_x = 0
    offset_y = 0
    visit_radius = 2
    path_width = 2
    head_radius = 5
    surface = base_surface
    visited_surface = None
    visited_surface_alpha = VISITED_ALPHA_SOLVING
    solution_path = []
    solution_path_screen = []

    #Construim lista cu punctele care fac parte din solutie
    def rebuild_solution_path_screen():
        nonlocal solution_path_screen
        if solution_path:
            solution_path_screen = [
                (int(point[0] * scale_factor) + offset_x,
                 int(point[1] * scale_factor) + offset_y)
                for point in solution_path
            ]
        else:
            solution_path_screen = []

    def update_view(window_w, window_h, preserve_visited=True):
        nonlocal scale_factor, scaled_width, scaled_height, offset_x, offset_y
        nonlocal visit_radius, path_width, head_radius, surface, visited_surface
        nonlocal visited_surface_alpha
        available_height = max(1, window_h - TOP_UI_PADDING - BOTTOM_PADDING)

        scale_factor = min(
            window_w / width if width else 1.0,
            window_h / height if height else 1.0,
        )
        scaled_width = max(1, int(width * scale_factor))
        scaled_height = max(1, int(height * scale_factor))
        offset_x = (window_w - scaled_width) // 2
        offset_y = TOP_UI_PADDING + (available_height - scaled_height) // 2
        if scale_factor != 1.0:
            surface = pg.transform.smoothscale(
                base_surface, (scaled_width, scaled_height)
            )
        else:
            surface = base_surface
        if visited_surface is None or not preserve_visited:
            visited_surface = pg.Surface(
                (scaled_width, scaled_height), pg.SRCALPHA
            ) # Am resetat jocul 
        else:
            visited_surface = pg.transform.smoothscale(
                visited_surface, (scaled_width, scaled_height)
            ) # Scalez suprafata galbena
        visited_surface.set_alpha(visited_surface_alpha)
        visit_radius = max(1, int(2 * scale_factor))
        path_width = max(1, int(2 * scale_factor))
        head_radius = max(2, int(3 * scale_factor))
        rebuild_solution_path_screen()

    update_view(window_width, window_height, preserve_visited=False)

    btn_back_rect = pg.Rect(0, 0, 0, 0)
    btn_edit_rect = pg.Rect(0, 0, 0, 0)
    btn_menu_rect = pg.Rect(0, 0, 0, 0)
    color_normal = (200, 200, 200)
    color_hover = (160, 160, 160)
    back_label = "BACK"

    running = True
    edit_requested = False
    start_pos_img = None
    end_pos_img = None
    solution_path = []
    step_count = 0
    error_message = ""
    error_timer = 0
    solving = False
    solver_steps = None
    solution_path_screen = []
    path_progress = 0
    path_animating = False

    print("Initializare completa.")

    while running:
        window_width, window_height = screen.get_size()
        btn_y = 10
        if return_to_edit:
            edit_text_w, edit_text_h = font.size("EDIT")
            menu_text_w, menu_text_h = font.size("MENU")
            btn_h = max(edit_text_h, menu_text_h) + 16
            edit_w = max(edit_text_w + 24, int(window_width * 0.11))
            menu_w = max(menu_text_w + 24, int(window_width * 0.11))
            gap = 10
            btn_menu_rect = pg.Rect(
                window_width - menu_w - 16, btn_y, menu_w, btn_h
            )
            btn_edit_rect = pg.Rect(
                btn_menu_rect.x - edit_w - gap, btn_y, edit_w, btn_h
            )
        else:
            back_text_w, back_text_h = font.size(back_label)
            btn_w = max(back_text_w + 24, int(window_width * 0.12))
            btn_h = back_text_h + 16
            btn_x = window_width - btn_w - 16
            btn_back_rect = pg.Rect(btn_x, btn_y, btn_w, btn_h)

        for event in pg.event.get():
            if event.type == pg.QUIT:
                pg.quit()
                exit()
            
            elif event.type == pg.VIDEORESIZE and not is_fullscreen: #Redimensionare ecran
                window_width, window_height = event.size
                windowed_size = (window_width, window_height)
                screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                update_view(window_width, window_height, preserve_visited=True)

            elif event.type == pg.KEYDOWN:
                if event.key == pg.K_ESCAPE: # Opresc daca am apasat pe ESC
                    if return_to_edit:
                        edit_requested = True
                    running = False
                elif event.key == pg.K_F11: #F11 - schimb tipul de fereastra
                    if not is_fullscreen:
                        windowed_size = (window_width, window_height)
                        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
                        is_fullscreen = True
                    else:
                        screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                        is_fullscreen = False
                    window_width, window_height = screen.get_size()
                    update_view(window_width, window_height, preserve_visited=True)
                elif event.key == pg.K_F10: #F10 - revine la marimea originala
                    windowed_size = default_windowed_size
                    screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                    is_fullscreen = False
                    window_width, window_height = screen.get_size()
                    update_view(window_width, window_height, preserve_visited=True)

            elif event.type == pg.MOUSEBUTTONDOWN:
                if event.button == 1: # click stanga
                    if return_to_edit:
                        if btn_edit_rect.collidepoint(event.pos):
                            edit_requested = True
                            running = False
                            continue
                        if btn_menu_rect.collidepoint(event.pos):
                            running = False
                            continue
                    elif (btn_back_rect.collidepoint(event.pos)):
                        running = False # Iesim din generator
                        continue
                    if solving:
                        continue

                    if scale_factor <= 0:
                        continue
                    x, y = event.pos
                    if (
                        offset_x <= x < offset_x + scaled_width
                        and offset_y <= y < offset_y + scaled_height
                    ):
                        rel_x = x - offset_x
                        rel_y = y - offset_y
                        img_coords = (
                            int(rel_x / scale_factor),
                            int(rel_y / scale_factor),
                        ) # Convertim coordonatele click-ului inapoi la cele din imaginea originala
                        
                        if img_coords[1] >= height or img_coords[0] >= width: 
                            continue

                        if not start_pos_img:

                            if img_binary[img_coords[1], img_coords[0]] == 0:
                                error_message = "ZID! Alege o zona alba."
                                error_timer = pg.time.get_ticks() + 1000 #se afiseaza eroare 1 secunda
                                print("Clicked on a wall; pick a white area.")
                                continue
                            #vad daca exista un drum de la punct la el insusi. altfel, e inafara dinozaurului
                            test_path, _ = grid_astar(img_binary, img_coords, img_coords, screen, scale_factor, 4) 
                            if test_path is None:
                                error_message = "INVALID! (In afara dinozaurului)"
                                error_timer = pg.time.get_ticks() + 1000 #se afiseaza eroare 1 secunda
                                print("UI Feedback: Outside mask click")
                                continue

                            start_pos_img = img_coords
                            error_message = ""
                            print(f"Start Position Set: {start_pos_img}")
                        elif not end_pos_img:

                            if img_binary[img_coords[1], img_coords[0]] == 0:
                                error_message = "ZID! Alege o zona alba."
                                error_timer = pg.time.get_ticks() + 1000
                                print("Clicked on a wall; pick a white area.")
                                continue
                            #vad daca exista un drum de la punct la el insusi. altfel, e inafara dinozaurului
                            test_path, _ = grid_astar(img_binary, img_coords, img_coords, screen, scale_factor, 4) 
                            
                            if test_path is None:
                                error_message = "INVALID! (In afara dinozaurului)"
                                error_timer = pg.time.get_ticks() + 1000
                                print("Invalid End Position: Outside mask")
                                continue

                            end_pos_img = img_coords
                            print(f"End Position Set: {end_pos_img}")
                            print("Calculating Path...")
                            solution_path = []
                            solution_path_screen = []
                            path_progress = 0
                            path_animating = False
                            step_count = 0
                            error_message = ""
                            visited_surface_alpha = VISITED_ALPHA_SOLVING
                            visited_surface.fill((0, 0, 0, 0))
                            visited_surface.set_alpha(visited_surface_alpha)
                            solver_steps = grid_astar_steps( #contine starea inghetata a algoritmului
                                img_binary, start_pos_img, end_pos_img, 4
                            )
                            solving = True
                        else: # La al treilea click ma pot juca din nou
                            start_pos_img = None
                            end_pos_img = None
                            solution_path = []
                            solution_path_screen = []
                            path_progress = 0
                            path_animating = False
                            step_count = 0
                            solving = False
                            solver_steps = None
                            error_message = ""
                            visited_surface_alpha = VISITED_ALPHA_SOLVING
                            visited_surface.fill((0, 0, 0, 0))
                            visited_surface.set_alpha(visited_surface_alpha)
                            print("Resetting Positions.")

        if solving and solver_steps:
            for _ in range(SEARCH_STEPS_PER_FRAME): #avansam de 60 de ori in logica
                try:
                    step_type, payload, steps = next(solver_steps)
                except StopIteration: #nu mai am ce sa execut
                    solving = False
                    solver_steps = None
                    break

                step_count = steps
                if step_type == "visit":
                    vx, vy = payload
                    pg.draw.circle(
                        visited_surface,
                        VISITED_COLOR,
                        (int(vx * scale_factor), int(vy * scale_factor)),
                        visit_radius,
                    )
                elif step_type == "done": #Am gasit path, il desenez cu albastru
                    solution_path = payload
                    rebuild_solution_path_screen()
                    path_progress = 0
                    path_animating = True
                    solving = False
                    solver_steps = None
                    error_message = ""
                    visited_surface_alpha = VISITED_ALPHA_DONE
                    visited_surface.set_alpha(visited_surface_alpha)
                    print(f"Path found with {steps} nodes.")
                    print("Path Calculation Complete.")
                    break
                elif step_type == "fail": #Nu am gasit path catre un punct inaccesibil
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
                    print("No path found.")
                    print("Path Calculation Complete.")
                    break

        if path_animating and solution_path_screen:
            path_progress = min(
                len(solution_path_screen),
                path_progress + PATH_POINTS_PER_FRAME, # mai adaug cateva puncte la path (4) pe parcurs pt a anima
            )
            if path_progress >= len(solution_path_screen):
                path_progress = len(solution_path_screen)
                path_animating = False

        marker_radius = max(2, int(4 * scale_factor))

        screen.fill(LETTERBOX_COLOR) # Fundalul ecranului
        screen.blit(surface, (offset_x, offset_y)) # Desenez labirintul pe ecran
        screen.blit(visited_surface, (offset_x, offset_y))

        if solution_path_screen:
            if path_animating:
                display_path = solution_path_screen[:path_progress]
            else:
                display_path = solution_path_screen
            if len(display_path) > 1: # Daca sunt cel putin 2 puncte in traseu il desenam
                pg.draw.lines(screen, PATH_COLOR, False, display_path, path_width)
            if display_path:
                head_pos = display_path[-1] #am o bulina care se misca in acelasi timp in care desenez path-ul
                pg.draw.circle(screen, PATH_HEAD_COLOR, head_pos, head_radius)

        if start_pos_img: # Daca pozitia de start e setata
            pg.draw.circle( # Desenez un cerc verde
                screen,
                (0, 255, 0),
                (int(start_pos_img[0] * scale_factor) + offset_x,
                 int(start_pos_img[1] * scale_factor) + offset_y),
                marker_radius,
            )
        if end_pos_img: # Daca pozitia de final e setata
            pg.draw.circle( #desenam un cerc rosu
                screen,
                (255, 0, 0),
                (int(end_pos_img[0] * scale_factor) + offset_x,
                 int(end_pos_img[1] * scale_factor) + offset_y),
                marker_radius,
            )

        # widget cu numarul de pasi si lungimea traseului
        rectangle_widget(screen, font, f"Loop steps: {step_count}", (10, 10))
        rectangle_widget(screen, font, f"Path length: {len(solution_path)}", (195, 10))

        #widget de BACK
        mouse_pos = pg.mouse.get_pos()
        if return_to_edit:
            is_hover_edit = btn_edit_rect.collidepoint(mouse_pos)
            is_hover_menu = btn_menu_rect.collidepoint(mouse_pos)
            rectangle_widget(
                screen,
                font,
                "EDIT",
                (btn_edit_rect.x, btn_edit_rect.y),
                width=btn_edit_rect.width,
                bg_color=color_hover if is_hover_edit else color_normal,
                text_color=(0, 0, 0),
            )
            rectangle_widget(
                screen,
                font,
                "MENU",
                (btn_menu_rect.x, btn_menu_rect.y),
                width=btn_menu_rect.width,
                bg_color=color_hover if is_hover_menu else color_normal,
                text_color=(0, 0, 0),
            )
        else:
            is_hover = btn_back_rect.collidepoint(mouse_pos)
            current_bg = color_hover if is_hover else color_normal
            rectangle_widget(
                screen,
                font,
                back_label,
                (btn_x, btn_y),
                width=btn_w,
                bg_color=current_bg,
                text_color=(0, 0, 0),
            )

        current_time = pg.time.get_ticks()
        if error_message and current_time < error_timer:
            msg_width = 300
            msg_x = (window_width - msg_width) // 2   
            msg_y = window_height - 60                
            
            # Desenam widget-ul de eroare
            rectangle_widget(screen, font, error_message, (msg_x, msg_y), width=msg_width, bg_color=(200, 50, 50), text_color=(255, 255, 255))

        pg.display.flip() # Actualizam ecranul
        clock.tick(60)
    
    return edit_requested

import os
import pygame as pg
from maze_lib.generator import (
    create_filled_outline_from_strokes,
    generate_maze_image_from_outline,
)
from maze_lib.solver import run_solver_game
from maze_lib.widget import rectangle_widget

BG_COLOR = (30, 30, 30)
CANVAS_COLOR = (255, 255, 255)
WALL_COLOR = (0, 0, 0)
TOP_PADDING = 100
DRAW_WIDTH = 600
DRAW_HEIGHT = 600
BORDER_THICKNESS = 8
BRUSH_MIN = 4
BRUSH_MAX = 30
BRUSH_DEFAULT = 6


def run_drawer_game(start_fullscreen=False, windowed_size=None):
    pg.init()
    font = pg.font.SysFont(None, 24)

    if windowed_size is None:
        windowed_size = (1000, 800)
    default_windowed_size = windowed_size
    draw_width = max(260, int(windowed_size[0]))
    draw_height = max(260, int(windowed_size[1] - TOP_PADDING))
    base_width = draw_width
    base_height = draw_height + TOP_PADDING

    if start_fullscreen:
        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
        is_fullscreen = True
    else:
        screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
        is_fullscreen = False
    pg.display.set_caption("Maze Drawer")

    draw_surface = pg.Surface((draw_width, draw_height))

    def reset_canvas():
        draw_surface.fill(CANVAS_COLOR)
        pg.draw.rect(
            draw_surface,
            WALL_COLOR,
            draw_surface.get_rect(),
            BORDER_THICKNESS,
        )

    def draw_border():
        pg.draw.rect(
            draw_surface,
            WALL_COLOR,
            draw_surface.get_rect(),
            BORDER_THICKNESS,
        )

    def draw_pill(surface, color, start, end, radius):
        if start == end:
            pg.draw.circle(surface, color, start, radius)
            return
        pg.draw.line(surface, color, start, end, radius * 2)
        pg.draw.circle(surface, color, start, radius)
        pg.draw.circle(surface, color, end, radius)

    reset_canvas()

    canvas = pg.Surface((base_width, base_height))
    scale_factor = 1.0
    scaled_width = base_width
    scaled_height = base_height
    offset_x = 0
    offset_y = 0

    def update_view(window_w, window_h):
        nonlocal scale_factor, scaled_width, scaled_height, offset_x, offset_y
        scale_factor = min(
            window_w / base_width if base_width else 1.0,
            window_h / base_height if base_height else 1.0,
        )
        scaled_width = max(1, int(base_width * scale_factor))
        scaled_height = max(1, int(base_height * scale_factor))
        offset_x = (window_w - scaled_width) // 2
        offset_y = (window_h - scaled_height) // 2

    def build_button_rects():
        btn_h = font.get_height() + 16
        back_w = max(font.size("BACK")[0] + 24, int(base_width * 0.14))
        done_w = max(font.size("DONE")[0] + 24, int(base_width * 0.14))
        btn_y = 30
        done_x = base_width - done_w - 20
        back_x = done_x - back_w - 12
        back_rect = pg.Rect(back_x, btn_y, back_w, btn_h)
        done_rect = pg.Rect(done_x, btn_y, done_w, btn_h)
        return back_rect, done_rect

    update_view(*screen.get_size())
    btn_back_rect, btn_done_rect = build_button_rects()
    color_normal = (200, 200, 200)
    color_hover = (160, 160, 160)

    drawing = False
    erasing = False
    last_pos = None
    brush_radius = BRUSH_DEFAULT
    error_message = ""
    error_timer = 0
    running = True

    while running:
        window_width, window_height = screen.get_size()

        canvas.fill(BG_COLOR)
        canvas.blit(draw_surface, (0, TOP_PADDING))

        rectangle_widget(
            canvas,
            font,
            f"LMB draw | RMB erase | Wheel size ({brush_radius}) | C clear",
            (10, 30),
            width=420,
            bg_color=(220, 220, 220),
            text_color=(0, 0, 0),
        )
        current_time = pg.time.get_ticks()
        if error_message and current_time < error_timer:
            msg_width = 340
            msg_x = (base_width - msg_width) // 2
            msg_y = base_height - 60
            rectangle_widget(
                canvas,
                font,
                error_message,
                (msg_x, msg_y),
                width=msg_width,
                bg_color=(200, 50, 50),
                text_color=(255, 255, 255),
            )
        elif error_message and current_time >= error_timer:
            error_message = ""

        mouse_pos = pg.mouse.get_pos()
        canvas_mouse = None
        if scale_factor > 0:
            mx, my = mouse_pos
            if (
                offset_x <= mx < offset_x + scaled_width
                and offset_y <= my < offset_y + scaled_height
            ):
                canvas_mouse = (
                    (mx - offset_x) / scale_factor,
                    (my - offset_y) / scale_factor,
                )

        is_hover_back = canvas_mouse and btn_back_rect.collidepoint(canvas_mouse)
        is_hover_done = canvas_mouse and btn_done_rect.collidepoint(canvas_mouse)

        rectangle_widget(
            canvas,
            font,
            "BACK",
            btn_back_rect.topleft,
            width=btn_back_rect.width,
            bg_color=color_hover if is_hover_back else color_normal,
            text_color=(0, 0, 0),
        )
        rectangle_widget(
            canvas,
            font,
            "DONE",
            btn_done_rect.topleft,
            width=btn_done_rect.width,
            bg_color=color_hover if is_hover_done else color_normal,
            text_color=(0, 0, 0),
        )

        if scale_factor != 1.0:
            scaled_canvas = pg.transform.smoothscale(
                canvas, (scaled_width, scaled_height)
            )
        else:
            scaled_canvas = canvas

        screen.fill(BG_COLOR)
        screen.blit(scaled_canvas, (offset_x, offset_y))
        pg.display.flip()

        for event in pg.event.get():
            if event.type == pg.QUIT:
                pg.quit()
                exit()
            elif event.type == pg.VIDEORESIZE and not is_fullscreen:
                window_width, window_height = event.size
                windowed_size = (window_width, window_height)
                screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                update_view(window_width, window_height)
            elif event.type == pg.MOUSEWHEEL:
                brush_radius = min(
                    BRUSH_MAX, max(BRUSH_MIN, brush_radius + event.y)
                )
            elif event.type == pg.KEYDOWN:
                if event.key == pg.K_ESCAPE:
                    running = False
                elif event.key == pg.K_F11:
                    if not is_fullscreen:
                        windowed_size = (window_width, window_height)
                        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
                        is_fullscreen = True
                    else:
                        screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                        is_fullscreen = False
                    window_width, window_height = screen.get_size()
                    update_view(window_width, window_height)
                elif event.key == pg.K_F10:
                    windowed_size = default_windowed_size
                    screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                    is_fullscreen = False
                    window_width, window_height = screen.get_size()
                    update_view(window_width, window_height)
                elif event.key == pg.K_c:
                    reset_canvas()
            elif event.type == pg.MOUSEBUTTONDOWN:
                if event.button not in (1, 3):
                    continue
                if scale_factor <= 0:
                    continue
                cx = (event.pos[0] - offset_x) / scale_factor
                cy = (event.pos[1] - offset_y) / scale_factor
                if not (0 <= cx < base_width and 0 <= cy < base_height):
                    continue
                if btn_back_rect.collidepoint((cx, cy)):
                    running = False
                    continue
                if btn_done_rect.collidepoint((cx, cy)):
                    raw_outline_path = os.path.join(
                        "Maze_Solver_And_Generator_V2.0",
                        "contours",
                        "custom_outline_raw.png",
                    )
                    outline_path = os.path.join(
                        "Maze_Solver_And_Generator_V2.0",
                        "contours",
                        "custom_outline.png",
                    )
                    maze_path = os.path.join(
                        "Maze_Solver_And_Generator_V2.0",
                        "mazes",
                        "custom_maze.png",
                    )
                    outline_surface = draw_surface.copy()
                    pg.draw.rect(
                        outline_surface,
                        CANVAS_COLOR,
                        outline_surface.get_rect(),
                        BORDER_THICKNESS,
                    )
                    pg.image.save(outline_surface, raw_outline_path)
                    if not create_filled_outline_from_strokes(
                        raw_outline_path,
                        outline_path,
                        border_thickness=BORDER_THICKNESS,
                    ):
                        error_message = "Draw a closed outline first."
                        error_timer = pg.time.get_ticks() + 1200
                        continue
                    if not generate_maze_image_from_outline(
                        outline_path,
                        maze_path,
                        difficulty_level="MARE",
                    ):
                        error_message = "Maze generation failed."
                        error_timer = pg.time.get_ticks() + 1200
                        continue
                    wants_edit = run_solver_game(
                        is_fullscreen,
                        windowed_size,
                        maze_path=maze_path,
                        return_to_edit=True,
                    )
                    if wants_edit:
                        if is_fullscreen:
                            screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
                        else:
                            screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                        pg.display.set_caption("Maze Drawer")
                        window_width, window_height = screen.get_size()
                        update_view(window_width, window_height)
                        continue
                    running = False
                    continue
                if cy < TOP_PADDING:
                    continue
                local_x = int(cx)
                local_y = int(cy - TOP_PADDING)
                if not (
                    BORDER_THICKNESS <= local_x < draw_width - BORDER_THICKNESS
                    and BORDER_THICKNESS <= local_y < draw_height - BORDER_THICKNESS
                ):
                    continue
                drawing = True
                erasing = event.button == 3
                last_pos = (local_x, local_y)
                color = CANVAS_COLOR if erasing else WALL_COLOR
                draw_pill(draw_surface, color, last_pos, last_pos, brush_radius)
                draw_border()
            elif event.type == pg.MOUSEMOTION:
                if not drawing:
                    continue
                if scale_factor <= 0:
                    continue
                cx = (event.pos[0] - offset_x) / scale_factor
                cy = (event.pos[1] - offset_y) / scale_factor
                local_x = int(cx)
                local_y = int(cy - TOP_PADDING)
                if not (
                    BORDER_THICKNESS <= local_x < draw_width - BORDER_THICKNESS
                    and BORDER_THICKNESS <= local_y < draw_height - BORDER_THICKNESS
                ):
                    continue
                new_pos = (local_x, local_y)
                color = CANVAS_COLOR if erasing else WALL_COLOR
                if last_pos:
                    draw_pill(draw_surface, color, last_pos, new_pos, brush_radius)
                    draw_border()
                last_pos = new_pos
            elif event.type == pg.MOUSEBUTTONUP:
                if event.button in (1, 3):
                    drawing = False
                    last_pos = None

    return

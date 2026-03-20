import pygame as pg
import cv2
import numpy as np
import random
import os
import sys
from maze_lib.widget import rectangle_widget
from maze_lib.play import run_maze_play_game


# Setam o limita mare pentru recursivitate ca masura de siguranta
sys.setrecursionlimit(10000)

FILE_PATH = 'Maze_Solver_And_Generator_V2.0/contours/'
# Definim culorile folosite
BG_COLOR, WALL_COLOR = (255, 255, 255), (0, 0, 0)
START_COLOR, END_COLOR = (0, 220, 0), (220, 0, 0)

# Padding
TOP_PADDING = 100

# Dificultate -> marimea celulei
DIFFICULTY_MAP = {'MIC': 50, 'MEDIU': 30, 'MARE': 15}


class StrictGridMaze:
    def __init__(self, difficulty, filename):
        self.filename = filename
        # Dimensiunea celulei in functie de dificultate (default mare)
        self.cell_size = DIFFICULTY_MAP.get(difficulty, 15)
        self.w, self.h = 0, 0  # Dimensiunea labirintului

        # Initializam listele pt grila si ziduri
        self.grid, self.walls_to_draw = [], []
        self.start_cell, self.end_cell = None, None  # Celulele de start si final
        # Masca grafica si punctele conturului
        self.cover_surface, self.outline_points = None, []

        self.load_and_generate()  # Pornire proces de generare

    def load_and_generate(self):
        # 1. Procesare Imagine
        # Citim imaginea ca grayscale
        original_img = cv2.imread(self.filename, cv2.IMREAD_GRAYSCALE)
        if original_img is None:
            return

        self.h, self.w = original_img.shape[:2]

        self.visualized_contour = original_img

        _, img_binary = cv2.threshold(
            self.visualized_contour, 127, 255, cv2.THRESH_BINARY)  # Convertim in binar

        # Inversam culorile daca fundalul (colt stanga-sus) e alb
        # deoarece functia findContours cauta obiecte albe pe fundal negru
        mask_input = cv2.bitwise_not(
            img_binary) if img_binary[0, 0] == 255 else img_binary.copy()

        # Gasim conturul extern
        contours, _ = cv2.findContours(
            mask_input, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Umplem masca cu negru si urmeaza sa desenam dinozaurul pe ea
        self.mask_filled = np.zeros_like(img_binary)
        if contours:
            # Luam conturul cu aria maxima
            dino_contour = max(contours, key=cv2.contourArea)
            # Desenam conturul labirintului pe masca
            cv2.drawContours(self.mask_filled, [
                             dino_contour], -1, 255, thickness=cv2.FILLED)

            self.outline_points = []  # Salvam punctele conturului intr-o lista
            for pt in dino_contour:
                self.outline_points.append(tuple(pt[0]))

            self.cover_surface = pg.Surface((self.w, self.h), pg.SRCALPHA)
            # Cream o suprafata alba noua
            self.cover_surface.fill((255, 255, 255, 255))
            # Decupam forma dinozaurului (transparenta). Urmeaza sa o punem peste labirint
            pg.draw.polygon(self.cover_surface, (0, 0, 0, 0),
                            self.outline_points)

        # 2. Initializare Grila
        # Calculăm numărul de coloane și rânduri pe baza dimensiunilor labirintului și a dimensiunii celulei

        # Dimensiunea nucleului pentru eroziune
        kernel_size = max(3, self.cell_size // 2)
        # Nucleu patrat cu care erodez marginea
        kernel = np.ones((kernel_size, kernel_size), np.uint8)

        self.mask_safe = cv2.erode(self.mask_filled, kernel, iterations=1)

        self.cols = self.w // self.cell_size
        self.rows = self.h // self.cell_size
        valid_cells = []

        for r in range(self.rows):
            row_cells = []
            for c in range(self.cols):
                # Calculam centrul celulei
                cx, cy = c * self.cell_size + self.cell_size // 2, r * \
                    self.cell_size + self.cell_size // 2

                # Verificam daca centrul este in interiorul dinozaurului (pe pixel alb)
                is_valid = (0 <= cx < self.w and 0 <= cy <
                            self.h and self.mask_safe[cy, cx] == 255)

                # Definim celula ca un dictionar
                cell = {'r': r, 'c': c, 'x': c * self.cell_size, 'y': r * self.cell_size,
                        'visited': False, 'walls': [True]*4, 'valid': is_valid}
                row_cells.append(cell)
                if is_valid:
                    valid_cells.append(cell)
            self.grid.append(row_cells)  # Adaugam randul in grila

        if not valid_cells:
            return

        # 3. Randomized DFS pentru generarea labirintului

        # Alegem o celula de start apropiata de centrul de greutate al celulelor valide
        avg_r = sum(c['r'] for c in valid_cells) / len(valid_cells)
        avg_c = sum(c['c'] for c in valid_cells) / len(valid_cells)

        # Alegem celula valida care este cea mai aproape de acest centru
        center_cell = min(valid_cells, key=lambda c: (
            c['r'] - avg_r)**2 + (c['c'] - avg_c)**2)

        stack = [center_cell]
        stack[0]['visited'] = True

        while stack:
            curr = stack[-1]  # Celula curenta
            neighbors = []
            # Iteram direct prin datele celor 4 directii
            # Format: (modificare_rand, modificare_col, perete_eu, perete_vecin)
            for dir_lin, dir_col, perete_meu, perete_vecin in [(-1, 0, 0, 2), (0, 1, 1, 3), (1, 0, 2, 0), (0, -1, 3, 1)]:
                lin_vecin, col_vecin = curr['r'] + dir_lin, curr['c'] + dir_col
                if 0 <= lin_vecin < self.rows and 0 <= col_vecin < self.cols:
                    neighbour = self.grid[lin_vecin][col_vecin]
                    # Adaugam in lista doar daca vecinul e valid (in labirint) si nevizitat
                    probabilitate = random.randint(1,50)
                    if neighbour['valid']:
                        if not neighbour['visited']: 
                            neighbors.append((neighbour, perete_meu, perete_vecin))
                        elif probabilitate == 1:
                            neighbors.append((neighbour, perete_meu, perete_vecin))

            if neighbors:
                # Alegem un vecin random, spargem zidurile si il adaugam in stiva
                nxt, perete_meu, perete_vecin = random.choice(neighbors)
                curr['walls'][perete_meu] = False
                nxt['walls'][perete_vecin] = False
                nxt['visited'] = True
                stack.append(nxt)
            else:
                # Dead-end: ne intoarcem daca nu mai avem drum
                stack.pop()

        # 4. Gasire Start/Final & Colectare Ziduri

        connected_cells = []  # Am sa aleg start/final din celulele garantat vizitate
        for c in valid_cells:
            if c['visited']:
                connected_cells.append(c)

        # Daca ceva a mers extrem de prost si nu avem celule, folosim valid_cells
        if not connected_cells:
            connected_cells = valid_cells

        # sortam doar celulele vizitate si alegem prima si ultima ca start si final
        sorted_cells = sorted(connected_cells, key=lambda c: c['r'] + c['c'])
        self.start_cell, self.end_cell = sorted_cells[0], sorted_cells[-1]

        SAFE_DIST = 20 ** 2

        sx = self.start_cell['x'] + \
            self.cell_size // 2  # centrul celulei start
        sy = self.start_cell['y'] + self.cell_size // 2
        ex = self.end_cell['x'] + self.cell_size // 2  # centrul celulei end
        ey = self.end_cell['y'] + self.cell_size // 2

        for r in range(self.rows):
            for c in range(self.cols):
                cell = self.grid[r][c]
                if not cell['valid']:
                    continue

                cx = cell['x'] + self.cell_size // 2  # centrul celulei
                cy = cell['y'] + self.cell_size // 2

                dist_start = (cx - sx)**2 + (cy - sy)**2
                dist_end = (cx - ex)**2 + (cy - ey)**2

                # Daca e in apropiere de Start sau Final, sarim peste desenarea zidurilor
                if dist_start < SAFE_DIST or dist_end < SAFE_DIST:
                    continue

                x, y, sz = cell['x'], cell['y'], self.cell_size
                # Adaugam coordonatele zidurilor ramase (True) in lista de desenare
                if cell['walls'][0]:
                    self.walls_to_draw.append(
                        ((x, y), (x+sz, y)))         # Sus
                if cell['walls'][1]:
                    self.walls_to_draw.append(
                        ((x+sz, y), (x+sz, y+sz)))   # Dreapta
                if cell['walls'][2]:
                    self.walls_to_draw.append(
                        ((x, y+sz), (x+sz, y+sz)))   # Jos
                if cell['walls'][3]:
                    self.walls_to_draw.append(
                        ((x, y), (x, y+sz)))         # Stanga


def get_closest_contour_point(target, points):
    # Returneaza punctul din lista "points" cel mai apropiat de "target"
    # Folosim distanta patratica
    return min(points, key=lambda p: (p[0]-target[0])**2 + (p[1]-target[1])**2)

# formula gasita pe net, nu stiu sa o explic
def _polygon_area(points):
    area = 0.0
    count = len(points)
    for i in range(count):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % count]
        area += x1 * y2 - x2 * y1
    return abs(area) * 2


def generate_random_outline(complexity=10, img_size=(600, 600), margin=10):
    width, height = img_size
    center_x, center_y = width / 2.0, height / 2.0
    min_r = min(width, height) * 0.1 # raza minima
    max_r = min(width, height) * 0.9 # raza maxima
    min_spacing = (2 * np.pi / max(3, complexity)) * 0.2 # se asigura ca punctele nu sunt prea apropiate (20% dintr-o felie)

    for _ in range(20):  # cateva incercari pana iese o forma ok
        angles = []
        attempts = 0
        while len(angles) < complexity:
            if attempts > 2000:
                break
            attempts += 1
            candidate = random.uniform(0, 2 * np.pi) # punct pe cercul trigonometric
            if all(
                abs((candidate - a + np.pi) % (2 * np.pi) - np.pi) > min_spacing 
                for a in angles
            ):
                angles.append(candidate)
        if len(angles) < complexity:
            continue
        angles.sort() # sortam trigonometric

        radii = []
        max_delta = (max_r - min_r)  # cat de mult poate varia distanta de la centru la punct
        for a in angles:
            r = random.uniform(min_r, max_r) # o lungime de raza random
            if radii:
                r_prev = radii[-1]
                if abs(r - r_prev) > max_delta:
                    r = r_prev + max_delta * (1 if r > r_prev else -1)
            radii.append(r)
        if radii:
            r_last = radii[-1]
            if abs(radii[0] - r_last) > max_delta:
                radii[0] = r_last + max_delta * (1 if radii[0] > r_last else -1)

        points = []
        for a, r in zip(angles, radii):
            x = center_x + r * np.cos(a)
            y = center_y + r * np.sin(a)
            x = max(margin, min(width - margin, x))
            y = max(margin, min(height - margin, y))
            points.append((x, y))

        # Smooth pentru a reduce varfurile foarte ascutite -> preluat de pe net sau idk ce a facut
        for _ in range(2):
            smoothed = []
            for i in range(len(points)):
                px, py = points[i]
                nx, ny = points[(i + 1) % len(points)]
                bx, by = points[i - 1]
                smoothed.append(((bx + 2 * px + nx) / 4, (by + 2 * py + ny) / 4))
            points = smoothed

        if _polygon_area(points) >= (min_r * min_r):
            return points

    # in caz ca nu reusesc sa generez ceva, returnez un triunghi
    return [
        (center_x + min_r, center_y),
        (center_x, center_y + min_r),
        (center_x - min_r, center_y),
    ]

def save_points_to_image(points, filename = "tempRand.png", img_size=(600, 600)):
    # Salveaza o lista de puncte intr-o imagine binara
    img = np.zeros((img_size[1], img_size[0]), dtype=np.uint8)
    if len(points) > 1:
        pts = np.array(points, dtype=np.int32).reshape((-1, 1, 2))
        cv2.polylines(img, [pts], isClosed=True, color=255, thickness=3)
        cv2.fillPoly(img, [pts], color=255)
    cv2.imwrite(filename, img)

def get_random_contour_path():
    # returneaza calea catre un fisier contur ales random
    files = [
        name for name in os.listdir(FILE_PATH)
        if name.startswith("contour") and name.endswith(".png")
    ]
    if not files:
        return None
    return os.path.join(FILE_PATH, random.choice(files))

def render_maze_surface(maze):
    #desenarea lapirintului pe o suprafata pygame
    surface = pg.Surface((maze.w, maze.h))
    surface.fill(BG_COLOR)

    for start, end in maze.walls_to_draw:
        pg.draw.line(surface, WALL_COLOR, start, end, 2)

    if maze.cover_surface:
        surface.blit(maze.cover_surface, (0, 0))
    if len(maze.outline_points) > 1:
        pg.draw.lines(surface, WALL_COLOR, True, maze.outline_points, 4)

    return surface


def create_filled_outline_from_strokes(source_path, output_path, border_thickness=0):
    img = cv2.imread(source_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return False

    _, img_binary = cv2.threshold(img, 127, 255, cv2.THRESH_BINARY)
    if border_thickness > 0:
        img_binary[:border_thickness, :] = 255
        img_binary[-border_thickness:, :] = 255
        img_binary[:, :border_thickness] = 255
        img_binary[:, -border_thickness:] = 255

    mask_input = cv2.bitwise_not(img_binary)
    contours, _ = cv2.findContours(
        mask_input, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    if not contours:
        return False

    contour = max(contours, key=cv2.contourArea)
    if cv2.contourArea(contour) < 100:
        return False

    filled = np.full(img_binary.shape, 255, dtype=np.uint8)
    cv2.drawContours(filled, [contour], -1, 0, thickness=cv2.FILLED)
    cv2.imwrite(output_path, filled)
    return True


def generate_maze_image_from_outline(
    outline_path, output_path, difficulty_level="MARE"
):
    pg.init()
    maze = StrictGridMaze(difficulty_level, outline_path)
    if maze.w == 0 or maze.h == 0:
        return False

    canvas = pg.Surface((maze.w, maze.h))
    canvas.fill(BG_COLOR)

    for start, end in maze.walls_to_draw:
        pg.draw.line(canvas, WALL_COLOR, start, end, 2)

    if maze.cover_surface:
        canvas.blit(maze.cover_surface, (0, 0))
    if len(maze.outline_points) > 1:
        pg.draw.lines(canvas, WALL_COLOR, True, maze.outline_points, 4)

    pg.image.save(canvas, output_path)
    start_marker = None
    end_marker = None

    if maze.start_cell and maze.end_cell:
        sx = maze.start_cell['x'] + maze.cell_size // 2
        sy = maze.start_cell['y'] + maze.cell_size // 2
        ex = maze.end_cell['x'] + maze.cell_size // 2
        ey = maze.end_cell['y'] + maze.cell_size // 2

        # lipim punctele de contur 
        if maze.outline_points:
            s_pt = get_closest_contour_point((sx, sy), maze.outline_points)
            e_pt = get_closest_contour_point((ex, ey), maze.outline_points)
            start_marker = (int(s_pt[0]), int(s_pt[1]))
            end_marker = (int(e_pt[0]), int(e_pt[1]))
        else:
            # Daca nu, folosim centrul celulei
            start_marker = (int(sx), int(sy))
            end_marker = (int(ex), int(ey))

    # Returnam punctele de start si finish
    return start_marker, end_marker

def run_generator_game(difficulty_level, start_fullscreen=False, windowed_size=None, is_random_outline=False):
    pg.init()
    def build_marker_positions(current_maze):
        if (
            current_maze.start_cell
            and current_maze.end_cell
            and current_maze.outline_points
        ):
            # plasez punctele de start/stop pe cel mai apropiat punct de contur
            sx = current_maze.start_cell['x'] + current_maze.cell_size // 2
            sy = current_maze.start_cell['y'] + current_maze.cell_size // 2
            ex = current_maze.end_cell['x'] + current_maze.cell_size // 2
            ey = current_maze.end_cell['y'] + current_maze.cell_size // 2
            start_marker = get_closest_contour_point(
                (sx, sy), current_maze.outline_points
            )
            end_marker = get_closest_contour_point(
                (ex, ey), current_maze.outline_points
            )
            return (int(start_marker[0]), int(start_marker[1])), (
                int(end_marker[0]), int(end_marker[1])
            )
        if current_maze.start_cell and current_maze.end_cell:
            return (
                current_maze.start_cell['x'] + current_maze.cell_size // 2,
                current_maze.start_cell['y'] + current_maze.cell_size // 2,
            ), (
                current_maze.end_cell['x'] + current_maze.cell_size // 2,
                current_maze.end_cell['y'] + current_maze.cell_size // 2,
            )
        return None, None
    def get_outline_size(target_window):
        target_w = max(260, int(target_window[0]))
        target_h = max(260, int(target_window[1] - TOP_PADDING))
        return (target_w, target_h)

    def build_random_outline_path(target_window):
        img_size = get_outline_size(target_window)
        random_points = generate_random_outline(complexity=random.randint(4,100), img_size=img_size)
        temp_path = os.path.join(FILE_PATH, "tempRand.png")
        save_points_to_image(random_points, filename=temp_path, img_size=img_size)
        return temp_path

    if is_random_outline:
        # Generez un contur aleator si il salvez intr-un fisier temporar
        target_window = windowed_size or (1000, 800)
        current_filename = build_random_outline_path(target_window)
    else:
        current_filename = get_random_contour_path()
        if current_filename is None:
            print("Generator oprit: Nu exista fisiere contour in director.")
            return
    # Generam labirintul
    maze = StrictGridMaze(difficulty_level, current_filename)
    if maze.w == 0 or maze.h == 0:
        print("Generator oprit: Imagine invalida.")
        return
    maze_surface = render_maze_surface(maze)
    start_marker, end_marker = build_marker_positions(maze)
    base_width = maze.w
    base_height = maze.h + TOP_PADDING

    if windowed_size is None:
        windowed_size = (base_width, base_height)
    default_windowed_size = windowed_size
    if start_fullscreen:
        # Dimensiunea ferestrei e fullscreen
        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
        is_fullscreen = True
    else:
        # Setam dimensiunea ferestrei
        screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
        is_fullscreen = False
    pg.display.set_caption(f"Generator - {difficulty_level}")
    font = pg.font.SysFont(None, 24)
    window_width, window_height = screen.get_size()

    canvas = pg.Surface((base_width, base_height))
    scale_factor = 1.0
    scaled_width = base_width
    scaled_height = base_height
    offset_x = 0
    offset_y = 0

    def update_view(window_w, window_h):  # Calculam dimensiunile daca redimensionez fereastea
        nonlocal scale_factor, scaled_width, scaled_height, offset_x, offset_y
        scale_factor = min(
            window_w / base_width if base_width else 1.0,
            window_h / base_height if base_height else 1.0,
        )
        scaled_width = max(1, int(base_width * scale_factor))
        scaled_height = max(1, int(base_height * scale_factor))
        offset_x = (window_w - scaled_width) // 2
        offset_y = (window_h - scaled_height) // 2

    def rebuild_buttons():  # Calculam pozitia si marimea butoanelor
        back_text_w, _ = font.size("BACK")
        solve_text_w, _ = font.size("SOLVE")
        btn_h = font.get_height() + 16
        back_w = max(back_text_w + 24, int(base_width * 0.12))
        solve_w = max(solve_text_w + 24, int(base_width * 0.12))
        btn_y = 30
        back_x = base_width - back_w - 20
        solve_x = back_x - solve_w - 10
        back_rect = pg.Rect(back_x, btn_y, back_w, btn_h)
        solve_rect = pg.Rect(solve_x, btn_y, solve_w, btn_h)
        return (
            back_x,
            btn_y,
            back_w,
            btn_h,
            back_rect,
            solve_x,
            solve_w,
            solve_rect,
        )

    update_view(window_width, window_height)
    (
        btn_x,
        btn_y,
        btn_w,
        btn_h,
        btn_back_rect,
        btn_solve_x,
        btn_solve_w,
        btn_solve_rect,
    ) = rebuild_buttons()
    color_normal = (200, 200, 200)
    color_hover = (160, 160, 160)

    running = True
    while running:
        window_width, window_height = screen.get_size()
        canvas.fill(BG_COLOR)  # Fundalul ecranului
        tooltip_text = "SPACE: New maze | BACKSPACE: New outline | S: Save"
        tooltip_w = min(
            max(font.size(tooltip_text)[0] + 24, 220),
            max(240, base_width - 40),
        )
        rectangle_widget(
            canvas,
            font,
            tooltip_text,
            (10, 30),
            width=tooltip_w,
            bg_color=(220, 220, 220),
            text_color=(0, 0, 0),
        )  # Widget-ul de meniu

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
        is_hover = canvas_mouse and btn_back_rect.collidepoint(
            canvas_mouse)  # daca sunt deasupra lui Back ii schimb culoarea
        current_bg = color_hover if is_hover else color_normal

        # am un buton Back si unul Solve
        rectangle_widget(canvas, font, "BACK", (btn_x, btn_y),
                         width=btn_w, bg_color=current_bg, text_color=(0, 0, 0))
        is_hover_solve = canvas_mouse and btn_solve_rect.collidepoint(
            canvas_mouse)
        current_bg_solve = color_hover if is_hover_solve else color_normal
        rectangle_widget(canvas, font, "SOLVE", (btn_solve_x, btn_y),
                         width=btn_solve_w, bg_color=current_bg_solve, text_color=(0, 0, 0))

        # 1. Desenam labirintul (adaug padding-ul pentru a nu acoperi meniul)
        canvas.blit(maze_surface, (0, TOP_PADDING))

        # 2. Buline Start/Final
        if len(maze.outline_points) > 0:
            for cell, color in [(maze.start_cell, START_COLOR), (maze.end_cell, END_COLOR)]:
                if cell:
                    cx, cy = cell['x'] + \
                        maze.cell_size//2, cell['y'] + maze.cell_size//2
                    # Le plasam pe cel mai apropiat punct de contur pentru a fi siguri ca sunt vizibile
                    px, py = get_closest_contour_point(
                        (cx, cy), maze.outline_points)
                    pg.draw.circle(canvas, color, (px, py + TOP_PADDING), 7)

        if scale_factor != 1.0:  # redimensionari
            scaled_canvas = pg.transform.smoothscale(
                canvas, (scaled_width, scaled_height)
            )
        else:
            scaled_canvas = canvas

        screen.fill(BG_COLOR)
        screen.blit(scaled_canvas, (offset_x, offset_y))
        pg.display.flip()

        # Gestionare Evenimente
        for event in pg.event.get():
            if event.type == pg.QUIT:
                pg.quit()
                exit()
            elif event.type == pg.VIDEORESIZE and not is_fullscreen:  # redimensionarea ferestrei
                window_width, window_height = event.size
                windowed_size = (window_width, window_height)
                screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                update_view(window_width, window_height)
            elif event.type == pg.MOUSEBUTTONDOWN:  # s-a dat click
                if event.button == 1:  # click stanga
                    if scale_factor <= 0:
                        continue
                    cx = (event.pos[0] - offset_x) / scale_factor
                    cy = (event.pos[1] - offset_y) / scale_factor
                    if 0 <= cx < base_width and 0 <= cy < base_height:
                        if (btn_back_rect.collidepoint((cx, cy))):
                            running = False  # Iesim din generator daca apas Back
                        elif (btn_solve_rect.collidepoint((cx, cy))): #daca apas Solve ma duc in Play Mode
                            run_maze_play_game(
                                maze_surface,
                                is_fullscreen,
                                windowed_size,
                                start_marker=start_marker,
                                end_marker=end_marker,
                            )
                            if is_fullscreen:
                                screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
                            else:
                                screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                            pg.display.set_caption(f"Generator - {difficulty_level}")
                            window_width, window_height = screen.get_size()
                            update_view(window_width, window_height)
                            (
                                btn_x,
                                btn_y,
                                btn_w,
                                btn_h,
                                btn_back_rect,
                                btn_solve_x,
                                btn_solve_w,
                                btn_solve_rect,
                            ) = rebuild_buttons()
            elif event.type == pg.KEYDOWN:
                if event.key == pg.K_ESCAPE:
                    running = False  # Iesim din generator
                elif event.key == pg.K_F11:  # F11 - schimb tipul de fereastra
                    if not is_fullscreen:
                        windowed_size = (window_width, window_height)
                        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
                        is_fullscreen = True
                    else:
                        screen = pg.display.set_mode(
                            windowed_size, pg.RESIZABLE)
                        is_fullscreen = False
                    window_width, window_height = screen.get_size()
                    update_view(window_width, window_height)
                elif event.key == pg.K_F10:  # F10 - revine la marimea originala
                    windowed_size = default_windowed_size
                    screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                    is_fullscreen = False
                    window_width, window_height = screen.get_size()
                    update_view(window_width, window_height)
                elif event.key == pg.K_SPACE:
                    # Regenerare labirint pe acelasi contur
                    maze = StrictGridMaze(difficulty_level, current_filename)
                    maze_surface = render_maze_surface(maze)
                    start_marker, end_marker = build_marker_positions(maze)
                    base_width = maze.w
                    base_height = maze.h + TOP_PADDING
                    canvas = pg.Surface((base_width, base_height))
                    (
                        btn_x,
                        btn_y,
                        btn_w,
                        btn_h,
                        btn_back_rect,
                        btn_solve_x,
                        btn_solve_w,
                        btn_solve_rect,
                    ) = rebuild_buttons()
                    update_view(window_width, window_height)
                elif event.key in (pg.K_BACKSPACE, pg.K_DELETE):
                    # Regenereaza labirintul dar schimba conturul
                    if is_random_outline:
                        current_filename = build_random_outline_path(
                            (window_width, window_height)
                        )
                    else:
                        current_filename = get_random_contour_path() or current_filename
                    maze = StrictGridMaze(difficulty_level, current_filename)
                    maze_surface = render_maze_surface(maze)
                    start_marker, end_marker = build_marker_positions(maze)
                    base_width = maze.w
                    base_height = maze.h + TOP_PADDING
                    canvas = pg.Surface((base_width, base_height))
                    (
                        btn_x,
                        btn_y,
                        btn_w,
                        btn_h,
                        btn_back_rect,
                        btn_solve_x,
                        btn_solve_w,
                        btn_solve_rect,
                    ) = rebuild_buttons()
                    update_view(window_width, window_height)
                elif event.key == pg.K_s:
                    pg.image.save(screen, f"maze_gen_{difficulty_level}.png")
                    print("Salvat!")  # Pot salva imaginea generata

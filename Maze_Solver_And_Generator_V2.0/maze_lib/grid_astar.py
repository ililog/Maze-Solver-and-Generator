import pygame as pg
import heapq
from math import inf, sqrt
import cv2
import numpy as np

STRAIGHT_COST = 1.0
DIAGONAL_COST = 1.41421356237
DIRECTIONS = (
    (0, 1, STRAIGHT_COST),
    (0, -1, STRAIGHT_COST),
    (1, 0, STRAIGHT_COST),
    (-1, 0, STRAIGHT_COST),
    (1, 1, DIAGONAL_COST),
    (1, -1, DIAGONAL_COST),
    (-1, 1, DIAGONAL_COST),
    (-1, -1, DIAGONAL_COST),
) # 8 directii 


def heuristic_diagonal(start, end):
    # distanta dintre doua puncte pe diagonala
    dx = abs(start[0] - end[0])
    dy = abs(start[1] - end[1])
    return sqrt(dx * dx + dy * dy)


def build_walkable_grid(img_binary, cell_size):

    # 1. MASCA DINOZAUR (Sa nu iasa afara)
    walls_white = cv2.bitwise_not(img_binary)
    
    # Inchidem gaurile mari
    kernel_seal = np.ones((35, 35), np.uint8) 
    dino_solid = cv2.morphologyEx(walls_white, cv2.MORPH_CLOSE, kernel_seal)
    
    h, w = dino_solid.shape[:2]
    flood_mask = np.zeros((h+2, w+2), np.uint8)
    mask_red = dino_solid.copy()
    
    cv2.floodFill(mask_red, flood_mask, (0,0), 128)
    mask_red_binary = (mask_red != 128).astype(np.uint8) * 255 #creez o masca cu interiorul dinozaurului alb si exteriorul rosu (unde nu are voie)

    height, width = img_binary.shape
    rows = (height + cell_size - 1) // cell_size # numarul de randuri
    cols = (width + cell_size - 1) // cell_size # numarul de coloane
    grid = [[False] * cols for _ in range(rows)] # matricea de celule
    centers = [[(0, 0)] * cols for _ in range(rows)] # coordonatele centrelor celulelor

    valid_count = 0

    for r in range(rows):
        y_center = min(r * cell_size + cell_size // 2, height - 1)

        for c in range(cols):
            x_center = min(c * cell_size + cell_size // 2, width - 1)

            is_in_dino = (mask_red_binary[y_center, x_center] == 255) #celula de pe masca este alba

            pixel_val = img_binary[y_center, x_center]
            is_white_center = (pixel_val > 200)

            if is_in_dino and is_white_center:
                grid[r][c] = True
                valid_count += 1
            else:
                grid[r][c] = False

            centers[r][c] = (x_center, y_center) # salvam coordonatele centrului
    return grid, centers


def grid_astar_steps(img_binary, start_pos, end_pos, cell_size):
    grid, centers = build_walkable_grid(img_binary, cell_size) # Construim matricea de celule
    rows = len(grid) # numarul de randuri
    cols = len(grid[0]) if rows else 0 # numarul de coloane
    if rows == 0 or cols == 0:
        yield ("fail", None, 0)
        return

    def img_to_cell(pos): #daca functia are o pozitie, identifica celula cell_size * cell_size asociata
        x, y = pos
        c = min(max(x // cell_size, 0), cols - 1) # coloana
        r = min(max(y // cell_size, 0), rows - 1) # rand
        return (c, r)

    def cell_to_img(cell):
        c, r = cell
        return centers[r][c] # returneaza coordonatele pixelilor centrului celulei
    
    start_cell = img_to_cell(start_pos)
    end_cell = img_to_cell(end_pos)
    
    if not start_cell or not end_cell:
        # Eroare
        yield ("fail", None, 0)
        return
    
    start_h = heuristic_diagonal(start_cell, end_cell) # estimarea distantei de la start la final
    open_heap = [(start_h, start_h, 0.0, start_cell)] # (f_cost, h_cost, g_cost, position)
    g_score = {start_cell: 0.0} # costul de la start la start este 0
    came_from = {}
    visited = set()
    steps = 0

    while open_heap:
        f_cost, h_cost, g_cost, current_pos = heapq.heappop(open_heap)

        if current_pos in visited: # Daca am vizitat deja aceasta celula continuam
            continue
        if g_cost != g_score.get(current_pos): # Daca costul nu mai e valid continuam
            continue

        steps += 1
        yield ("visit", cell_to_img(current_pos), steps)
        if current_pos == end_cell: # Daca am ajuns la destinatie reconstruim drumul
            path = [current_pos]
            while current_pos in came_from:
                current_pos = came_from[current_pos]
                path.append(current_pos)
            path.reverse()
            pixel_path = [cell_to_img(cell) for cell in path]
            yield ("done", pixel_path, steps)
            return

        visited.add(current_pos) # marcam celula ca vizitata
        cx, cy = current_pos

        # Coordonatele pixelului curent
        curr_px_x, curr_px_y = centers[cy][cx]

        for dx, dy, move_cost in DIRECTIONS:
            nx, ny = cx + dx, cy + dy
            if nx < 0 or ny < 0 or nx >= cols or ny >= rows: # Daca iesim din matrice
                continue
            if not grid[ny][nx]: # Daca celula nu e walkable
                continue
            
            neighbor_px_x, neighbor_px_y = centers[ny][nx] # coordonatele vecinului

            hit_wall = False
            for t in [0.25, 0.5, 0.75]: #verific 3 puncte aflate intre celula curenta si vecin
                check_x = int(curr_px_x + (neighbor_px_x - curr_px_x) * t)
                check_y = int(curr_px_y + (neighbor_px_y - curr_px_y) * t)
                
                # daca e un zid intre ele, ma opresc
                if img_binary[check_y, check_x] < 220:
                    hit_wall = True
                    break
            
            if hit_wall:
                continue

            if abs(dx) == 1 and abs(dy) == 1: #daca miscarea e pe diagonala
                if not grid[cy][nx] or not grid[ny][cx]: # Daca oricare din vecinii cardinali e ZID, nu e ok
                    continue

            tentative_g = g_cost + move_cost # costul pana la vecin
            neighbor = (nx, ny)
            if tentative_g >= g_score.get(neighbor, inf): # Daca nu e un drum mai bun
                continue

            came_from[neighbor] = current_pos
            g_score[neighbor] = tentative_g
            h = heuristic_diagonal(neighbor, end_cell) # estimarea distantei de la vecin la final
            heapq.heappush(
                open_heap, (tentative_g + h, h, tentative_g, neighbor)
            )

    yield ("fail", None, steps)


def grid_astar(img_binary, start_pos, end_pos, screen, scale_factor, cell_size):
    # Construim grila aici pentru a verifica validitatea punctelor
    grid, centers = build_walkable_grid(img_binary, cell_size)
    
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    if rows == 0 or cols == 0:
        return None, 0

    def img_to_cell_local(pos):
        x, y = pos
        c = min(max(x // cell_size, 0), cols - 1)
        r = min(max(y // cell_size, 0), rows - 1)
        return (c, r)

    # Verificam daca punctele sunt pe o celula valida
    sc = img_to_cell_local(start_pos)
    ec = img_to_cell_local(end_pos)
    
    # Daca Start sau Final sunt pe o zona interzisa, dam eroare 
    if not grid[sc[1]][sc[0]] or not grid[ec[1]][ec[0]]:
        return None, 0

    # Daca punctele sunt valide, pornim cautarea
    last_steps = 0
    # Nota: Aici s-ar putea optimiza refolosind grid-ul deja calculat, dar e ok si asa momentan
    for step_type, payload, steps in grid_astar_steps(
        img_binary, start_pos, end_pos, cell_size
    ):
        last_steps = steps
        if step_type == "done":
            return payload, steps
        if step_type == "fail":
            return None, steps
            
    return None, last_steps
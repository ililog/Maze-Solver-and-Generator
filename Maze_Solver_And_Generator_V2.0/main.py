import pygame as pg
import sys
from maze_lib.solver import run_solver_game
from maze_lib.generator import run_generator_game
from maze_lib.drawer import run_drawer_game
from maze_lib.ui import Button
from maze_lib.ui import ToggleButton
# Configurations
DEFAULT_SIZE = (1000, 800)
BG_COLOR = (30, 30, 30)

def main():
    pg.init()
  
    font = pg.font.SysFont(None, 40) # Font pentru butoane
    windowed_size = DEFAULT_SIZE
    screen = pg.display.set_mode(windowed_size, pg.RESIZABLE) # Ecran principal
    pg.display.set_caption("Maze App - Main Menu") # Titlu fereastra
    is_fullscreen = False
    
    # Definim butoanele
    btn_solver = Button(0, 0, 300, 60, "1. Solver", font)
    btn_generator = Button(0, 0, 300, 60, "2. Generator", font)
    btn_draw = Button(0, 0, 300, 60, "3. Draw", font)
    
    # Butoane sub-meniu generator (ascunse initial)
    btn_mic = Button(0, 0, 300, 60, "Nivel Mic", font)
    btn_mediu = Button(0, 0, 300, 60, "Nivel Mediu", font)
    btn_mare = Button(0, 0, 300, 60, "Nivel Mare", font)
    btn_back = Button(0, 0, 300, 60, "Back", font)
    btn_random_outline = ToggleButton(0, 0, 300, 60, "Contur Aleator", "Contur Fix", font)
    def layout_buttons(window_w, window_h):
        #Calculam coordonatele butoanelor relativ la dimensiunile ecranului
        btn_w = max(240, int(window_w * 0.5)) #50% din latimea ecranului
        btn_w = min(btn_w, max(140, window_w - 40))
        btn_h = max(50, int(window_h * 0.09)) #9% din inaltimea ecranului
        btn_h = min(btn_h, max(36, window_h - 40))
        gap = max(12, int(btn_h * 0.35)) #35% din inaltimea unui buton

        def place(buttons):
            total_h = len(buttons) * btn_h + (len(buttons) - 1) * gap #inaltime grup butoane
            start_y = max(20, (window_h - total_h) // 2) # centrare verticala
            x = (window_w - btn_w) // 2 #centrare orizontala
            for i, btn in enumerate(buttons):
                btn.rect = pg.Rect(x, start_y + i * (btn_h + gap), btn_w, btn_h)

        place([btn_solver, btn_generator, btn_draw])
        place([btn_random_outline, btn_mic, btn_mediu, btn_mare, btn_back])

    running = True 
    menu_state = "MAIN" # Poate fi "MAIN" sau "DIFFICULTY"

    print("App Started.")

    while running:
        window_w, window_h = screen.get_size()
        layout_buttons(window_w, window_h)

        screen.fill(BG_COLOR)

        if menu_state == "MAIN":
            btn_solver.draw(screen)
            btn_generator.draw(screen) 
            btn_draw.draw(screen) # Am desenat butoanele principale
        elif menu_state == "DIFFICULTY":
            btn_random_outline.draw(screen)
            btn_mic.draw(screen)
            btn_mediu.draw(screen)
            btn_mare.draw(screen)
            btn_back.draw(screen) # Am desenat butoanele de dificultate
    
        pg.display.flip() # Actualizam ecranul

        for event in pg.event.get(): 
            if event.type == pg.QUIT:
                running = False
            elif event.type == pg.VIDEORESIZE and not is_fullscreen: #redimensionarea ferestrei
                windowed_size = event.size
                screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
            elif event.type == pg.KEYDOWN:
                if event.key == pg.K_F11: #F11 - schimb tipul de fereastra
                    if not is_fullscreen:
                        windowed_size = screen.get_size()
                        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
                        is_fullscreen = True
                    else:
                        screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                        is_fullscreen = False
                elif event.key == pg.K_F10: #F10 - revine la marimea originala
                    windowed_size = DEFAULT_SIZE
                    screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                    is_fullscreen = False
            
            # Verificam click-urile
            if menu_state == "MAIN":
                if btn_solver.is_clicked(event): # Daca apas pe butonul Solver
                    run_solver_game(is_fullscreen, windowed_size)
                    if is_fullscreen:
                        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
                    else:
                        screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                
                elif btn_generator.is_clicked(event): # Daca apas pe butonul Generator
                    menu_state = "DIFFICULTY" # Merg la urmatorul meniu
                elif btn_draw.is_clicked(event):
                    run_drawer_game(is_fullscreen, windowed_size)
                    if is_fullscreen:
                        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
                    else:
                        screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)

            elif menu_state == "DIFFICULTY":
                is_random_outline = btn_random_outline.toggled
                if btn_random_outline.is_clicked(event):
                    pass # ToggleButton gestioneaza starea intern
                    
                if btn_mic.is_clicked(event): # Daca apas pe butonul Nivel Mic
                    run_generator_game("MIC", is_fullscreen, windowed_size, is_random_outline) 
                    if is_fullscreen:
                        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
                    else:
                        screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                elif btn_mediu.is_clicked(event): # Daca apas pe butonul Nivel Mediu
                    run_generator_game("MEDIU", is_fullscreen, windowed_size, is_random_outline)
                    if is_fullscreen:
                        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
                    else:
                        screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                elif btn_mare.is_clicked(event): # Daca apas pe butonul Nivel Mare
                    run_generator_game("MARE", is_fullscreen, windowed_size, is_random_outline)
                    if is_fullscreen:
                        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
                    else:
                        screen = pg.display.set_mode(windowed_size, pg.RESIZABLE)
                elif btn_back.is_clicked(event): # Daca apas pe butonul Back
                    menu_state = "MAIN" # Ma intorc la meniul principal

    pg.quit() 
    sys.exit() # Inchidem pygame si iesim din program

if __name__ == "__main__":
    main()

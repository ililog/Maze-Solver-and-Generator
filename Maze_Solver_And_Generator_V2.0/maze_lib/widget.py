import pygame as pg

# Deseneaza un widget dreptunghiular cu text centrat

def rectangle_widget(
    screen,
    font,
    text,
    position,
    width=180,
    padding=8,
    bg_color=(40, 40, 40),
    border_color=(120, 120, 120),
    text_color=(255, 255, 255) 
):
    
    text_surface = font.render(text, True, text_color) # Rendering text
    text_width, text_height = text_surface.get_size() # Aflu lungime/latime text

    height = text_height + padding * 2 # Inaltime widget

    panel = pg.Surface((width, height), pg.SRCALPHA) # Creare suprafata widget
    rect = panel.get_rect() # Obiect dreptunghi pentru suprafata

    pg.draw.rect(panel, bg_color, rect, border_radius=8) # Fundal widget
    pg.draw.rect(panel, border_color, rect, width=1, border_radius=8) # Contur widget

    # Calculam pozitia textului pentru centrare
    text_x = (width - text_width) // 2 
    text_y = (height - text_height) // 2

    panel.blit(text_surface, (text_x, text_y)) # Lipim textul pe suprafata widget
    screen.blit(panel, position) # Lipim widgetul pe ecran la pozitia data
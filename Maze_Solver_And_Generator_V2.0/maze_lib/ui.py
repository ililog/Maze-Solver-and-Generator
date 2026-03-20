import pygame as pg

# Buton in meniul principal
class Button:
    def __init__(self, x, y, w, h, text, font):
        self.rect = pg.Rect(x, y, w, h) # Dreptunghiul butonului
        self.text = text # Textul butonului 
        self.font = font # Fontul pentru text
        self.bg_color = (50, 50, 50) # Culoarea de fundal   
        self.hover_color = (80, 80, 80) # Culoarea la hover
        self.text_color = (255, 255, 255) # Culoarea textului

    def draw(self, screen):
        mouse_pos = pg.mouse.get_pos() # Pozitia mouse-ului
        if self.rect.collidepoint(mouse_pos): # Daca mouse-ul e deasupra butonului
            pg.draw.rect(screen, self.hover_color, self.rect, border_radius=8) # Desenam butonul cu culoarea de hover
        else: # Daca nu e deasupra
            pg.draw.rect(screen, self.bg_color, self.rect, border_radius=8) # Desenam butonul cu culoarea normala
        
        pg.draw.rect(screen, (200, 200, 200), self.rect, 2, border_radius=8) # Conturul butonului
        
        text_surf = self.font.render(self.text, True, self.text_color) # Renderizam textul
        text_rect = text_surf.get_rect(center=self.rect.center) # Centram textul in buton
        screen.blit(text_surf, text_rect) # Desenam textul pe ecran

    def is_clicked(self, event): # Verificam daca butonul a fost apasat
        if event.type == pg.MOUSEBUTTONDOWN: # Daca s-a apasat un buton de mouse
            if event.button == 1 and self.rect.collidepoint(event.pos): # Daca e butonul stang si mouse-ul e deasupra butonului
                return True # Butonul a fost apasat
        return False # Butonul nu a fost apasat
class ToggleButton:
    def __init__(self, x, y, w, h, text_on, text_off, font):
        self.rect = pg.Rect(x, y, w, h)
        self.text_on = text_on
        self.text_off = text_off
        self.font = font
        self.bg_color = (45, 45, 45)
        self.hover_color = (65, 65, 65)
        self.text_color = (255, 255, 255)
        self.border_color = (200, 200, 200)
        self.track_off = (120, 120, 120)
        self.track_on = (0, 180, 120)
        self.thumb_color = (245, 245, 245)
        self.toggled = False

    def draw(self, screen):
        mouse_pos = pg.mouse.get_pos()
        is_hover = self.rect.collidepoint(mouse_pos)
        panel_color = self.hover_color if is_hover else self.bg_color
        pg.draw.rect(screen, panel_color, self.rect, border_radius=10)
        pg.draw.rect(screen, self.border_color, self.rect, 2, border_radius=10)

        label = self.text_on if self.toggled else self.text_off
        text_surf = self.font.render(label, True, self.text_color)
        text_rect = text_surf.get_rect()
        text_rect.midleft = (self.rect.x + 16, self.rect.centery)
        screen.blit(text_surf, text_rect)

        track_h = max(18, int(self.rect.h * 0.38))
        track_w = int(track_h * 1.9)
        track_x = self.rect.right - track_w - 18
        track_y = self.rect.centery - track_h // 2
        track_rect = pg.Rect(track_x, track_y, track_w, track_h)
        track_color = self.track_on if self.toggled else self.track_off
        pg.draw.rect(screen, track_color, track_rect, border_radius=track_h // 2)

        thumb_r = track_h // 2 - 2
        if self.toggled:
            thumb_x = track_rect.right - thumb_r - 2
        else:
            thumb_x = track_rect.left + thumb_r + 2
        thumb_y = track_rect.centery
        pg.draw.circle(screen, self.thumb_color, (thumb_x, thumb_y), thumb_r)

    def is_clicked(self, event):
        if event.type == pg.MOUSEBUTTONDOWN:
            if event.button == 1 and self.rect.collidepoint(event.pos):
                self.toggled = not self.toggled
                return True
        return False

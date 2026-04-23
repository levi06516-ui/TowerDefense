"""
ui.py - Renderizado de todos los elementos de interfaz.
Ninguna función aquí modifica el estado del juego.
"""

import pygame
from config import WIDTH, HEIGHT, TOWER_TYPES, TOWER_LIST, BG_COLOR


# ── Fuentes (creadas una sola vez al importar el módulo) ──────────────────
pygame.font.init()

_F_TITLE    = pygame.font.SysFont("arial", 48, bold=True)
_F_MENU_SUB = pygame.font.SysFont("arial", 28)
_F_HUD      = pygame.font.SysFont("arial", 22)
_F_PANEL    = pygame.font.SysFont("arial", 18)
_F_SMALL    = pygame.font.SysFont("arial", 16)
_F_WAVE_MSG = pygame.font.SysFont("arial", 52, bold=True)
_F_GAMEOVER = pygame.font.SysFont("arial", 64, bold=True)
_F_BTN      = pygame.font.SysFont("arial", 28, bold=True)
_F_INFO     = pygame.font.SysFont("arial", 32)
_F_PAUSE    = pygame.font.SysFont("arial", 42, bold=True)
_F_WIN      = pygame.font.SysFont("arial", 56, bold=True)
_F_TOOLTIP  = pygame.font.SysFont("arial", 15)

# ── Rects de botones (fijos, referenciados en main y en ui) ──────────────
UNDO_RECT     = pygame.Rect(WIDTH - 200, 10, 80, 30)
REDO_RECT     = pygame.Rect(WIDTH - 110, 10, 80, 30)
GO_AGAIN_RECT = pygame.Rect(WIDTH // 2 - 160, HEIGHT // 2 + 70, 140, 50)
GO_QUIT_RECT  = pygame.Rect(WIDTH // 2 + 20,  HEIGHT // 2 + 70, 140, 50)
WIN_AGAIN_RECT = pygame.Rect(WIDTH // 2 - 160, HEIGHT // 2 + 80, 140, 50)
WIN_QUIT_RECT  = pygame.Rect(WIDTH // 2 + 20,  HEIGHT // 2 + 80, 140, 50)
PAUSE_RECT    = pygame.Rect(WIDTH - 50,  10, 35, 30)


# ─────────────────────────────────────────────────────────────────────────
# MENÚ PRINCIPAL
# ─────────────────────────────────────────────────────────────────────────

def draw_menu(screen: pygame.Surface, bg: pygame.Surface):
    screen.blit(bg, (0, 0))

    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 160))
    screen.blit(overlay, (0, 0))

    title = _F_TITLE.render("TOWER DEFENSE", True, (255, 220, 50))
    sub   = _F_MENU_SUB.render("Press  ENTER  to start", True, (220, 220, 220))
    hint  = _F_SMALL.render("1 / 2 / 3 → select tower   |   Z = Undo   Y = Redo   P = Pause", True, (160, 160, 160))

    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 80))
    screen.blit(sub,   (WIDTH // 2 - sub.get_width()   // 2, HEIGHT // 2 - 10))
    screen.blit(hint,  (WIDTH // 2 - hint.get_width()  // 2, HEIGHT // 2 + 50))


# ─────────────────────────────────────────────────────────────────────────
# HUD EN JUEGO
# ─────────────────────────────────────────────────────────────────────────

def draw_hud(screen: pygame.Surface, coin_img: pygame.Surface,
             player_health: int, wave: int, score: int, coins: int,
             undo_stack: list, redo_stack: list):

    # Fondo semitransparente
    hud_surf = pygame.Surface((WIDTH, 50), pygame.SRCALPHA)
    hud_surf.fill((0, 0, 0, 150))
    screen.blit(hud_surf, (0, 0))

    # Textos
    screen.blit(_F_HUD.render(f"HP: {player_health}", True, (255, 80, 80)),    (10,  12))
    screen.blit(_F_HUD.render(f"Wave: {wave}",         True, (100, 220, 255)),  (130, 12))
    screen.blit(_F_HUD.render(f"Score: {score}",       True, (255, 255, 100)),  (280, 12))
    screen.blit(coin_img, (460, 9))
    screen.blit(_F_HUD.render(str(coins),              True, (255, 215, 0)),    (498, 12))

    # Botones Undo / Redo
    _draw_button(screen, UNDO_RECT, "Undo", enabled=bool(undo_stack))
    _draw_button(screen, REDO_RECT, "Redo", enabled=bool(redo_stack))

    # Botón pausa
    _draw_button(screen, PAUSE_RECT, "II", enabled=True)


def _draw_button(screen, rect, label, enabled=True):
    color_bg  = (80, 80, 160) if enabled else (50, 50, 80)
    color_brd = (150, 150, 255) if enabled else (80, 80, 120)
    color_txt = (255, 255, 255) if enabled else (100, 100, 100)
    pygame.draw.rect(screen, color_bg,  rect, border_radius=6)
    pygame.draw.rect(screen, color_brd, rect, 2, border_radius=6)
    lbl = _F_HUD.render(label, True, color_txt)
    screen.blit(lbl, (rect.centerx - lbl.get_width() // 2,
                      rect.centery - lbl.get_height() // 2))


# ─────────────────────────────────────────────────────────────────────────
# PANEL DE SELECCIÓN DE TORRES
# ─────────────────────────────────────────────────────────────────────────

def draw_tower_panel(screen: pygame.Surface, tower_images: dict,
                     selected_type: str, coins: int):
    panel = pygame.Rect(10, HEIGHT - 110, 320, 100)
    pygame.draw.rect(screen, (30, 30, 60), panel, border_radius=12)
    pygame.draw.rect(screen, (100, 200, 255), panel, 2, border_radius=12)

    title = _F_PANEL.render("Tower Selection", True, (255, 255, 255))
    screen.blit(title, (panel.x + panel.width // 2 - title.get_width() // 2, panel.y + 7))

    for i, t_type in enumerate(TOWER_LIST):
        tx = panel.x + 55 + i * 100
        ty = panel.y + 58
        img = tower_images[t_type]
        screen.blit(img, (tx - 20, ty - 20))

        # Resaltar seleccionada
        if t_type == selected_type:
            pygame.draw.circle(screen, (255, 215, 0), (tx, ty), 22, 3)

        cost = TOWER_TYPES[t_type]["cost"]
        color_cost = (200, 255, 200) if coins >= cost else (255, 100, 100)
        key_lbl  = _F_SMALL.render(str(i + 1),       True, (255, 255, 100))
        cost_lbl = _F_SMALL.render(f"${cost}",        True, color_cost)
        name_lbl = _F_SMALL.render(TOWER_TYPES[t_type]["label"], True, (200, 200, 200))
        screen.blit(key_lbl,  (tx - 4,  ty + 22))
        screen.blit(cost_lbl, (tx + 22, ty - 8))
        screen.blit(name_lbl, (tx - name_lbl.get_width() // 2, ty - 35))


# ─────────────────────────────────────────────────────────────────────────
# MENSAJE DE OLEADA
# ─────────────────────────────────────────────────────────────────────────

def draw_wave_message(screen: pygame.Surface, text: str, timer: int):
    if timer <= 0 or not text:
        return
    alpha = min(255, timer * 4)
    msg = _F_WAVE_MSG.render(text, True, (255, 220, 50))
    msg.set_alpha(alpha)
    screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2 - 40))


# ─────────────────────────────────────────────────────────────────────────
# TOOLTIP DE TORRE (hover)
# ─────────────────────────────────────────────────────────────────────────

def draw_tower_tooltip(screen: pygame.Surface, tower, mx: int, my: int):
    """Muestra stats de una torre al pasar el mouse encima."""
    stats = TOWER_TYPES[tower.tipo]
    lines = [
        f"{stats['label']}",
        f"DMG: {stats['damage']}  RNG: {stats['range']}",
        f"SPD: {60 // stats['cooldown']} shots/s",
        f"Sell: ${stats['sell']}",
    ]
    padding = 6
    line_surfs = [_F_TOOLTIP.render(l, True, (240, 240, 240)) for l in lines]
    w = max(s.get_width() for s in line_surfs) + padding * 2
    h = sum(s.get_height() for s in line_surfs) + padding * 2

    tx = min(mx + 15, WIDTH  - w - 5)
    ty = min(my + 15, HEIGHT - h - 5)
    bg = pygame.Surface((w, h), pygame.SRCALPHA)
    bg.fill((20, 20, 40, 210))
    screen.blit(bg, (tx, ty))
    pygame.draw.rect(screen, (100, 200, 255), (tx, ty, w, h), 1)

    y_off = ty + padding
    for surf in line_surfs:
        screen.blit(surf, (tx + padding, y_off))
        y_off += surf.get_height()


# ─────────────────────────────────────────────────────────────────────────
# PAUSA
# ─────────────────────────────────────────────────────────────────────────

def draw_pause(screen: pygame.Surface):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 150))
    screen.blit(overlay, (0, 0))
    msg = _F_PAUSE.render("PAUSED — Press P to resume", True, (255, 220, 50))
    screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2 - 25))


# ─────────────────────────────────────────────────────────────────────────
# GAME OVER
# ─────────────────────────────────────────────────────────────────────────

def draw_game_over(screen: pygame.Surface, score: int, wave: int):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 190))
    screen.blit(overlay, (0, 0))

    title  = _F_GAMEOVER.render("GAME OVER!", True, (255, 60, 60))
    s_text = _F_INFO.render(f"Final Score: {score}",    True, (255, 255, 100))
    w_text = _F_INFO.render(f"Wave reached: {wave}",    True, (180, 220, 255))
    h_text = _F_SMALL.render("ENTER → play again   |   ESC → quit", True, (180, 180, 180))

    screen.blit(title,  (WIDTH // 2 - title.get_width()  // 2, HEIGHT // 2 - 130))
    screen.blit(s_text, (WIDTH // 2 - s_text.get_width() // 2, HEIGHT // 2 - 50))
    screen.blit(w_text, (WIDTH // 2 - w_text.get_width() // 2, HEIGHT // 2))
    screen.blit(h_text, (WIDTH // 2 - h_text.get_width() // 2, HEIGHT // 2 + 155))

    _draw_big_button(screen, GO_AGAIN_RECT, "Play Again", (30, 160, 60),  (100, 255, 130))
    _draw_big_button(screen, GO_QUIT_RECT,  "Quit",       (160, 30, 30),  (255, 100, 100))


# ─────────────────────────────────────────────────────────────────────────
# VICTORIA
# ─────────────────────────────────────────────────────────────────────────

def draw_win(screen: pygame.Surface, score: int):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 190))
    screen.blit(overlay, (0, 0))

    title  = _F_WIN.render("YOU WIN! 🏆", True, (255, 220, 50))
    s_text = _F_INFO.render(f"Final Score: {score}", True, (255, 255, 100))
    h_text = _F_SMALL.render("ENTER → play again   |   ESC → quit", True, (180, 180, 180))

    screen.blit(title,  (WIDTH // 2 - title.get_width()  // 2, HEIGHT // 2 - 110))
    screen.blit(s_text, (WIDTH // 2 - s_text.get_width() // 2, HEIGHT // 2 - 30))
    screen.blit(h_text, (WIDTH // 2 - h_text.get_width() // 2, HEIGHT // 2 + 155))

    _draw_big_button(screen, WIN_AGAIN_RECT, "Play Again", (30, 160, 60),  (100, 255, 130))
    _draw_big_button(screen, WIN_QUIT_RECT,  "Quit",       (160, 30, 30),  (255, 100, 100))


def _draw_big_button(screen, rect, label, bg_color, border_color):
    pygame.draw.rect(screen, bg_color,     rect, border_radius=10)
    pygame.draw.rect(screen, border_color, rect, 2, border_radius=10)
    lbl = _F_BTN.render(label, True, (255, 255, 255))
    screen.blit(lbl, (rect.centerx - lbl.get_width() // 2,
                      rect.centery - lbl.get_height() // 2))


# fin de ui.py
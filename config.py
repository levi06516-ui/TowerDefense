"""
config.py — Archivo central de configuración del juego.

Diseño: módulo de constantes puras (sin lógica ni estado).
Todos los demás módulos importan desde aquí; ningún valor se
hardcodea en otro lugar, facilitando el ajuste del balance
del juego desde un único punto.
"""

import os
IMAGE_DIR = "Images"

# ══════════════════════════════════════════════════════════════════════════════
# PANTALLA
# ══════════════════════════════════════════════════════════════════════════════

WIDTH, HEIGHT = 800, 600   # Resolución de la ventana en píxeles
FPS = 60                   # Tasa de refresco objetivo (frames por segundo)

# ══════════════════════════════════════════════════════════════════════════════
# COLORES BÁSICOS
# ══════════════════════════════════════════════════════════════════════════════

# Tuplas RGB usadas por pygame.draw y pygame.Surface.fill
BG_COLOR         = (30, 30, 30)      # Gris oscuro de fondo de fallback
PROJECTILE_COLOR = (255, 220, 50)    # Amarillo dorado para los proyectiles

# ══════════════════════════════════════════════════════════════════════════════
# ECONOMÍA Y PUNTUACIÓN
# ══════════════════════════════════════════════════════════════════════════════

STARTING_COINS   = 200   # Monedas iniciales del jugador
COINS_PER_KILL   = 25    # Recompensa por eliminar un enemigo
COINS_PER_WAVE   = 50    # Bonus al completar una oleada entera
SCORE_PER_KILL   = 10    # Puntos por kill
SCORE_PER_WAVE   = 50    # Puntos extra al terminar la oleada
STARTING_HEALTH  = 1     # Vidas del jugador (1 = game over al primer enemigo que escapa)

# ══════════════════════════════════════════════════════════════════════════════
# CAMINO DEL MAPA
# ══════════════════════════════════════════════════════════════════════════════

# Lista de waypoints (x, y) que define la ruta que siguen los enemigos.
# Diseño: lista secuencial que los enemigos recorren en orden.
# Cada enemigo copia esta lista en su propia deque de waypoints (path_queue).
PATH = [
    (0,   100),   # Entrada: borde izquierdo
    (200, 100),   # Giro hacia abajo
    (200, 300),   # Giro hacia la derecha
    (600, 300),   # Giro hacia abajo
    (600, 500),   # Giro hacia la derecha
    (800, 500),   # Salida: borde derecho
]

# ══════════════════════════════════════════════════════════════════════════════
# TORRES
# ══════════════════════════════════════════════════════════════════════════════

# Diccionario de tipos de torre. Cada clave es el identificador interno.
# Diseño: lista secuencial de configuraciones. Añadir un nuevo tipo
# de torre solo requiere agregar una entrada aquí.
TOWER_TYPES = {
    "basic": {
        "label":    "Basic",
        "color":    (50, 150, 255),
        "damage":   15,                 # Daño por disparo
        "range":    150,                # Radio de alcance en píxeles
        "cooldown": 60,                 # Frames entre disparos (60 FPS = 1 disparo/s)
        "cost":     50,                 # Costo en monedas
        "sell":     25,                 # Reembolso al vender
        "image":    os.path.join(IMAGE_DIR, "towers", "torreBase.png"),
    },
    "sniper": {
        "label":    "Sniper",
        "color":    (100, 255, 100),
        "damage":   50,                 # Alto daño, disparo lento
        "range":    250,                # Mayor alcance del juego
        "cooldown": 90,                 # 1 disparo cada 1.5 s
        "cost":     100,
        "sell":     50,
        "image":    os.path.join(IMAGE_DIR, "towers", "torreMedia.png"),
    },
    "rapid": {
        "label":    "Rapid",
        "color":    (255, 100, 100),
        "damage":   5,                  # Bajo daño, cadencia alta
        "range":    120,                # Rango corto
        "cooldown": 15,                 # 4 disparos por segundo
        "cost":     60,
        "sell":     30,
        "image":    os.path.join(IMAGE_DIR, "towers", "torreRapida.png"),
    },
}

# Orden de aparición en el panel de selección de la UI.
# Diseño: lista secuencial que define el layout del panel inferior.
TOWER_LIST = ["basic", "sniper", "rapid"]

# ══════════════════════════════════════════════════════════════════════════════
# OLEADAS
# ══════════════════════════════════════════════════════════════════════════════

# Lista secuencial de oleadas. El índice 0 es la primera oleada.
# Cada dict contiene:
#   "cozy"  → cantidad de enemigos normales (clase Cozy)
#   "boss"  → cantidad de enemigos jefe (clase BossCozy)
#   "speed" → multiplicador de velocidad (1.0 = normal)
# La HP escala automáticamente vía HP_SCALE_PER_WAVE por oleada.
WAVES = [
    {"cozy":  5, "boss": 0, "speed": 0.7},   # Oleada 1  — intro, muy lenta
    {"cozy":  7, "boss": 0, "speed": 0.85},  # Oleada 2
    {"cozy":  9, "boss": 0, "speed": 1.0},   # Oleada 3  — velocidad base
    {"cozy": 11, "boss": 0, "speed": 1.1},   # Oleada 4
    {"cozy": 10, "boss": 1, "speed": 1.15},  # Oleada 5  — primer boss
    {"cozy": 13, "boss": 0, "speed": 1.25},  # Oleada 6
    {"cozy": 12, "boss": 1, "speed": 1.3},   # Oleada 7  — boss + horda
    {"cozy": 15, "boss": 0, "speed": 1.4},   # Oleada 8  — rápidos
    {"cozy": 14, "boss": 2, "speed": 1.45},  # Oleada 9  — dos bosses
    {"cozy": 18, "boss": 1, "speed": 1.55},  # Oleada 10 — horda grande
    {"cozy": 16, "boss": 2, "speed": 1.65},  # Oleada 11 — caos
    {"cozy": 20, "boss": 3, "speed": 1.8},   # Oleada 12 — oleada final
]

# HP adicional que se suma al HP base por cada oleada.
# HP base: Cozy=100, BossCozy=300.
# Ejemplo: oleada 5 → Cozy tiene 100 + (25 × 4) = 200 HP.
HP_SCALE_PER_WAVE = 25

# ══════════════════════════════════════════════════════════════════════════════
# CUADRÍCULA DE COLOCACIÓN
# ══════════════════════════════════════════════════════════════════════════════

# La cuadrícula divide la pantalla en celdas donde el jugador coloca torres.
# Estado de cada celda:
#   Libre     → blanca/transparente (colocación permitida)
#   Bloqueada → roja (sobre el camino o áreas reservadas)
#   Hover     → azul (celda bajo el cursor del mouse)
#   Ocupada   → verde (ya hay una torre colocada)

CELL_SIZE   = 40                    # Lado de cada celda cuadrada en píxeles
GRID_COLS   = WIDTH  // CELL_SIZE   # 20 columnas
GRID_ROWS   = HEIGHT // CELL_SIZE   # 15 filas

# Colores RGBA (el canal alfa controla la transparencia)
GRID_FREE_COLOR    = (255, 255, 255, 25)   # Blanco muy transparente
GRID_BLOCKED_COLOR = (255,  80,  80, 45)   # Rojo semitransparente
GRID_HOVER_COLOR   = (100, 200, 255, 70)   # Azul al pasar el cursor
GRID_TOWER_COLOR   = ( 80, 160,  80, 55)   # Verde cuando hay torre

# ══════════════════════════════════════════════════════════════════════════════
# RUTAS DE SPRITES
# ══════════════════════════════════════════════════════════════════════════════

# Frames de animación del enemigo normal Cozy (3 frames en loop)
COZY_FRAMES = [os.path.join(IMAGE_DIR, "cozy_robot", f"frame_{i}.png") for i in range(3)]

# Frames de animación del jefe BossCozy (4 frames en loop)
# Si no existe el directorio de boss, reutilizamos los frames de Cozy.
BOSS_DIR = os.path.join(IMAGE_DIR, "boss_cozy")
if os.path.isdir(BOSS_DIR):
    BOSS_FRAMES = [os.path.join(BOSS_DIR, f"darkf{i}.png") for i in range(1, 5)]
else:
    BOSS_FRAMES = [COZY_FRAMES[(i - 1) % len(COZY_FRAMES)] for i in range(1, 5)]

BACKGROUND_IMG = os.path.join(IMAGE_DIR, "snow_forest_background.png")  # Fondo del mapa
COIN_IMG = os.path.join(IMAGE_DIR, "coin.png")                        # Ícono de monedas en el HUD

# ══════════════════════════════════════════════════════════════════════════════
# AUDIO
# ══════════════════════════════════════════════════════════════════════════════

MUSIC_FILE      = "assets/marcha_imperial.mp3"  # Música de fondo durante la partida
GAME_OVER_SOUND = "assets/game_over.mp3"         # Efecto de sonido al perder
MUSIC_VOLUME    = 0.7                             # Volumen de la música (0.0 – 1.0)
SFX_VOLUME      = 0.3                             # Volumen de efectos de sonido
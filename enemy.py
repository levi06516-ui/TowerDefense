"""
enemy.py — Jerarquía de clases de enemigos.

Diseño (herencia):
    Enemy       → clase base abstracta con lógica compartida de movimiento,
                  animación y barra de vida.
    Cozy        → enemigo estándar (requerido por enunciado del proyecto).
    BossCozy    → enemigo jefe: más grande, más HP, más lento.

Patrón de caché de sprites:
    Los frames de cada subclase se cargan una sola vez en un atributo de clase
    (_cached_frames). Todas las instancias comparten las mismas Surfaces,
    evitando cargar la misma imagen N veces desde disco.

Estructura de datos usada:
    collections.deque → cada Enemy tiene su propia path_queue con los
    waypoints del camino. move() hace popleft() para avanzar al siguiente
    punto (operación O(1)), implementando una cola FIFO de navegación.
"""

import pygame
from collections import deque
from config import COZY_FRAMES, BOSS_FRAMES, PATH


# ══════════════════════════════════════════════════════════════════════════════
# CLASE BASE
# ══════════════════════════════════════════════════════════════════════════════

class Enemy:
    """
    Clase base para todos los enemigos.

    Responsabilidades:
        - Movimiento por waypoints usando una deque (cola FIFO).
        - Animación por frames con desfase entre instancias.
        - Dibujado del sprite y de la barra de vida.

    Las subclases solo deben definir:
        self.frames        → lista de pygame.Surface (sprite sheet)
        self.speed         → velocidad en píxeles/frame
        self.health        → HP actual
        self.max_health    → HP máximo (para calcular la barra)
        self._bar_width    → ancho de la barra de vida (opcional)
        self._bar_y_offset → desplazamiento vertical de la barra (opcional)
        self._label        → texto sobre el sprite, "" para ninguno (opcional)
    """

    _ANIM_SPEED      = 10   # Frames entre cada cambio de sprite
    _instance_counter = 0   # Contador global para desfasar animaciones entre instancias

    def __init__(self, path=None):
        """
        Inicializa la cola de waypoints y los atributos comunes.

        Diseño de la cola FIFO (deque):
            - Se recibe la lista de waypoints y se convierte a deque.
            - El enemigo arranca en el primer waypoint (popleft).
            - En cada llamada a move(), cuando llega al waypoint actual
              hace popleft() para obtener el siguiente.
            - Cuando la deque queda vacía, el enemigo llegó al final.

        Parámetros:
            path (list|None): Lista de waypoints [(x,y), ...].
                              Si es None, usa PATH de config.
        """
        path = path or PATH
        # Cola FIFO de waypoints — estructura central de navegación
        self.path_queue = deque(path)

        # Posición inicial = primer waypoint
        self.x, self.y = self.path_queue.popleft()
        # Objetivo actual = segundo waypoint (o None si solo hay uno)
        self.target = self.path_queue.popleft() if self.path_queue else None

        # Atributos que las subclases deben sobreescribir
        self.speed      = 1
        self.health     = 100
        self.max_health = 100
        self.frames: list[pygame.Surface] = []

        # Desfase de animación: cada instancia comienza en un frame diferente
        # para que los enemigos no estén todos sincronizados visualmente.
        Enemy._instance_counter += 1
        self._current_frame = 0
        self._anim_timer    = (Enemy._instance_counter * 3) % self._ANIM_SPEED

        # Configuración visual de la barra de vida (las subclases pueden sobreescribir)
        self._bar_width   = 36
        self._bar_y_offset = -28
        self._label        = ""

        # Fuente para el label (se instancia una vez por objeto, no por frame)
        self._label_font: pygame.font.Font | None = None

    # ── Movimiento ────────────────────────────────────────────────────────────

    def move(self) -> bool:
        """
        Avanza el enemigo hacia su waypoint actual.

        Diseño del movimiento por waypoints:
            1. Calcula el vector (dx, dy) hacia el waypoint objetivo.
            2. Si la distancia es menor que la velocidad, "teletransporta"
               al waypoint exacto y hace popleft() para obtener el siguiente.
            3. Si no quedan más waypoints, devuelve True (llegó al final).

        Estructura de datos: usa self.path_queue (deque) para obtener el
        siguiente waypoint en O(1) con popleft().

        Retorna:
            True  → el enemigo llegó al final del camino (el jugador pierde vida).
            False → el enemigo sigue en camino.
        """
        if not self.target:
            return True   # Sin objetivo = llegó al final

        dx = self.target[0] - self.x
        dy = self.target[1] - self.y
        distance = (dx ** 2 + dy ** 2) ** 0.5

        if distance < self.speed:
            # Llegó al waypoint actual: snapping exacto y avanzar al siguiente
            self.x, self.y = self.target
            if self.path_queue:
                self.target = self.path_queue.popleft()   # Cola FIFO: O(1)
            else:
                return True   # Deque vacía → llegó al final
        else:
            # Avanzar en la dirección normalizada por la velocidad
            self.x += (dx / distance) * self.speed
            self.y += (dy / distance) * self.speed

        return False

    # ── Animación ─────────────────────────────────────────────────────────────

    def _advance_frame(self):
        """
        Avanza el contador de animación y actualiza el frame actual.

        Diseño: se incrementa _anim_timer cada llamada. Cuando alcanza
        _ANIM_SPEED, se resetea y se pasa al siguiente frame en la lista,
        haciendo módulo para crear el loop.

        Usado por: draw(), una vez por frame de juego.
        """
        if not self.frames:
            return
        self._anim_timer += 1
        if self._anim_timer >= self._ANIM_SPEED:
            self._anim_timer  = 0
            self._current_frame = (self._current_frame + 1) % len(self.frames)

    def draw(self, screen: pygame.Surface):
        """
        Dibuja el sprite animado y la barra de vida del enemigo.

        Orden de dibujado:
            1. Avanzar el frame de animación.
            2. Dibujar el sprite centrado en (self.x, self.y).
            3. Dibujar la barra de vida encima del sprite.
            4. Dibujar el label de texto (si existe, p.ej. "BOSS").

        Parámetros:
            screen: Surface principal de pygame donde se dibuja.
        """
        if not self.frames:
            return

        self._advance_frame()
        # Módulo de seguridad por si _current_frame quedó desfasado
        frame_idx = self._current_frame % len(self.frames)
        img  = self.frames[frame_idx]
        rect = img.get_rect(center=(int(self.x), int(self.y)))
        screen.blit(img, rect)

        self._draw_health_bar(screen)

        # Label opcional (usado por BossCozy para mostrar "BOSS")
        if self._label and self._label_font:
            lbl = self._label_font.render(self._label, True, (255, 255, 255))
            screen.blit(lbl, (self.x - lbl.get_width() // 2, self.y - 50))

    def _draw_health_bar(self, screen: pygame.Surface):
        """
        Dibuja la barra de vida bicolor sobre el enemigo.

        Diseño:
            - Barra roja de ancho completo (_bar_width) = HP máximo.
            - Barra verde encima de ancho proporcional = HP actual.
            - La proporción se calcula como health / max_health.

        Parámetros:
            screen: Surface principal de pygame.
        """
        bx = int(self.x - self._bar_width // 2)
        by = int(self.y + self._bar_y_offset)
        # Fondo rojo (HP perdido)
        pygame.draw.rect(screen, (200, 0, 0), (bx, by, self._bar_width, 5))
        # Frente verde (HP restante), nunca negativo
        green_w = int(self._bar_width * max(0, self.health) / self.max_health)
        pygame.draw.rect(screen, (0, 220, 0), (bx, by, green_w, 5))

    # ── Propiedad de conveniencia ──────────────────────────────────────────────

    @property
    def is_dead(self) -> bool:
        """
        Retorna True si el HP del enemigo llegó a cero o menos.

        Usado por game._update_enemies() para detectar kills y otorgar
        monedas y puntos al jugador.
        """
        return self.health <= 0


# ══════════════════════════════════════════════════════════════════════════════
# SUBCLASES DE ENEMIGOS
# ══════════════════════════════════════════════════════════════════════════════

class Cozy(Enemy):
    """
    Enemigo estándar — robot acogedor (nombre obligatorio por el enunciado).

    Características:
        - Tamaño pequeño (40×40 px).
        - HP base: 100 + hp_bonus.
        - Velocidad base: 1.0 × speed_mult.
        - Sin label de texto.

    Patrón caché:
        _cached_frames es un atributo de CLASE compartido entre todas las
        instancias de Cozy. Solo se carga desde disco la primera vez;
        las instancias posteriores usan las mismas Surfaces.
    """

    _SIZE = (40, 40)   # Tamaño al que se escala cada frame

    # Caché compartida de frames; None = aún no cargado
    _cached_frames: list[pygame.Surface] | None = None

    def __init__(self, path=None, speed_mult: float = 1.0, hp_bonus: int = 0):
        """
        Crea un Cozy con velocidad y HP escalados según la oleada.

        Parámetros:
            path       : Lista de waypoints del mapa.
            speed_mult : Multiplicador de velocidad (aumenta con la oleada).
            hp_bonus   : HP adicional sobre el base (aumenta con la oleada).
        """
        super().__init__(path)

        # Carga lazy de sprites: solo la primera instancia lee de disco
        if Cozy._cached_frames is None:
            Cozy._cached_frames = [
                pygame.transform.scale(
                    pygame.image.load(f).convert_alpha(), self._SIZE
                )
                for f in COZY_FRAMES
            ]

        self.frames     = Cozy._cached_frames
        self.speed      = 1.0 * speed_mult
        self.health     = 100 + hp_bonus
        self.max_health = self.health
        self._bar_width   = 36
        self._bar_y_offset = -28

    @classmethod
    def invalidate_cache(cls):
        """
        Fuerza la recarga de sprites en la próxima instancia.

        Útil si las imágenes cambian en tiempo de ejecución
        (no usado en el juego actual, pero buena práctica).
        """
        cls._cached_frames = None


class BossCozy(Enemy):
    """
    Enemigo jefe — versión oscura y más grande del Cozy.

    Características:
        - Tamaño grande (60×60 px).
        - HP base: 300 + hp_bonus (3× más que Cozy).
        - Velocidad base: 0.6 × speed_mult (40% más lento que Cozy).
        - Muestra el label "BOSS" en texto blanco sobre su sprite.
        - Barra de vida más ancha (_bar_width = 50).

    Patrón caché: idéntico al de Cozy, pero con _cached_frames propio
    de BossCozy para no mezclar las imágenes.
    """

    _SIZE = (60, 60)
    _cached_frames: list[pygame.Surface] | None = None

    def __init__(self, path=None, speed_mult: float = 1.0, hp_bonus: int = 0):
        """
        Crea un BossCozy con velocidad y HP escalados según la oleada.

        Parámetros:
            path       : Lista de waypoints del mapa.
            speed_mult : Multiplicador de velocidad.
            hp_bonus   : HP adicional sobre el base.
        """
        super().__init__(path)

        # Carga lazy: comparte la misma caché entre todos los BossCozy
        if BossCozy._cached_frames is None:
            BossCozy._cached_frames = [
                pygame.transform.scale(
                    pygame.image.load(f).convert_alpha(), self._SIZE
                )
                for f in BOSS_FRAMES
            ]

        self.frames      = BossCozy._cached_frames
        self.speed       = 0.6 * speed_mult        # Más lento que Cozy
        self.health      = 300 + hp_bonus           # Más resistente que Cozy
        self.max_health  = self.health
        self._bar_width   = 50                      # Barra más ancha (sprite más grande)
        self._bar_y_offset = -35
        self._label       = "BOSS"                  # Texto visible sobre el sprite
        self._label_font  = pygame.font.SysFont("arial", 14)

    @classmethod
    def invalidate_cache(cls):
        """Fuerza la recarga de sprites en la próxima instancia de BossCozy."""
        cls._cached_frames = None
"""
tower.py — Torre defensiva colocada por el jugador.

Diseño: objeto de datos con lógica de disparo y dibujado.
No gestiona su propio ciclo de vida; game.py mantiene la lista
de torres activas y llama a shoot() y draw() cada frame.

El sistema de cooldown usa un contador descendente simple (_counter):
cuando llega a 0 la torre puede disparar; tras disparar se resetea
al valor de cooldown configurado en TOWER_TYPES.
"""

import pygame
from config import TOWER_TYPES
from projectile import Projectile


class Tower:
    """
    Torre defensiva estática que dispara al primer enemigo en rango.

    Atributos públicos relevantes:
        x, y       : Posición fija en el mapa (centro de la celda).
        tipo       : Clave en TOWER_TYPES ("basic", "sniper", "rapid").
        range      : Radio de alcance en píxeles.
        sell_value : Monedas recuperadas al vender.
    """

    def __init__(self, x: int, y: int, tipo: str = "basic"):
        """
        Crea una torre en la posición dada con las estadísticas del tipo.

        Carga la imagen del sprite desde disco y la escala a 80×80 px.

        Parámetros:
            x, y : Coordenadas del centro de la torre (centro de la celda).
            tipo : Identificador del tipo de torre en TOWER_TYPES.
        """
        self.x    = x
        self.y    = y
        self.tipo = tipo

        stats = TOWER_TYPES[tipo]   # Diccionario de configuración del tipo

        self.range      = stats["range"]      # Radio de detección de enemigos
        self.cooldown   = stats["cooldown"]   # Frames entre disparos
        self.damage     = stats["damage"]     # Daño por proyectil
        self.sell_value = stats["sell"]       # Reembolso al vender

        # Contador descendente de recarga. Arranca en 0 para disparar de inmediato.
        self._counter = 0

        # Cargar y escalar el sprite de la torre
        raw        = pygame.image.load(stats["image"]).convert_alpha()
        self.image = pygame.transform.scale(raw, (80, 80))

    # ── Disparo ───────────────────────────────────────────────────────────────

    def shoot(self, enemies: list, projectiles: list):
        """
        Intenta disparar al primer enemigo dentro del rango.

        Diseño del sistema de disparo:
            1. Si _counter > 0, la torre está en recarga: decrementar y salir.
            2. Iterar sobre la lista de enemigos activos.
            3. Al encontrar el primero dentro del rango, crear un Projectile
               y reiniciar _counter con el valor de cooldown.
            4. Solo dispara a UN enemigo por frame (break tras el primer disparo).

        Estrategia de targeting: el "primero" en la lista es el enemigo
        que lleva más tiempo en el campo (FIFO natural de self.enemies en game.py),
        que suele ser el más avanzado en el camino.

        Complejidad: O(n) donde n = número de enemigos activos.

        Parámetros:
            enemies     : Lista de instancias Enemy activas (self.enemies en game.py).
            projectiles : Lista de proyectiles activos; se añade el nuevo aquí.
        """
        # En recarga: descontar un frame y esperar
        if self._counter > 0:
            self._counter -= 1
            return

        # Buscar el primer enemigo dentro del radio de alcance
        for enemy in enemies:
            dx = enemy.x - self.x
            dy = enemy.y - self.y
            if (dx ** 2 + dy ** 2) ** 0.5 <= self.range:
                # Crear proyectil que perseguirá a este enemigo
                projectiles.append(Projectile(self.x, self.y, enemy, self.damage))
                # Reiniciar el cooldown
                self._counter = self.cooldown
                break   # Una torre dispara una sola vez por ciclo

    # ── Dibujado ──────────────────────────────────────────────────────────────

    def draw(self, screen: pygame.Surface):
        """
        Dibuja el sprite de la torre centrado en (self.x, self.y).

        El sprite es de 80×80 px, así que se desplaza -20 px en x e y
        para centrar el blit en la posición de la torre.

        Parámetros:
            screen: Surface principal de pygame.
        """
        screen.blit(self.image, (self.x - 20, self.y - 20))

    def draw_range_preview(self, screen: pygame.Surface):
        """
        Dibuja el círculo de rango semitransparente al hacer hover.

        Diseño:
            - Se crea una Surface auxiliar con canal alfa del tamaño
              exacto del círculo (2*range × 2*range).
            - Se dibuja el relleno muy transparente (alpha 35) y el borde
              más visible (alpha 100).
            - Se blit en la posición correcta para que el círculo quede
              centrado en la torre.

        Usado por: game._update_towers() cuando tower is _hovered_tower.

        Parámetros:
            screen: Surface principal de pygame.
        """
        surf = pygame.Surface((self.range * 2, self.range * 2), pygame.SRCALPHA)
        # Relleno interior muy transparente
        pygame.draw.circle(surf, (255, 255, 255, 35),
                           (self.range, self.range), self.range)
        # Borde más visible
        pygame.draw.circle(surf, (255, 255, 255, 100),
                           (self.range, self.range), self.range, 1)
        screen.blit(surf, (self.x - self.range, self.y - self.range))
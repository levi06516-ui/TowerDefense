"""
projectile.py — Proyectil disparado por las torres.

Diseño: objeto simple con posición, objetivo (referencia a un Enemy)
y daño. No usa estructuras de datos propias; la lista de proyectiles
activos es gestionada por game._update_projectiles().

Validación de objetivo:
    Antes de moverse, el proyectil verifica que su objetivo siga en
    active_enemies. Si el enemigo murió o escapó (fue eliminado de la
    lista), el proyectil se descarta sin causar daño.
"""

import pygame
from config import PROJECTILE_COLOR


class Projectile:
    """
    Proyectil que persigue a un enemigo específico (homing).

    Atributos:
        x, y   : Posición actual en píxeles.
        target : Referencia al Enemy objetivo.
        damage : Puntos de daño que aplica al impactar.
    """

    _RADIUS = 5   # Radio del círculo dibujado en pantalla (px)
    _SPEED  = 6   # Velocidad de desplazamiento en píxeles/frame

    def __init__(self, x: float, y: float, target, damage: int):
        """
        Crea un proyectil en la posición de la torre que lo disparó.

        Parámetros:
            x, y   : Coordenadas de origen (centro de la torre).
            target : Instancia de Enemy a la que perseguirá.
            damage : Daño a aplicar en el impacto.
        """
        self.x      = x
        self.y      = y
        self.target = target
        self.damage = damage

    def move(self, active_enemies: list) -> bool:
        """
        Mueve el proyectil hacia el objetivo y detecta el impacto.

        Diseño del movimiento:
            1. Verifica que el objetivo siga activo (en active_enemies).
               Si no, descarta el proyectil sin aplicar daño.
            2. Calcula el vector dirección hacia el objetivo.
            3. Si la distancia ≤ _SPEED (o = 0), el proyectil impactó:
               aplica daño y se elimina.
            4. Si no, avanza en la dirección normalizada.

        Parámetros:
            active_enemies: Lista actual de enemigos en pantalla
                            (self.enemies en game.py).

        Retorna:
            True  → el proyectil debe eliminarse (impactó o el objetivo desapareció).
            False → el proyectil sigue en vuelo.
        """
        # Verificar que el objetivo siga en el campo de batalla
        if self.target not in active_enemies:
            return True   # Objetivo muerto o escapado: descartar proyectil

        dx = self.target.x - self.x
        dy = self.target.y - self.y
        distance = (dx ** 2 + dy ** 2) ** 0.5

        if distance <= self._SPEED or distance == 0:
            # Impacto: aplicar daño directamente al HP del enemigo
            self.target.health -= self.damage
            return True   # Proyectil consumido

        # Avanzar normalizando el vector y multiplicando por la velocidad
        factor = self._SPEED / distance
        self.x += dx * factor
        self.y += dy * factor
        return False

    def draw(self, screen: pygame.Surface):
        """
        Dibuja el proyectil como un círculo sólido.

        Parámetros:
            screen: Surface principal de pygame.
        """
        pygame.draw.circle(
            screen, PROJECTILE_COLOR,
            (int(self.x), int(self.y)),
            self._RADIUS
        )
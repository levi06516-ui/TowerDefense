"""
main.py — Punto de entrada del juego.

Diseño: módulo minimalista que solo inicializa pygame, crea la ventana
y ejecuta el game loop principal. Toda la lógica del juego vive en game.py;
main.py simplemente orquesta el ciclo de vida de la aplicación.

Game loop estándar de pygame:
    1. Limitar FPS con clock.tick().
    2. Procesar eventos (input del usuario).
    3. Actualizar el estado del juego.
    4. Dibujar el frame actual.
    5. Mostrar el frame con display.flip().
"""

import pygame
from config import WIDTH, HEIGHT, FPS
from game import Game


def main():
    """
    Función principal: inicializa pygame y ejecuta el game loop.

    Responsabilidades:
        - Inicializar el módulo pygame y crear la ventana.
        - Instanciar Game, que carga todos los assets en su __init__.
        - Iterar el game loop hasta que el usuario cierre la ventana.
        - Delegar el manejo de eventos y el dibujado a la instancia de Game.
        - Llamar pygame.quit() al salir para liberar recursos del sistema.
    """
    pygame.init()

    # Crear la ventana con el tamaño definido en config.py
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Tower Defense")

    # Reloj para controlar la tasa de refresco (FPS)
    clock = pygame.time.Clock()

    # Instancia principal del juego — carga assets y establece el estado inicial
    game = Game(screen)
    running = True

    while running:
        # ── 1. Controlar FPS ──────────────────────────────────────────────
        # clock.tick() bloquea hasta que haya pasado 1/FPS segundos,
        # garantizando que el juego no corra más rápido que FPS frames/s.
        clock.tick(FPS)

        # ── 2. Procesar eventos ───────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False   # Cerrar la ventana termina el loop
            else:
                # Game.handle_event() distribuye el evento según el estado
                # actual (menu, playing, paused, game_over, win)
                game.handle_event(event)

        # ── 3 & 4. Actualizar y dibujar ───────────────────────────────────
        # Game.draw() llama internamente a Game.update() cuando el estado
        # es "playing", para garantizar que el estado se actualiza justo
        # antes de renderizar el frame.
        game.draw()

        # ── 5. Mostrar el frame ───────────────────────────────────────────
        # flip() intercambia el buffer trasero (donde dibujamos) con el
        # buffer frontal (lo que ve el usuario), eliminando el parpadeo.
        pygame.display.flip()

    # Liberar recursos de pygame al terminar
    pygame.quit()


if __name__ == "__main__":
    main()
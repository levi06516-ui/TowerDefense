"""
game.py — Clase Game: núcleo del juego.

Diseño (máquina de estados):
    Game encapsula todo el estado y la lógica de la partida.
    main.py solo llama a tres métodos públicos:
        - handle_event(event) → procesa input del usuario
        - draw()              → actualiza el estado y renderiza el frame
        - (update() es llamado internamente por draw())

Estados posibles:
    "menu"      → pantalla de inicio
    "playing"   → partida activa
    "paused"    → partida pausada
    "game_over" → el jugador perdió
    "win"       → el jugador completó todas las oleadas

Estructuras de datos usadas:
    deque (collections)  → _spawn_queue: cola FIFO de enemigos por spawnear.
    CircularQueue        → _enemy_queue: cola circular de enemigos activos.
    list como stack      → undo_stack / redo_stack: historial de torres.
    list                 → enemies, towers, projectiles: listas activas.
    set                  → _grid_blocked: celdas bloqueadas de la cuadrícula.
"""

from __future__ import annotations

import pygame
from collections import deque

from config import (
    WIDTH, HEIGHT, PATH, WAVES, TOWER_TYPES, TOWER_LIST,
    STARTING_COINS, STARTING_HEALTH, COINS_PER_KILL, COINS_PER_WAVE,
    SCORE_PER_KILL, SCORE_PER_WAVE, HP_SCALE_PER_WAVE,
    BACKGROUND_IMG, COIN_IMG,
    CELL_SIZE, GRID_COLS, GRID_ROWS,
    GRID_FREE_COLOR, GRID_BLOCKED_COLOR, GRID_HOVER_COLOR, GRID_TOWER_COLOR,
)
from enemy import Cozy, BossCozy
from tower import Tower
from projectile import Projectile
from utils import CircularQueue, is_on_path, tower_at_position
import ui


class Game:
    """
    Máquina de estados del juego Tower Defense.

    Centraliza: assets, audio, estado de partida, oleadas, cuadrícula,
    eventos de input, lógica de actualización y renderizado.
    """

    # ── Constantes de clase ───────────────────────────────────────────────────

    WAVE_MSG_DURATION = 120   # Frames que dura el mensaje de "Wave N!" en pantalla
    SPAWN_INTERVAL    = 40    # Frames entre el spawn de un enemigo y el siguiente

    # Rect del panel de selección de torres — debe coincidir con ui.draw_tower_panel
    _PANEL_RECT = pygame.Rect(10, HEIGHT - 110, 320, 100)

    # ══════════════════════════════════════════════════════════════════════════
    # INICIALIZACIÓN
    # ══════════════════════════════════════════════════════════════════════════

    def __init__(self, screen: pygame.Surface):
        """
        Inicializa el juego: carga assets, configura audio y establece estado.

        Solo se llama una vez desde main.py al arrancar el programa.
        Los assets (imágenes, sonidos) se cargan aquí para no repetir
        la lectura de disco en cada partida.

        Parámetros:
            screen: Surface principal creada por pygame.display.set_mode().
        """
        self.screen = screen

        # ── Assets gráficos ───────────────────────────────────────────────
        # Fondo del mapa escalado al tamaño exacto de la ventana
        self.bg = pygame.transform.scale(
            pygame.image.load(BACKGROUND_IMG), (WIDTH, HEIGHT)
        )
        # Ícono de monedas para el HUD (32×32 px)
        self.coin_img = pygame.transform.scale(
            pygame.image.load(COIN_IMG), (32, 32)
        )
        # Imágenes de torres para el panel de selección (40×40 px cada una)
        self.tower_images = {
            t: pygame.transform.scale(
                pygame.image.load(TOWER_TYPES[t]["image"]).convert_alpha(), (40, 40)
            )
            for t in TOWER_LIST
        }

        # ── Audio ─────────────────────────────────────────────────────────
        pygame.mixer.init()
        self.game_over_sfx = pygame.mixer.Sound("assets/game_over.mp3")
        self.game_over_sfx.set_volume(0.3)
        pygame.mixer.music.load("assets/marcha_imperial.mp3")
        pygame.mixer.music.set_volume(0.7)

        # ── Cuadrícula ────────────────────────────────────────────────────
        # Precalcular celdas bloqueadas (camino + HUD): se hace una sola vez
        # porque el camino y el layout no cambian durante la partida.
        self._grid_blocked = self._compute_blocked_cells()
        # Surface reutilizable para dibujar la cuadrícula sin allocar cada frame
        self._grid_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

        # ── Estado inicial ────────────────────────────────────────────────
        self.state = "menu"
        self._reset_state()

    # ══════════════════════════════════════════════════════════════════════════
    # CUADRÍCULA
    # ══════════════════════════════════════════════════════════════════════════

    def _compute_blocked_cells(self) -> set:
        """
        Precalcula el conjunto de celdas que no pueden recibir torres.

        Una celda está bloqueada si:
            a) Su centro está dentro de la zona del HUD superior (y < 55)
               o del panel de torres inferior (y > HEIGHT - 115).
            b) Su centro está sobre o muy cerca del camino de enemigos
               (radio de tolerancia = CELL_SIZE).

        Diseño: se ejecuta una sola vez en __init__ y el resultado se
        guarda en self._grid_blocked (set de tuplas (col, row)).
        La búsqueda posterior es O(1) gracias al set.

        Retorna:
            set de tuplas (col, row) con las celdas no disponibles.
        """
        blocked = set()
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                # Centro en píxeles de la celda
                cx = col * CELL_SIZE + CELL_SIZE // 2
                cy = row * CELL_SIZE + CELL_SIZE // 2
                # Bloquear áreas reservadas para la UI
                if cy < 55 or cy > HEIGHT - 115:
                    blocked.add((col, row))
                    continue
                # Bloquear celdas sobre el camino de enemigos
                if is_on_path(cx, cy, PATH, tolerance=CELL_SIZE):
                    blocked.add((col, row))
        return blocked

    def _pixel_to_cell(self, px: int, py: int) -> tuple:
        """
        Convierte coordenadas de píxel a índices (col, row) de la cuadrícula.

        Diseño: división entera por CELL_SIZE mapea cualquier punto al
        índice de la celda que lo contiene. O(1).

        Parámetros:
            px, py: Coordenadas en píxeles (normalmente posición del mouse).

        Retorna:
            Tupla (col, row) — índices de la celda.
        """
        return px // CELL_SIZE, py // CELL_SIZE

    def _cell_to_center(self, col: int, row: int) -> tuple:
        """
        Calcula el centro en píxeles de una celda de la cuadrícula.

        Usado para hacer snap de la posición de la torre al centro exacto
        de la celda donde el jugador hizo click.

        Parámetros:
            col, row: Índices de la celda.

        Retorna:
            Tupla (cx, cy) — coordenadas del centro en píxeles.
        """
        return col * CELL_SIZE + CELL_SIZE // 2, row * CELL_SIZE + CELL_SIZE // 2

    def _cell_has_tower(self, col: int, row: int) -> bool:
        """
        Verifica si ya hay una torre en la celda (col, row).

        Diseño: compara el centro de la celda con la posición de cada
        torre activa. Con el sistema de snap garantizado, la comparación
        exacta == es suficiente. Complejidad: O(n) sobre las torres.

        Parámetros:
            col, row: Índices de la celda.

        Retorna:
            True si la celda ya tiene una torre, False si está libre.
        """
        cx, cy = self._cell_to_center(col, row)
        return any(t.x == cx and t.y == cy for t in self.towers)

    def _draw_grid(self, hovered_cell=None):
        """
        Dibuja la cuadrícula semitransparente sobre el fondo del juego.

        La cuadrícula proporciona retroalimentación visual al jugador:
            - Blanco muy transparente → celda libre (puede colocar torre)
            - Rojo semitransparente   → celda bloqueada (camino o UI)
            - Azul                    → celda bajo el cursor (hover)
            - Verde                   → celda ocupada por una torre

        Diseño de rendimiento:
            - Se reutiliza self._grid_surf en lugar de crear una Surface
              nueva cada frame.
            - Se llama fill((0,0,0,0)) para limpiar el frame anterior
              antes de redibujar.

        Parámetros:
            hovered_cell: Tupla (col, row) de la celda bajo el cursor,
                          o None si el cursor no está sobre el mapa.
        """
        self._grid_surf.fill((0, 0, 0, 0))   # Limpiar el frame anterior

        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                rx   = col * CELL_SIZE
                ry   = row * CELL_SIZE
                cell = (col, row)

                # Determinar el color según el estado de la celda
                if cell in self._grid_blocked:
                    color = GRID_BLOCKED_COLOR    # Rojo: no disponible
                elif self._cell_has_tower(col, row):
                    color = GRID_TOWER_COLOR      # Verde: ocupada
                elif cell == hovered_cell:
                    color = GRID_HOVER_COLOR      # Azul: hover del mouse
                else:
                    color = GRID_FREE_COLOR       # Blanco: libre

                # Fondo semitransparente de la celda
                pygame.draw.rect(self._grid_surf, color,
                                 (rx, ry, CELL_SIZE, CELL_SIZE))
                # Borde de la celda (muy tenue para no distraer)
                pygame.draw.rect(self._grid_surf, (255, 255, 255, 18),
                                 (rx, ry, CELL_SIZE, CELL_SIZE), 1)

        self.screen.blit(self._grid_surf, (0, 0))

    # ══════════════════════════════════════════════════════════════════════════
    # ESTADO DE PARTIDA
    # ══════════════════════════════════════════════════════════════════════════

    def _reset_state(self):
        """
        Reinicia todas las variables de la partida a sus valores iniciales.

        Se llama en dos situaciones:
            1. Al iniciar una nueva partida desde el menú.
            2. Al hacer "Play Again" desde game_over o win.

        
        """
        # ── Progreso de oleadas ───────────────────────────────────────────
        self.wave_index  = 0   # Índice en la lista WAVES (0-based)
        self.wave_number = 1   # Número mostrado al jugador (1-based)

        # ── Recursos del jugador ──────────────────────────────────────────
        self.player_health = STARTING_HEALTH   # Vidas del jugador
        self.coins         = STARTING_COINS    # Monedas iniciales
        self.score         = 0                 # Puntuación acumulada

        # ── Listas de entidades activas ───────────────────────────────────
        self.enemies:     list = []   # Enemigos en pantalla
        self.towers:      list = []   # Torres colocadas
        self.projectiles: list = []   # Proyectiles en vuelo

        # ── Stacks de undo/redo ───────────────────────────────────────────
        # Diseño: listas de Python usadas como pilas (LIFO).
        # undo_stack: guarda instancias de Tower colocadas (para deshacer).
        # redo_stack: guarda tuplas (x, y, tipo) de torres deshechas (para rehacer).
        self.undo_stack: list = []
        self.redo_stack: list = []

        # ── Cola de spawn (deque) ─────────────────────────────────────────
        # Cola FIFO que contiene los enemigos que faltan por spawnear
        # en la oleada actual. _spawn_enemies() hace popleft() cada
        # SPAWN_INTERVAL frames para soltar un enemigo a la vez.
        self._spawn_queue: deque = deque()
        self._spawn_timer = 0       # Contador de frames desde el último spawn
        self._wave_active = False   # True mientras hay oleada en curso

        # ── Mensaje de oleada ─────────────────────────────────────────────
        self._wave_msg_text  = ""   # Texto del mensaje ("Wave 1!", etc.)
        self._wave_msg_timer = 0    # Frames restantes para mostrar el mensaje

        # ── Cola circular de enemigos ─────────────────────────────────────
        # Estructura de datos requerida por el enunciado del proyecto.
        # Registra a cada enemigo al entrar al campo de batalla.
        self._enemy_queue = CircularQueue(200)

        # ── UI y control ──────────────────────────────────────────────────
        self._selected_tower          = "basic"   # Tipo de torre seleccionado
        self._hovered_tower: Tower | None = None  # Torre bajo el cursor (para tooltip)
        self._hovered_cell            = None      # Celda bajo el cursor (para cuadrícula)

        # Bandera para reproducir el sfx de game over solo una vez
        self._game_over_sfx_played = False

        # ── Contador de enemigos de la oleada ────────────────────────────
        # Lleva la cuenta de enemigos que aún no han sido resueltos
        # (ni muertos ni escapados). La oleada solo avanza cuando llega a 0.
        self._enemies_remaining = 0

    # ══════════════════════════════════════════════════════════════════════════
    # GESTIÓN DE OLEADAS
    # ══════════════════════════════════════════════════════════════════════════

    def _start_wave(self):
        """
        Prepara la cola de spawn para la oleada actual.

        Diseño:
            1. Lee la configuración de la oleada (cozy, boss, speed) desde WAVES.
            2. Calcula el bonus de HP proporcional al índice de oleada.
            3. Crea instancias de Cozy y BossCozy con los parámetros escalados
               y las encola en _spawn_queue (deque FIFO).
            4. Los bosses siempre van al final de la cola (spawn tardío).
            5. Registra el total de enemigos en _enemies_remaining para saber
               cuándo termina la oleada (incluye muertos y escapados).

        No hace nada si ya se completaron todas las oleadas.
        """
        if self.wave_index >= len(WAVES):
            return   # No hay más oleadas; el juego ya debería ser "win"

        wave_data = WAVES[self.wave_index]
        speed_m   = wave_data.get("speed", 1.0)
        hp_bonus  = HP_SCALE_PER_WAVE * self.wave_index   # Escala lineal de HP

        # Limpiar la cola y reiniciar el timer de spawn
        self._spawn_queue.clear()
        self._spawn_timer = 0
        self._wave_active = True

        # Mostrar mensaje de oleada en pantalla
        self._wave_msg_text  = f"Wave {self.wave_number}!"
        self._wave_msg_timer = self.WAVE_MSG_DURATION

        # Encolar enemigos normales (Cozy) — enqueue: O(1) cada uno
        for _ in range(wave_data.get("cozy", 0)):
            self._spawn_queue.append(
                Cozy(list(PATH), speed_mult=speed_m, hp_bonus=hp_bonus)
            )

        # Encolar jefes (BossCozy) al final de la cola — aparecen últimos
        for _ in range(wave_data.get("boss", 0)):
            self._spawn_queue.append(
                BossCozy(list(PATH), speed_mult=speed_m, hp_bonus=hp_bonus)
            )

        # Total de enemigos de esta oleada — se decrementa al morir o escapar
        self._enemies_remaining = len(self._spawn_queue)

    def _advance_wave(self):
        """
        Procesa el fin de una oleada completada (todos los enemigos resueltos).

        Acciones:
            1. Otorgar bonus de monedas y puntos al jugador.
            2. Incrementar los índices de oleada.
            3. Si no quedan más oleadas → estado "win".
            4. Si quedan oleadas → iniciar la siguiente con _start_wave().

        Llamado por: _check_wave_end() cuando _enemies_remaining == 0.
        """
        self.coins += COINS_PER_WAVE
        self.score += SCORE_PER_WAVE
        self.wave_index  += 1
        self.wave_number += 1

        if self.wave_index >= len(WAVES):
            # El jugador completó todas las oleadas → victoria
            pygame.mixer.music.stop()
            self.state = "win"
        else:
            # Iniciar la siguiente oleada sin pausa
            self._start_wave()

    # ══════════════════════════════════════════════════════════════════════════
    # LÓGICA DE ACTUALIZACIÓN (llamada una vez por frame)
    # ══════════════════════════════════════════════════════════════════════════

    def update(self):
        """
        Actualiza el estado completo del juego por un frame.

        Orden de actualización (importa para la correcta detección de eventos):
            1. Spawnear nuevos enemigos desde la cola.
            2. Mover enemigos, detectar kills y escapes.
            3. Disparar torres y crear proyectiles.
            4. Mover proyectiles, detectar impactos.
            5. Decrementar el timer del mensaje de oleada.
            6. Verificar game over ANTES de avanzar oleada.
            7. Verificar si la oleada terminó.

        Solo debe llamarse cuando state == "playing".
        """
        self._spawn_enemies()
        self._update_enemies()
        self._update_towers()
        self._update_projectiles()

        # Cuenta regresiva del mensaje de oleada en pantalla
        if self._wave_msg_timer > 0:
            self._wave_msg_timer -= 1

        # Verificar game over ANTES de avanzar oleada para evitar
        # que una oleada "termine" cuando el jugador ya perdió.
        if self.player_health <= 0:
            pygame.mixer.music.stop()
            if not self._game_over_sfx_played:
                self.game_over_sfx.play()
                self._game_over_sfx_played = True
            self.state = "game_over"
            return   # Salir sin procesar el fin de oleada

        self._check_wave_end()

    def _spawn_enemies(self):
        """
        Saca un enemigo de _spawn_queue y lo añade al campo de batalla.

        Diseño del spawn cadenciado:
            - Solo actúa si hay una oleada activa y quedan enemigos en cola.
            - Incrementa _spawn_timer cada frame.
            - Cuando alcanza SPAWN_INTERVAL, hace popleft() en la deque
              (O(1)) para obtener el siguiente enemigo y lo activa.
            - Enqueue en _enemy_queue (cola circular) para registrarlo.

        Resultado: los enemigos aparecen uno a uno cada SPAWN_INTERVAL frames,
        no todos a la vez, creando el efecto de oleada escalonada.
        """
        if not self._wave_active or not self._spawn_queue:
            return

        self._spawn_timer += 1
        if self._spawn_timer >= self.SPAWN_INTERVAL:
            # Dequeue de _spawn_queue (deque FIFO) — O(1)
            enemy = self._spawn_queue.popleft()
            # Añadir a la lista activa y a la cola circular
            self.enemies.append(enemy)
            self._enemy_queue.enqueue(enemy)   # Cola circular: O(1)
            self._spawn_timer = 0

    def _update_enemies(self):
        """
        Actualiza el estado de cada enemigo activo: movimiento, muerte y escape.

        Para cada enemigo en la lista (copia para iterar de forma segura):
            - Si ya murió (HP ≤ 0): eliminar, otorgar recompensa, decrementar contador.
            - Si move() devuelve True (llegó al final): eliminar, quitar vida al jugador.
            - Si sigue en camino: dibujar en pantalla.

        Diseño de la copia (enemies[:]): iterar sobre una copia evita el
        problema de modificar la lista mientras se recorre.

        Interrupción anticipada: si player_health ≤ 0 durante el loop,
        se interrumpe para no seguir procesando (el juego terminará).
        """
        for enemy in self.enemies[:]:
            if self.player_health <= 0:
                break   # El jugador ya perdió; no procesar más

            if enemy.is_dead:
                # Enemigo eliminado por daño de torre
                self.enemies.remove(enemy)
                self.coins += COINS_PER_KILL
                self.score += SCORE_PER_KILL
                self._enemies_remaining -= 1   # Contabilizar como resuelto
                continue

            if enemy.move():
                # Enemigo llegó al final del camino → el jugador pierde
                self.enemies.remove(enemy)
                self.player_health = 0         # Game over inmediato
                self._enemies_remaining -= 1
            else:
                # Enemigo sigue en camino → dibujar su sprite
                enemy.draw(self.screen)

    def _update_towers(self):
        """
        Actualiza cada torre: intenta disparar y dibuja el sprite.

        Para cada torre activa:
            1. tower.shoot() verifica si hay enemigos en rango y dispara.
            2. tower.draw() renderiza el sprite en pantalla.
            3. Si es la torre bajo el cursor, dibuja el preview de rango.

        Diseño: las torres no tienen lógica de movimiento; solo disparan
        y se dibujan. La lista self.towers no cambia en este método.
        """
        for tower in self.towers:
            tower.shoot(self.enemies, self.projectiles)
            tower.draw(self.screen)
            if tower is self._hovered_tower:
                tower.draw_range_preview(self.screen)

    def _update_projectiles(self):
        """
        Mueve cada proyectil y detecta impactos o invalidaciones.

        Para cada proyectil (copia para iterar de forma segura):
            - p.move() devuelve True si el proyectil debe eliminarse
              (impactó al objetivo o el objetivo desapareció).
            - Si no, dibuja el proyectil en su nueva posición.

        La lista self.projectiles puede crecer (shoot()) y encogerse
        (impacto) en el mismo frame; la copia evita inconsistencias.
        """
        for p in self.projectiles[:]:
            if p.move(self.enemies):
                self.projectiles.remove(p)   # Proyectil consumido
            else:
                p.draw(self.screen)          # Proyectil en vuelo

    def _check_wave_end(self):
        """
        Verifica si la oleada actual terminó y avanza a la siguiente.

        Condición de fin de oleada:
            - La oleada está activa (_wave_active).
            - No quedan enemigos por spawnear (_spawn_queue vacía).
            - Todos los enemigos han sido resueltos (_enemies_remaining == 0).
              Esto incluye tanto muertos como escapados, evitando que la
              oleada avance solo por escapes sin game over.

        Seguro extra: si wave_index superó las oleadas disponibles,
        forzar el estado "win" directamente.
        """
        if self.wave_index >= len(WAVES):
            pygame.mixer.music.stop()
            self.state = "win"
            return

        if (self._wave_active
                and not self._spawn_queue
                and self._enemies_remaining <= 0):
            self._wave_active = False
            self._advance_wave()

    # ══════════════════════════════════════════════════════════════════════════
    # MANEJO DE EVENTOS (input del usuario)
    # ══════════════════════════════════════════════════════════════════════════

    def handle_event(self, event: pygame.event.Event):
        """
        Distribuye el evento al manejador correspondiente según el estado.

        Diseño: despacho simple por estado. Cada estado tiene su propio
        método _handle_X() con la lógica específica de ese contexto.

        Parámetros:
            event: Evento de pygame capturado en el game loop de main.py.
        """
        if self.state == "menu":
            self._handle_menu(event)
        elif self.state == "playing":
            self._handle_playing(event)
        elif self.state == "paused":
            self._handle_paused(event)
        elif self.state in ("game_over", "win"):
            self._handle_end_screen(event)

    def _handle_menu(self, event):
        """
        Procesa eventos en la pantalla de menú.

        Acción: ENTER → iniciar partida.
            1. Reiniciar el estado de la partida.
            2. Cargar la primera oleada en _spawn_queue.
            3. Cambiar estado a "playing".
            4. Iniciar la música en loop infinito.

        Parámetros:
            event: Evento de pygame.
        """
        if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            self._reset_state()
            self._start_wave()
            self.state = "playing"
            pygame.mixer.music.play(-1)   # -1 = loop infinito

    def _handle_paused(self, event):
        """
        Procesa eventos en el estado de pausa.

        Acciones disponibles:
            - Tecla P o click en botón "II" → reanudar la partida.

        Parámetros:
            event: Evento de pygame.
        """
        if event.type == pygame.KEYDOWN and event.key == pygame.K_p:
            self.state = "playing"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if ui.PAUSE_RECT.collidepoint(event.pos):
                self.state = "playing"

    def _handle_end_screen(self, event):
        """
        Procesa eventos en las pantallas de game_over y win.

        Acciones disponibles:
            - Click en "Play Again" o tecla ENTER → volver al menú.
            - Click en "Quit" o tecla ESC → cerrar el juego.

        Diseño: el rect correcto (GO_* o WIN_*) se selecciona según
        el estado actual para reutilizar el mismo manejador.

        Parámetros:
            event: Evento de pygame.
        """
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            again_rect = ui.GO_AGAIN_RECT if self.state == "game_over" else ui.WIN_AGAIN_RECT
            quit_rect  = ui.GO_QUIT_RECT  if self.state == "game_over" else ui.WIN_QUIT_RECT

            if again_rect.collidepoint(mx, my):
                self.game_over_sfx.stop()   # Detener sfx antes de resetear
                self._reset_state()
                self.state = "menu"
            elif quit_rect.collidepoint(mx, my):
                pygame.quit()
                raise SystemExit

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                self.game_over_sfx.stop()
                self._reset_state()
                self.state = "menu"
            elif event.key == pygame.K_ESCAPE:
                pygame.quit()
                raise SystemExit

    def _handle_playing(self, event):
        """
        Procesa todos los eventos disponibles durante la partida activa.

        Teclado:
            1 / 2 / 3 → seleccionar tipo de torre (basic / sniper / rapid)
            Z         → deshacer última torre (undo stack pop)
            Y         → rehacer torre deshecha (redo stack pop + push)
            P         → pausar la partida

        Mouse botón izquierdo:
            - Click en botón Undo   → _undo()
            - Click en botón Redo   → _redo()
            - Click en botón Pausa  → pausar
            - Click en panel torres → seleccionar tipo de torre
            - Click en el mapa      → _try_place_tower()

        Mouse botón derecho:
            - Click sobre una torre → _try_sell_tower()

        Mouse movimiento:
            - Actualiza _hovered_tower (para mostrar tooltip y rango)
            - Actualiza _hovered_cell (para highlight en la cuadrícula)

        Parámetros:
            event: Evento de pygame.
        """
        if event.type == pygame.KEYDOWN:
            key = event.key
            if key == pygame.K_1:
                self._selected_tower = "basic"
            elif key == pygame.K_2:
                self._selected_tower = "sniper"
            elif key == pygame.K_3:
                self._selected_tower = "rapid"
            elif key == pygame.K_z:
                # Undo: pop del stack, reembolso de monedas
                self.coins += self._undo()
            elif key == pygame.K_y:
                self._redo()
            elif key == pygame.K_p:
                self.state = "paused"

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if ui.UNDO_RECT.collidepoint(mx, my):
                self.coins += self._undo()
            elif ui.REDO_RECT.collidepoint(mx, my):
                self._redo()
            elif ui.PAUSE_RECT.collidepoint(mx, my):
                self.state = "paused"
            elif self._PANEL_RECT.collidepoint(mx, my):
                # Click en el panel inferior → detectar qué torre se seleccionó
                # Las torres están espaciadas cada 100 px desde panel.x+55
                panel_x = self._PANEL_RECT.x
                for i, t_type in enumerate(TOWER_LIST):
                    tx = panel_x + 55 + i * 100
                    if abs(mx - tx) <= 30:
                        self._selected_tower = t_type
                        break
            else:
                # Click en el mapa → intentar colocar torre en la celda
                self._try_place_tower(mx, my)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            # Click derecho → vender torre en la celda clickeada
            mx, my = event.pos
            self._try_sell_tower(mx, my)

        elif event.type == pygame.MOUSEMOTION:
            mx, my = event.pos
            # Actualizar la torre bajo el cursor (para tooltip y preview de rango)
            self._hovered_tower = next(
                (t for t in self.towers
                 if abs(t.x - mx) <= CELL_SIZE // 2 and abs(t.y - my) <= CELL_SIZE // 2),
                None,
            )
            # Actualizar la celda bajo el cursor (para highlight en la cuadrícula)
            self._hovered_cell = self._pixel_to_cell(mx, my)

    # ══════════════════════════════════════════════════════════════════════════
    # GESTIÓN DE TORRES
    # ══════════════════════════════════════════════════════════════════════════

    def _try_place_tower(self, mx: int, my: int):
        """
        Intenta colocar una torre en la celda de la cuadrícula más cercana al click.

        Validaciones (en orden):
            1. El click no debe estar en el panel de torres ni en el HUD.
            2. El jugador debe tener suficientes monedas.
            3. La celda no debe estar bloqueada (camino o UI).
            4. La celda no debe estar ya ocupada por otra torre.

        Si todas pasan:
            - Calcula el centro exacto de la celda (snap).
            - Crea una instancia de Tower en ese centro.
            - Añade la torre a towers y al undo_stack (push en el stack).
            - Limpia el redo_stack (una nueva acción invalida el historial de redo).
            - Descuenta el costo de las monedas.

        Estructura de datos: undo_stack.append() → O(1) push en la pila.

        Parámetros:
            mx, my: Coordenadas del click en píxeles.
        """
        if self._PANEL_RECT.collidepoint(mx, my) or my < 50:
            return   # Click en zona de UI, ignorar

        col, row = self._pixel_to_cell(mx, my)
        cell     = (col, row)
        cost     = TOWER_TYPES[self._selected_tower]["cost"]

        if (self.coins < cost
                or cell in self._grid_blocked
                or self._cell_has_tower(col, row)):
            return   # Colocación inválida

        # Snap al centro de la celda para alineación perfecta en la cuadrícula
        cx, cy = self._cell_to_center(col, row)
        tower  = Tower(cx, cy, self._selected_tower)

        self.towers.append(tower)
        self.undo_stack.append(tower)   # Push en el stack de undo: O(1)
        self.redo_stack.clear()         # Nueva acción invalida el historial de redo
        self.coins -= cost

    def _try_sell_tower(self, mx: int, my: int):
        """
        Vende la torre ubicada en la celda donde el jugador hizo click derecho.

        Diseño:
            1. Convierte las coordenadas del click a (col, row).
            2. Calcula el centro de esa celda.
            3. Busca una torre cuya posición coincida exactamente con ese centro.
            4. Si la encuentra: la elimina de towers y de undo_stack,
               y reembolsa sell_value monedas al jugador.

        La comparación exacta == funciona gracias al snap garantizado
        por _try_place_tower().

        Parámetros:
            mx, my: Coordenadas del click derecho en píxeles.
        """
        col, row = self._pixel_to_cell(mx, my)
        cx, cy   = self._cell_to_center(col, row)

        for tower in self.towers[:]:
            if tower.x == cx and tower.y == cy:
                self.towers.remove(tower)
                self.coins += tower.sell_value
                # Limpiar del undo_stack si la torre estaba registrada
                if tower in self.undo_stack:
                    self.undo_stack.remove(tower)
                break   # Solo hay una torre por celda

    def _undo(self) -> int:
        """
        Deshace la última torre colocada (pop del undo stack).

        Diseño (stack LIFO):
            1. Pop del undo_stack para obtener la última torre.
            2. Eliminar esa torre de la lista activa.
            3. Push en redo_stack con los datos mínimos para recrearla.
            4. Devolver el costo de la torre para reembolsarlo al jugador.

        Retorna:
            El costo de la torre deshecha (monedas a devolver),
            o 0 si el stack estaba vacío.
        """
        if not self.undo_stack:
            return 0

        tower = self.undo_stack.pop()          # Pop del stack: O(1)
        if tower in self.towers:
            self.towers.remove(tower)
        # Guardar datos mínimos para poder recrear la torre en _redo()
        self.redo_stack.append((tower.x, tower.y, tower.tipo))
        return TOWER_TYPES[tower.tipo]["cost"]  # Reembolso completo

    def _redo(self):
        """
        Rehace la última torre deshecha (pop del redo stack + push en undo).

        Diseño (stack LIFO):
            1. Pop del redo_stack para obtener los datos de la torre.
            2. Verificar que el jugador tenga monedas suficientes.
            3. Recrear la torre en la misma posición y tipo original.
            4. Push en undo_stack para que pueda deshacerse de nuevo.
            5. Descontar el costo de las monedas.

        No hace nada si el redo_stack está vacío o las monedas no alcanzan.
        """
        if not self.redo_stack:
            return

        x, y, tipo = self.redo_stack.pop()   # Pop del redo stack: O(1)
        cost = TOWER_TYPES[tipo]["cost"]

        if self.coins < cost:
            # Sin monedas suficientes: volver a pushear para no perder el redo
            self.redo_stack.append((x, y, tipo))
            return

        tower = Tower(x, y, tipo)
        self.towers.append(tower)
        self.undo_stack.append(tower)   # Push en undo: O(1)
        self.coins -= cost

    # ══════════════════════════════════════════════════════════════════════════
    # RENDERIZADO
    # ══════════════════════════════════════════════════════════════════════════

    def draw(self):
        """
        Renderiza el frame actual según el estado del juego.

        Diseño del orden de capas (de fondo a frente):
            1. Fondo (bg image)
            2. Cuadrícula semitransparente
            3. Sprites de enemigos, torres y proyectiles (via update())
            4. HUD (salud, oleada, monedas, puntuación)
            5. Panel de selección de torres
            6. Overlays (pausa, game over, win, mensaje de oleada)

        En estado "playing", update() se llama dentro de draw() para
        garantizar que el estado se actualiza justo antes de renderizar.
        Si update() cambia el estado (p.ej. a "game_over"), se omite
        el dibujado de la UI de juego para ese frame.
        """
        if self.state == "menu":
            # Solo el menú — no hay cuadrícula ni HUD
            ui.draw_menu(self.screen, self.bg)

        elif self.state == "playing":
            # Capa 1: fondo
            self.screen.blit(self.bg, (0, 0))
            # Capa 2: cuadrícula con highlight de la celda bajo el cursor
            self._draw_grid(hovered_cell=self._hovered_cell)
            # Capas 3+: update() dibuja enemigos, torres y proyectiles;
            # también puede cambiar self.state a "game_over"
            self.update()
            # Solo dibujar UI si la partida sigue activa tras update()
            if self.state == "playing":
                ui.draw_wave_message(self.screen, self._wave_msg_text, self._wave_msg_timer)
                ui.draw_tower_panel(self.screen, self.tower_images, self._selected_tower, self.coins)
                ui.draw_hud(
                    self.screen, self.coin_img,
                    self.player_health, self.wave_number, self.score, self.coins,
                    self.undo_stack, self.redo_stack,
                )
                if self._hovered_tower:
                    mx, my = pygame.mouse.get_pos()
                    ui.draw_tower_tooltip(self.screen, self._hovered_tower, mx, my)

        elif self.state == "paused":
            # En pausa: dibujar el mundo estático sin llamar a update()
            self.screen.blit(self.bg, (0, 0))
            self._draw_grid(hovered_cell=None)   # Sin highlight en pausa
            for enemy in self.enemies:
                enemy.draw(self.screen)
            for tower in self.towers:
                tower.draw(self.screen)
            for p in self.projectiles:
                p.draw(self.screen)
            ui.draw_tower_panel(self.screen, self.tower_images, self._selected_tower, self.coins)
            ui.draw_hud(
                self.screen, self.coin_img,
                self.player_health, self.wave_number, self.score, self.coins,
                self.undo_stack, self.redo_stack,
            )
            ui.draw_pause(self.screen)

        elif self.state == "game_over":
            self.screen.blit(self.bg, (0, 0))
            ui.draw_game_over(self.screen, self.score, self.wave_number)

        elif self.state == "win":
            self.screen.blit(self.bg, (0, 0))
            if not self._game_over_sfx_played:
                pygame.mixer.music.stop()
                self._game_over_sfx_played = True
            ui.draw_win(self.screen, self.score)
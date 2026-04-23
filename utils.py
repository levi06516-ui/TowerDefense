class CircularQueue:
    """
    Cola circular (circular buffer) de capacidad fija.

    Diseño de la estructura:
        - Array interno de tamaño fijo (_queue).
        - Dos punteros enteros: head (frente) y tail (final).
        - Un contador size para distinguir cola llena de cola vacía
          sin necesidad de dejar un slot vacío.

    Uso en el juego:
        game.py usa esta cola (_enemy_queue) para registrar a cada
        enemigo que entra al campo de batalla. 
    """

    def __init__(self, capacity: int = 200):
        """
        Inicializa la cola con la capacidad indicada.

        Parámetros:
            capacity (int): Número máximo de elementos que puede contener.
                            Por defecto 200, suficiente para cualquier oleada.
        """
        self.capacity = capacity
        self._queue   = [None] * capacity   # Array fijo; None = slot vacío
        self.head     = 0    # Índice del elemento más antiguo (frente)
        self.tail     = 0    # Índice del próximo slot libre (final)
        self.size     = 0    # Cantidad de elementos actualmente en la cola

    # ── Operaciones principales ───────────────────────────────────────────

    def enqueue(self, item):
        """
        Inserta un elemento al final de la cola.

        Si la cola está llena, la operación se ignora silenciosamente.
        En producción se podría lanzar una excepción, pero para el juego
        una capacidad de 200 cubre el peor caso (oleada 12: 23 enemigos).

      
        Parámetros:
            item: Cualquier objeto (en el juego, instancias de Enemy).
        """
        if self.size < self.capacity:
            self._queue[self.tail] = item
            # Avance circular: al llegar al final del array vuelve al índice 0
            self.tail = (self.tail + 1) % self.capacity
            self.size += 1

    def dequeue(self):
        """
        Extrae y devuelve el elemento del frente de la cola (FIFO).

        Devuelve None si la cola está vacía.

        Complejidad: O(1) — solo lee _queue[head] y avanza el puntero.

        Retorna:
            El objeto más antiguo en la cola, o None si está vacía.
        """
        if self.size > 0:
            item = self._queue[self.head]
            self._queue[self.head] = None           # Liberar referencia
            self.head = (self.head + 1) % self.capacity
            self.size -= 1
            return item
        return None

    # ── Consultas de estado ───────────────────────────────────────────────

    def is_empty(self) -> bool:
        """Retorna True si la cola no contiene elementos."""
        return self.size == 0

    def clear(self):
        """
        Vacía la cola y reinicia todos los punteros.

        Usado al resetear la partida para liberar referencias a enemigos
        de la oleada anterior sin necesidad de crear una nueva instancia.
        """
        self._queue = [None] * self.capacity
        self.head   = 0
        self.tail   = 0
        self.size   = 0


# ══════════════════════════════════════════════════════════════════════════════
# FUNCIONES DE GEOMETRÍA
# ══════════════════════════════════════════════════════════════════════════════

def is_on_path(x: float, y: float, path: list, tolerance: int = 30) -> bool:
    """
    Determina si el punto (x, y) está demasiado cerca del camino de enemigos.

    Diseño: para cada segmento del camino se calcula la distancia mínima
    del punto al segmento (proyección ortogonal). Si alguna distancia es
    menor que 'tolerance', el punto se considera sobre el camino.


    
    """
    for i in range(len(path) - 1):
        x1, y1 = path[i]
        x2, y2 = path[i + 1]
        dx = x2 - x1
        dy = y2 - y1
        length_sq = dx * dx + dy * dy

        if length_sq == 0:
            # Segmento degenerado (ambos extremos iguales): distancia al punto
            distance = ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
        else:
            # Proyección clampada al intervalo [0, 1] del segmento
            t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / length_sq))
            px = x1 + t * dx
            py = y1 + t * dy
            distance = ((x - px) ** 2 + (y - py) ** 2) ** 0.5

        if distance < tolerance:
            return True   # Demasiado cerca; no colocar torre

    return False   # Punto seguro


def tower_at_position(x: float, y: float, towers: list, min_dist: int = 30) -> bool:
    """
    Verifica si ya existe una torre colocada cerca del punto (x, y).

    Diseño: búsqueda lineal O(n) sobre la lista de torres activas.
    Con el sistema de cuadrícula nuevo esta función es redundante
    (la celda ya garantiza unicidad), pero se mantiene como validación
    de seguridad adicional.

    Parámetros:
        x, y     : Coordenadas del punto candidato.
        towers   : Lista de instancias de Tower activas.
        min_dist : Distancia mínima entre torres en píxeles (por defecto 30).

    Retorna:
        True  → hay una torre demasiado cerca; no colocar.
        False → posición libre.
    """
    return any(
        ((t.x - x) ** 2 + (t.y - y) ** 2) ** 0.5 < min_dist
        for t in towers
    )
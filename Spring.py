import math
import random

C1, C2, C3, C4 = 2.0, 1.0, 1.0, 0.1
M_ITERACIONES = 2000


def posicionesIniciales(grafo, semilla=None):
    """Coloca los nodos al azar en un cuadrado de area proporcional a n."""
    rnd = random.Random(semilla)
    lado = max(1.0, math.sqrt(grafo.numeroNodos())) * C2 * 2
    return {i: [rnd.uniform(0, lado), rnd.uniform(0, lado)] for i in grafo.nodos}


class EadesSpring:
    """Estado del algoritmo; permite avanzar iteracion por iteracion (para animar)."""

    def __init__(self, grafo, c1=C1, c2=C2, c3=C3, c4=C4, radio=None,
                 pasoMaximo=None, semilla=None, pos=None,
                 M=M_ITERACIONES, enfriamiento=True):
        self.g = grafo
        self.c1, self.c2, self.c3, self.c4 = c1, c2, c3, c4
        self.radio = radio if radio is not None else 3.0 * c2   # corte de repulsion
        self.pasoMaximo = pasoMaximo if pasoMaximo is not None else 2.0 * c2
        self.pos = pos if pos is not None else posicionesIniciales(grafo, semilla)
        self.iteracion = 0
        self.M = M
        self.enfriamiento = enfriamiento
        # Aristas como pares de ids (sin duplicados u-v / v-u) y adyacencia simetrica.
        self.pares = []
        vistos = set()
        self.ady = {i: set() for i in grafo.nodos}
        for a in grafo.aristas:
            u, v = a.u.id, a.v.id
            if u == v:
                continue
            k = (u, v) if u < v else (v, u)
            if k not in vistos:
                vistos.add(k)
                self.pares.append(k)
            self.ady[u].add(v)
            self.ady[v].add(u)

    # ---------- una iteracion: O(n + m) ----------
    def paso(self):
        pos = self.pos
        fuerza = {i: [0.0, 0.0] for i in pos}

        # 1) Atraccion logaritmica en cada arista: O(m)
        for u, v in self.pares:
            dx = pos[v][0] - pos[u][0]
            dy = pos[v][1] - pos[u][1]
            d = math.hypot(dx, dy)
            if d < 1e-9:
                dx, dy, d = random.uniform(-.01, .01), random.uniform(-.01, .01), 0.01
            f = self.c1 * math.log(d / self.c2)
            fx, fy = f * dx / d, f * dy / d
            fuerza[u][0] += fx; fuerza[u][1] += fy
            fuerza[v][0] -= fx; fuerza[v][1] -= fy

        # 2) Repulsion entre no adyacentes cercanos, usando rejilla: O(n) esperado
        r = self.radio
        celdas = {}
        for i, (x, y) in pos.items():
            celdas.setdefault((int(math.floor(x / r)), int(math.floor(y / r))), []).append(i)
        r2 = r * r
        for (cx, cy), nodosCelda in celdas.items():
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    otros = celdas.get((cx + ox, cy + oy))
                    if not otros:
                        continue
                    for u in nodosCelda:
                        pu = pos[u]
                        adyU = self.ady[u]
                        for v in otros:
                            if v == u or v in adyU:
                                continue
                            dx = pu[0] - pos[v][0]
                            dy = pu[1] - pos[v][1]
                            d2 = dx * dx + dy * dy
                            if d2 > r2:
                                continue
                            if d2 < 1e-6:
                                dx, dy = random.uniform(-.01, .01), random.uniform(-.01, .01)
                                d2 = 1e-4
                            d = math.sqrt(d2)
                            f = self.c3 / d2          # c3 / d^2, solo se aplica a u
                            fuerza[u][0] += f * dx / d
                            fuerza[u][1] += f * dy / d

        # 3) Mover: p <- p + c4 * F  (con tope para evitar saltos numericos)
        #    Con enfriamiento el tope baja linealmente hasta casi 0 en la iteracion M;
        #    sin el, los nodos de grado alto (Barabasi, Erdos) oscilan sin parar.
        tope = self.pasoMaximo
        if self.enfriamiento:
            tope *= max(0.02, 1.0 - self.iteracion / max(1, self.M))
        desplazamiento = 0.0
        for i, (fx, fy) in fuerza.items():
            mx, my = self.c4 * fx, self.c4 * fy
            l = math.hypot(mx, my)
            if l > tope:
                mx, my = mx * tope / l, my * tope / l
                l = tope
            pos[i][0] += mx
            pos[i][1] += my
            desplazamiento += l
        self.iteracion += 1
        return desplazamiento / max(1, len(pos))   # movimiento promedio


def disposicionEades(grafo, M=M_ITERACIONES, **kw):
    """Calcula la disposicion completa y devuelve {id: (x, y)}."""
    alg = EadesSpring(grafo, M=M, **kw)
    for _ in range(M):
        alg.paso()
    return {i: tuple(p) for i, p in alg.pos.items()}

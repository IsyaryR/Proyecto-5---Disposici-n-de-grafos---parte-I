"""
Teclas:
    ESPACIO  pausa / continua          R  reinicia con posiciones al azar
    1..6     cambia de modelo           +/-  cambia el numero de nodos (100 / 500)
    S        guarda captura PNG         ESC  salir
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from GrafoLib import (grafoMalla, grafoErdosRenyi, grafoGilbert, grafoGeografico,
                      grafoBarabasiAlbert, grafoDorogovtsevMendes)
from Spring import EadesSpring, M_ITERACIONES

MODELOS = ["malla", "erdos", "gilbert", "geografico", "barabasi", "dorogovtsev"]
TAMANOS = [100,500]
ANCHO, ALTO, MARGEN = 1000-100, 800-100, 40
FONDO, ARISTA, NODO, TEXTO = (250, 250, 247), (150, 160, 175), (40, 90, 170), (30, 30, 30)


def construir(modelo, n):
    """Mismos parametros que Modelostest.py, salvo r del geografico (ver nota)."""
    if modelo == "malla":
        m = math.ceil(math.sqrt(n))
        return grafoMalla(m, math.ceil(n / m))
    if modelo == "erdos":
        return grafoErdosRenyi(n, 2 * n)
    if modelo == "gilbert":
        return grafoGilbert(n, min(0.1, 4 / n))
    if modelo == "geografico":
        # r = 0.3 da miles de aristas con 500 nodos; se usa un r que da grado medio ~6
        return grafoGeografico(n, min(0.3, math.sqrt(6 / (math.pi * n))))
    if modelo == "barabasi":
        return grafoBarabasiAlbert(n, 3)
    if modelo == "dorogovtsev":
        return grafoDorogovtsevMendes(n)
    raise ValueError(f"modelo desconocido: {modelo}")


def aPantalla(pos):
    """Escala las posiciones abstractas al tamano de la ventana conservando proporcion."""
    xs = [p[0] for p in pos.values()]; ys = [p[1] for p in pos.values()]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    esc = min((ANCHO - 2 * MARGEN) / max(maxx - minx, 1e-9),
              (ALTO - 2 * MARGEN - 30) / max(maxy - miny, 1e-9))
    ox = (ANCHO - (maxx - minx) * esc) / 2
    oy = 30 + (ALTO - 30 - (maxy - miny) * esc) / 2
    return {i: (int(ox + (p[0] - minx) * esc), int(oy + (p[1] - miny) * esc))
            for i, p in pos.items()}


def dibujar(pantalla, fuente, g, alg, modelo, mov, pausado):
    import pygame
    pantalla.fill(FONDO)
    p = aPantalla(alg.pos)
    radio = 5 if g.numeroNodos() <= 50 else 3 if g.numeroNodos() <= 200 else 2
    for u, v in alg.pares:
        pygame.draw.aaline(pantalla, ARISTA, p[u], p[v])
    for i in p:
        pygame.draw.circle(pantalla, NODO, p[i], radio)
    info = (f"{modelo}  n={g.numeroNodos()}  m={g.numeroAristas()}  "
            f"iteracion {alg.iteracion}  movimiento medio {mov:.3f}"
            + ("  [PAUSA]" if pausado else ""))
    pantalla.blit(fuente.render(info, True, TEXTO), (10, 8))


def main():
    ap = argparse.ArgumentParser(description="Disposicion Spring de Eades (1984) con pygame")
    ap.add_argument("modelo", nargs="?", default="malla", choices=MODELOS)
    ap.add_argument("n", nargs="?", type=int, default=500)
    ap.add_argument("--iter", type=int, default=M_ITERACIONES,
                    help="iteraciones M (Eades usa 100)")
    ap.add_argument("--sin-enfriar", action="store_true",
                    help="Eades puro: tope de paso fijo (los grafos densos oscilan)")
    ap.add_argument("--semilla", type=int, default=None)
    ap.add_argument("--guardar", metavar="PNG",
                    help="calcula sin ventana y guarda la imagen final")
    a = ap.parse_args()

    if a.guardar:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    pygame.init()
    fuente = pygame.font.SysFont(None, 22)

    modelo, n = a.modelo, a.n
    g = construir(modelo, n)
    alg = EadesSpring(g, semilla=a.semilla, M=a.iter, enfriamiento=not a.sin_enfriar)
    mov = 0.0

    if a.guardar:
        pantalla = pygame.Surface((ANCHO, ALTO))
        for _ in range(a.iter):
            mov = alg.paso()
        dibujar(pantalla, fuente, g, alg, modelo, mov, False)
        pygame.image.save(pantalla, a.guardar)
        print(f"Guardado {a.guardar}: {modelo} n={g.numeroNodos()} m={g.numeroAristas()}")
        return

    pantalla = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Spring de Eades (1984)")
    reloj = pygame.time.Clock()
    pausado, capturas = False, 0
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                pygame.quit(); return
            if e.type == pygame.KEYDOWN:
                nuevo = False
                if e.key == pygame.K_SPACE:
                    pausado = not pausado
                elif e.key == pygame.K_r:
                    nuevo = "reinicio"
                elif pygame.K_1 <= e.key <= pygame.K_6:
                    modelo, nuevo = MODELOS[e.key - pygame.K_1], True
                elif e.unicode in "+=" and e.unicode:
                    n, nuevo = TAMANOS[min(TAMANOS.index(n) + 1, len(TAMANOS) - 1)] if n in TAMANOS else TAMANOS[0], True
                elif e.unicode == "-":
                    n, nuevo = TAMANOS[max(TAMANOS.index(n) - 1, 0)] if n in TAMANOS else TAMANOS[0], True
                elif e.key == pygame.K_s:
                    capturas += 1
                    nombre = f"{modelo}_{n}_{capturas}.png"
                    pygame.image.save(pantalla, nombre); print("Guardado", nombre)
                if nuevo is True:
                    g = construir(modelo, n)
                if nuevo:
                    alg, mov = EadesSpring(g, M=a.iter, enfriamiento=not a.sin_enfriar), 0.0
        if not pausado and alg.iteracion < a.iter:
            mov = alg.paso()
        dibujar(pantalla, fuente, g, alg, modelo, mov, pausado)
        pygame.display.flip()
        reloj.tick(60)


if __name__ == "__main__":
    main()

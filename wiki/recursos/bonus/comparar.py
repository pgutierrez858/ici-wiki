"""Comparar versiones: cada versión de vuestro equipo juega las mismas partidas (las mismas
semillas) y sale una tabla con los turnos de media. Menos es mejor.

Cambiad lo de MAYÚSCULAS y ejecutad (en VS Code, "Comparar versiones" en Ejecutar y depurar).
Las partidas se reparten entre varios procesos, así que el ordenador irá a tope un rato.
"""
import os
import statistics
import time
from concurrent.futures import ProcessPoolExecutor

from codigo_secreto import CASTIGO, RUIDO, Vectores, jugar_equipo
from grupoYY.adivino import Adivino
from grupoYY.jefe import Jefe

# Cada versión, con un nombre corto: una función que recibe los vectores y devuelve
# (jefe, adivino). Para probar un parámetro, la misma clase con otro valor; para probar una
# idea, otra clase (copiad jefe.py a jefe_margen.py, por ejemplo, y cambiad lo que queráis):
#     "tau-040": lambda v: (Jefe(v, tau=0.40), Adivino(v)),
#     "margen":  lambda v: (JefeMargen(v), Adivino(v)),
VERSIONES = {
    "base": lambda v: (Jefe(v), Adivino(v)),
    "tau-040": lambda v: (Jefe(v, tau=0.40), Adivino(v)),
}

PARTIDAS = 200        # semillas 1, 2, ..., PARTIDAS (en el concurso se juegan otras)
RUIDO_ADIVINO = RUIDO # el del concurso; con 0 el adivino ve los mismos cosenos que el jefe
PROCESOS = max(1, (os.cpu_count() or 2) // 2)

_v = None


def _una(args):
    nombre, semilla = args
    global _v
    if _v is None:
        _v = Vectores()
    r = jugar_equipo(semilla, VERSIONES[nombre], _v, ruido=RUIDO_ADIVINO)
    return nombre, r.puntos, r.asesino, r.acabada, r.pistas_invalidas, r.tiempo_pista


def main():
    trabajos = [(n, s) for n in VERSIONES for s in range(1, PARTIDAS + 1)]
    print(f"{len(VERSIONES)} versiones x {PARTIDAS} partidas, ruido del adivino {RUIDO_ADIVINO}, en {PROCESOS} procesos...")
    t0 = time.time()
    res = {n: [] for n in VERSIONES}
    with ProcessPoolExecutor(PROCESOS) as ex:
        for nombre, *datos in ex.map(_una, trabajos, chunksize=8):
            res[nombre].append(datos)
    print(f"({time.time() - t0:.0f} s)\n")

    print(f"{'versión':<14} {'turnos':>7} {'± ET':>6} {'acabadas':>9} {'asesino':>8} {'otras 25':>9} "
          f"{'no válidas':>11} {'pista más lenta':>16}")
    for nombre, filas in sorted(res.items(), key=lambda x: statistics.mean(f[0] for f in x[1])):
        puntos = [f[0] for f in filas]
        et = statistics.stdev(puntos) / len(puntos) ** 0.5 if len(puntos) > 1 else 0
        asesinos = sum(f[1] for f in filas)
        acabadas = sum(f[2] for f in filas)
        otras = sum(1 for f in filas if f[0] == CASTIGO and not f[1] and not f[2])
        print(f"{nombre:<14} {statistics.mean(puntos):>7.2f} {et:>6.2f} {acabadas:>9} {asesinos:>8} {otras:>9} "
              f"{sum(f[3] for f in filas):>11} {max(f[4] for f in filas):>14.2f} s")
    print("\nturnos: la media de puntos (25 si toca el asesino, descubre las 8 del rival o no acaba).")
    print("± ET: el error típico de esa media. Si dos versiones se diferencian menos que eso, puede ser suerte.")


if __name__ == "__main__":
    main()

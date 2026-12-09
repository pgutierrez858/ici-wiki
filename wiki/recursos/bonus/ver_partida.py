"""Una partida contada turno a turno: el tablero, cada pista y cada carta que se toca.

    python ver_partida.py          la partida 1
    python ver_partida.py 25       la partida 25 (la misma que simulador.html#semilla=25 en la wiki)

En VS Code, "Ver partida" en Ejecutar y depurar (pregunta la semilla). Si ponéis un punto de
ruptura en jefe.py o adivino.py, se para ahí en cada pista o en cada carta.
"""
import sys

import grupoYY
from codigo_secreto import RUIDO, Vectores, dibujar, jugar_equipo

semilla = int(sys.argv[1]) if len(sys.argv) > 1 else 1
v = Vectores()

print(f"Partida {semilla} (el adivino ve los cosenos con ruido {RUIDO}, como en el concurso)\n")
print(dibujar(semilla, v), "\n")
r = jugar_equipo(semilla, grupoYY.agentes, v, narrar=print)
print(f"\nPuntos: {r.puntos}" + (f" ({r.pistas_invalidas} pistas no válidas)" if r.pistas_invalidas else ""))
print(f"La pista más lenta ha tardado {r.tiempo_pista:.2f} s y el toque más lento {r.tiempo_toque:.3f} s.")

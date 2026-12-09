"""Comprueba que vuestro equipo se puede entregar: que grupoYY.agentes() funciona, que no salta
ninguna excepción, que las pistas valen y que nada se pasa de tiempo, con las mismas reglas que
el concurso (el adivino con los cosenos con ruido).

    python comprobar.py              50 partidas
    python comprobar.py 200          200 partidas

En VS Code, "Comprobar la entrega" en Ejecutar y depurar.
"""
import sys
import traceback

from codigo_secreto import LIMITE_PISTA, LIMITE_TOQUE, Vectores, jugar_equipo

PARTIDAS = int(sys.argv[1]) if len(sys.argv) > 1 else 50
# Unas semillas lejos de las de comparar.py, para no comprobar sólo lo que ya habéis visto.
SEMILLAS = range(90001, 90001 + PARTIDAS)


def main():
    v = Vectores()
    try:
        import grupoYY
        grupoYY.agentes(v)
        grupoYY.agentes(v.con_ruido(0.1, 1))
    except Exception:
        traceback.print_exc()
        print("\nMAL: no se puede crear el equipo con grupoYY.agentes(vectores).")
        return 1

    problemas, total, lentas = [], 0, 0
    max_pista = max_toque = 0.0
    for s in SEMILLAS:
        try:
            r = jugar_equipo(s, grupoYY.agentes, v)
        except Exception:
            traceback.print_exc()
            print(f"\nMAL: ha saltado una excepción en la partida {s} (python ver_partida.py {s} para verla). "
                  "En el concurso, eso deja al equipo fuera.")
            return 1
        total += r.puntos
        lentas += r.fuera_de_tiempo
        max_pista, max_toque = max(max_pista, r.tiempo_pista), max(max_toque, r.tiempo_toque)
        if r.pistas_invalidas:
            problemas.append(f"partida {s}: {r.pistas_invalidas} pistas no válidas (cada una pierde el turno)")

    print(f"{PARTIDAS} partidas, {total / PARTIDAS:.2f} turnos de media.")
    print(f"La pista más lenta: {max_pista:.2f} s (límite {LIMITE_PISTA:.0f} s). "
          f"El toque más lento: {max_toque:.3f} s (límite {LIMITE_TOQUE:.0f} s).")
    if lentas:
        problemas.append(f"{lentas} partidas con algo fuera de tiempo: en el concurso cuentan 25. "
                         "Ojo, que el ordenador del concurso no tiene por qué ser más rápido que el vuestro")
    elif max_pista > LIMITE_PISTA / 2 or max_toque > LIMITE_TOQUE / 2:
        problemas.append("vais justos de tiempo: dejad margen, que el ordenador del concurso puede ser más lento")
    for p in problemas:
        print("OJO:", p)
    print("Todo bien: se puede entregar." if not problemas else "Se puede entregar, pero mirad los OJO de arriba.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

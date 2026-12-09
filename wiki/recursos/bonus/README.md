# Práctica bonus · Código Secreto

El enunciado y la guía completa están en la wiki de la asignatura: **Prácticas > Bonus** y
**Guías > Código Secreto paso a paso**.

## Arrancar (una vez)

1. Abrid esta carpeta en VS Code: `File > Open Folder…`.
2. Instalad la extensión **Python** de Microsoft si VS Code os la propone.
3. `Ctrl+Shift+P` (`Cmd+Shift+P` en Mac) > **Python: Create Environment** > **Venv**,
   elegid un Python 3.10 o más nuevo y marcad `requirements.txt`. Se crea `.venv/`
   con `numpy` dentro.
4. En **Ejecutar y depurar** (`Ctrl+Shift+D`), elegid **Ver partida** y pulsad F5.

Sin VS Code, desde una terminal en esta carpeta:

    python -m venv .venv
    .venv\Scripts\activate          (Windows)
    source .venv/bin/activate       (Mac y Linux)
    pip install -r requirements.txt
    python ver_partida.py 25

## Qué hay

| | |
|---|---|
| `grupoYY/jefe.py` | vuestro jefe de espías; de base, la estrategia de clase (simular al compañero, τ = 0.30) |
| `grupoYY/adivino.py` | vuestro adivino; de base, ordena por coseno y toca las n primeras |
| `grupoYY/__init__.py` | `agentes()`: el jefe y el adivino que entregáis como los vuestros |
| `ver_partida.py` | una partida contada turno a turno: `python ver_partida.py 25` |
| `comparar.py` | varias versiones en las mismas partidas, con una tabla de turnos de media |
| `comprobar.py` | comprueba que se puede entregar, con las reglas del concurso |
| `codigo_secreto/` | el motor y los vectores. No se modifica |

La partida 25 es el mismo tablero que `simulador.html#semilla=25` en la wiki, y los cosenos son
los mismos que enseñan los apuntes.

## Las reglas, en corto

- Juega sólo vuestro equipo: 9 cartas vuestras, 8 del rival, 7 neutrales y el asesino.
- Cada turno, una pista (palabra y número `n`) y hasta `n + 1` cartas tocadas; el turno se
  acaba en la primera que no es vuestra, o cuando el adivino se planta (`None`).
- Puntos: los turnos que tardáis en descubrir vuestras 9 cartas. Si tocáis el asesino, si
  descubrís las 8 del rival o si a los 25 turnos no habéis acabado, 25. Menos es mejor.
- El adivino ve los cosenos con un poco de ruido (`RUIDO = 0.10`), como un compañero que no
  piensa exactamente igual que vosotros. El jefe los ve limpios.
- Como mucho 5 s por pista y 1 s por carta tocada.
- Sólo con los vectores que recibe cada agente: nada de descargar otros, ni modelos de lenguaje,
  ni internet, ni pasar información del jefe al adivino por fuera de la pista.

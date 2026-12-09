"""Vuestro adivino. De base hace lo que supone el jefe de espías de clase: ordena las cartas que
quedan por coseno con la pista y toca las n primeras, en orden. El motor deja tocar hasta n + 1
y plantarse cuando queráis (devolviendo None).
"""


class Adivino:
    def __init__(self, vectores):
        self.v = vectores

    def toca(self, tablero, pista, n, tocadas):
        """Devuelve la posición (0 a 24) de la carta que se toca, o None para plantarse.

        tablero.cartas trae las 25 cartas; de las que no están descubiertas no sabéis el color.
        tocadas son las posiciones que ya habéis tocado en este turno (todas vuestras, porque si
        no el turno se habría acabado).
        """
        if len(tocadas) >= n:
            return None
        quedan = tablero.sin_descubrir()
        s = self.v.cosenos(pista, [tablero.cartas[k].palabra for k in quedan])
        orden = sorted(range(len(quedan)), key=lambda x: -s[x])
        return quedan[orden[0]]

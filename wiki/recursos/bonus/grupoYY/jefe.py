"""Vuestro jefe de espías. De base trae la estrategia de clase, simular al compañero:

    para cada pista c:
        ordenar las cartas que quedan por coseno con c
        n(c) = cuántas vuestras salen seguidas al principio, con coseno >= TAU (τ)
    decir la c de más n(c); si empatan, la de más margen sobre la primera mala

Es la del bot base de la competición, y la que la wiki llama "la de la competición (τ = 0.30)".
La guía "Código Secreto paso a paso" la explica línea a línea.
"""
from codigo_secreto import VUESTRA

TAU = 0.30          # parecido mínimo para contar una carta (el umbral τ de los apuntes)


class Jefe:
    def __init__(self, vectores, tau=TAU):
        self.v = vectores
        self.tau = tau

    def pista(self, tablero):
        """Devuelve (palabra, n). tablero.cartas trae las 25 cartas con su color."""
        v = self.v

        # 1. Qué hay en la mesa: las vuestras y las malas (rival, neutrales y asesino) sin descubrir.
        quedan = [c for c in tablero.cartas if not c.descubierta]
        vuestras = [k for k, c in enumerate(quedan) if c.color == VUESTRA]
        malas = [k for k, c in enumerate(quedan) if c.color != VUESTRA]

        # 2. Todas las pistas posibles y su coseno con cada carta: una fila por pista.
        pistas = v.pistas_validas(tablero)
        S = v.matriz(pistas, [c.palabra for c in quedan])

        # 3. Para cada pista, simular al compañero: ordena por coseno y toca mientras salgan vuestras.
        mejor, mejor_n, mejor_punt = None, 0, float("-inf")
        for p, fila in enumerate(S):
            mala_max = max(fila[k] for k in malas)                  # la mala que más se parece
            orden = sorted(vuestras, key=lambda k: -fila[k])        # vuestras, de más a menos
            n = 0
            while n < len(orden) and fila[orden[n]] >= self.tau and fila[orden[n]] > mala_max:
                n += 1
            if n == 0:
                continue
            # 4. Gana la de más n, y entre las de igual n la de más margen sobre la mala.
            punt = n + (fila[orden[n - 1]] - mala_max)
            if punt > mejor_punt:
                mejor, mejor_n, mejor_punt = pistas[p], n, punt

        # 5. Si ninguna cumple las condiciones, la más segura para una sola carta.
        if mejor is None:
            mejor_punt = float("-inf")
            for p, fila in enumerate(S):
                mala_max = max(fila[k] for k in malas)
                punt = max(fila[k] for k in vuestras) - mala_max
                if punt > mejor_punt:
                    mejor, mejor_n, mejor_punt = pistas[p], 1, punt

        return mejor, mejor_n

"""El motor de Código Secreto en solitario, con las condiciones de la competición de bots.

Juega un solo equipo, el vuestro: 25 cartas, 9 vuestras, 8 del rival, 7 neutrales y el
asesino. Cada turno vuestro jefe de espías da una pista (una palabra y un número n) y vuestro
adivino toca cartas, hasta n + 1, y puede plantarse cuando quiera. El turno se acaba al tocar
una carta que no es vuestra. La puntuación es el número de turnos que tardáis en descubrir
vuestras 9 cartas, y si tocáis el asesino o descubrís las 8 del rival, 25 (menos es mejor).

Es el mismo motor que el simulador de la wiki: con la misma semilla sale la misma partida.
No se modifica.
"""
import copy
import time
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

VUESTRA, RIVAL, NEUTRAL, ASESINO = "vuestra", "rival", "neutral", "asesino"
CASTIGO = 25                  # turnos que se apuntan si tocáis el asesino o las 8 del rival
MAX_TURNOS = 25               # si a los 25 turnos no habéis acabado, también 25
LIMITE_PISTA = 5.0            # segundos que puede tardar el jefe de espías en dar una pista
LIMITE_TOQUE = 1.0            # segundos que puede tardar el adivino en tocar una carta
RUIDO = 0.10                  # en el concurso, el adivino ve cada coseno con un error de este tamaño típico


# ------------------------------------------------------------------ vectores

def sin_tilde(w):
    """'Camión' → 'camion' (y, como en el simulador, 'niño' → 'nino')."""
    return "".join(ch for ch in unicodedata.normalize("NFD", w) if not unicodedata.combining(ch))


def misma_raiz(a, b):
    """La regla del juego, aproximada: la pista no puede empezar igual que una carta del
    tablero (GATO no deja decir gatito, ni MAR marino)."""
    a, b = sin_tilde(a), sin_tilde(b)
    m = min(len(a), len(b))
    n = 0
    while n < m and a[n] == b[n]:
        n += 1
    return n >= max(3, m - 1)


class Vectores:
    """Los vectores de palabras del simulador: 8 773 palabras con 64 números cada una.

    v.palabras            todas las palabras que conoce, en minúscula
    v.indice(w)           posición de w en v.palabras (-1 si no la conoce)
    v.vector(w)           su vector (un array de numpy de 64 números)
    v.coseno(a, b)        el parecido entre dos palabras, de -1 a 1
    v.cosenos(w, lista)   el coseno de w con cada palabra de la lista, de una vez
    v.matriz(filas, columnas)   todos los cosenos entre dos listas de palabras
    v.vale_como_pista(w, tablero)   si w se puede decir como pista en ese tablero
    v.pistas_validas(tablero)       todas las palabras que se pueden decir como pista

    Los cosenos son los mismos que enseña la wiki. Los vectores con ruido (los que recibe el
    adivino en el concurso, ver con_ruido) suman a cada coseno un error fijo para cada pareja de
    palabras durante toda la partida, y no dejan ver los vectores: sólo los cosenos.
    """

    def __init__(self, fichero=None):
        d = np.load(fichero or Path(__file__).with_name("vectores.npz"))
        self.palabras = [str(w) for w in d["palabras"]]
        self.n_tablero = int(d["n_tablero"])        # las primeras n_tablero pueden salir en el tablero
        self._i8 = d["vec"].astype(np.int32)
        self.V = d["vec"].astype(np.float64) / 127   # una fila por palabra; casi de longitud 1
        self._idx = {w: i for i, w in enumerate(self.palabras)}
        self._sin = {}
        for i, w in enumerate(self.palabras):
            self._sin.setdefault(sin_tilde(w), i)
        self._cache_pistas = {}
        self.ruido = 0.0
        self._semilla_ruido = 0

    def con_ruido(self, sigma, semilla):
        """Una copia que ve cada coseno con un error normal de tamaño típico sigma, como un
        compañero cuyos vectores no son exactamente los vuestros. El error de cada pareja de
        palabras es siempre el mismo con la misma semilla (preguntar dos veces no lo arregla)."""
        otro = copy.copy(self)
        otro.ruido, otro._semilla_ruido = float(sigma), int(semilla)
        otro._cache_pistas = {}
        if sigma:
            otro.V = None
        return otro

    def indice(self, w):
        w = str(w).strip().lower()
        if w in self._idx:
            return self._idx[w]
        return self._sin.get(sin_tilde(w), -1)

    def conoce(self, w):
        return self.indice(w) >= 0

    def vector(self, w):
        if self.V is None:
            raise RuntimeError("con ruido sólo se pueden comparar palabras (coseno, cosenos, matriz), no ver sus vectores")
        return self.V[self._i(w)]

    def coseno(self, a, b):
        return float(self.matriz([a], [b])[0, 0])

    def cosenos(self, w, lista):
        return self.matriz([w], lista)[0]

    def matriz(self, filas, columnas):
        """Cosenos entre cada palabra de filas y cada una de columnas (como en la wiki: con
        los vectores guardados en enteros, por eso no se usa self.V)."""
        fi = np.array([self._i(w) for w in filas], dtype=np.int64)
        co = np.array([self._i(w) for w in columnas], dtype=np.int64)
        S = ((self._i8[fi] @ self._i8[co].T) / 16129).astype(np.float32).astype(np.float64)
        if self.ruido:
            S += self.ruido * _normal_fija(fi[:, None], co[None, :], self._semilla_ruido)
            S[fi[:, None] == co[None, :]] = 1.0
        return S

    def vale_como_pista(self, w, tablero):
        i = self.indice(w)
        if i < 0:
            return False
        w = self.palabras[i]
        return all(w != c.palabra and not misma_raiz(w, c.palabra) for c in tablero.cartas)

    def pistas_validas(self, tablero):
        """Las palabras que se pueden decir como pista: todas las que conoce menos las del
        tablero y las que empiezan igual que alguna. Se calcula una vez por partida."""
        clave = tuple(c.palabra for c in tablero.cartas)
        if clave not in self._cache_pistas:
            self._cache_pistas = {clave: [w for w in self.palabras
                                          if all(w != c and not misma_raiz(w, c) for c in clave)]}
        return self._cache_pistas[clave]

    def _i(self, w):
        i = self.indice(w)
        if i < 0:
            raise KeyError(f"la palabra {w!r} no está en los vectores")
        return i


def _mezcla(x):
    """splitmix64: convierte enteros en enteros que parecen al azar (en arrays de numpy)."""
    with np.errstate(over="ignore"):
        x = x + np.uint64(0x9E3779B97F4A7C15)
        x = (x ^ (x >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        x = (x ^ (x >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        return x ^ (x >> np.uint64(31))


def _normal_fija(i, j, semilla):
    """Un número normal (media 0, desviación 1) para cada pareja de palabras (i, j), el mismo
    para (j, i) y siempre el mismo con la misma semilla."""
    a, b = np.minimum(i, j).astype(np.uint64), np.maximum(i, j).astype(np.uint64)
    with np.errstate(over="ignore"):
        x = _mezcla(a * np.uint64(1_000_003) + b + np.uint64(semilla) * np.uint64(0x632BE59BD9B4E019))
    y = _mezcla(x)
    u1 = ((x >> np.uint64(11)).astype(np.float64) + 1) / 2.0 ** 53
    u2 = (y >> np.uint64(11)).astype(np.float64) / 2.0 ** 53
    return np.sqrt(-2 * np.log(u1)) * np.cos(2 * np.pi * u2)


# ------------------------------------------------------------------ el tablero

@dataclass
class Carta:
    palabra: str
    color: str | None        # VUESTRA, RIVAL, NEUTRAL o ASESINO; None si no lo podéis ver
    descubierta: bool


@dataclass
class Turno:
    palabra: str             # la pista
    n: int                   # su número
    tocadas: list            # posiciones de las cartas que se tocaron, en orden


@dataclass
class Tablero:
    """Lo que ve cada agente. Al jefe de espías le llegan todos los colores; al adivino sólo
    los de las cartas ya descubiertas.

    t.cartas      las 25 cartas, siempre en el mismo orden (la posición es su número)
    t.historial   los turnos anteriores, con su pista y las cartas que se tocaron
    t.turno       el turno que se está jugando, empezando en 1
    """
    cartas: list
    historial: list = field(default_factory=list)
    turno: int = 1

    def quedan(self, color=VUESTRA):
        """Cuántas cartas de ese color quedan sin descubrir (para el adivino sólo sabe contar
        las vuestras: siempre son 9 menos las descubiertas)."""
        if color == VUESTRA:
            return 9 - sum(1 for c in self.cartas if c.descubierta and c.color == VUESTRA)
        return sum(1 for c in self.cartas if not c.descubierta and c.color == color)

    def sin_descubrir(self):
        """Las posiciones de las cartas que quedan sin descubrir."""
        return [k for k, c in enumerate(self.cartas) if not c.descubierta]


def _rng(s):
    """El mismo generador de números al azar que el simulador de la wiki (en 32 bits)."""
    M = 0xFFFFFFFF
    s &= M

    def r():
        nonlocal s
        s = (s + 0x6D2B79F5) & M
        t = ((s ^ (s >> 15)) * (1 | s)) & M
        t = ((t + (((t ^ (t >> 7)) * (61 | t)) & M)) & M) ^ t
        return ((t ^ (t >> 14)) & M) / 4294967296
    return r


def reparto(semilla, vectores):
    """Las 25 palabras de la partida y de qué color es cada una. Juega el equipo que empieza,
    el que tiene 9 cartas: esas son las vuestras."""
    r = _rng(semilla)
    orden = list(range(vectores.n_tablero))
    for i in range(len(orden) - 1, 0, -1):
        j = int(r() * (i + 1))
        orden[i], orden[j] = orden[j], orden[i]
    r()                                       # en la wiki aquí se sortea quién empieza
    colores = [VUESTRA] * 9 + [RIVAL] * 8 + [NEUTRAL] * 7 + [ASESINO]
    for i in range(24, 0, -1):
        j = int(r() * (i + 1))
        colores[i], colores[j] = colores[j], colores[i]
    return [(vectores.palabras[orden[x]], colores[x]) for x in range(25)]


# ------------------------------------------------------------------ una partida

class AgenteFallido(Exception):
    """El jefe de espías o el adivino ha hecho algo que no se puede hacer."""


@dataclass
class Resultado:
    semilla: int
    puntos: int              # turnos si habéis acabado; 25 si no
    acabada: bool            # habéis descubierto vuestras 9 cartas
    asesino: bool            # habéis tocado el asesino
    turnos: list             # el historial completo
    pistas_invalidas: int
    tiempo_pista: float      # lo máximo que ha tardado el jefe de espías en una pista (s)
    tiempo_toque: float      # y el adivino en tocar una carta (s)
    fuera_de_tiempo: bool    # alguna se ha pasado de LIMITE_PISTA o LIMITE_TOQUE


def jugar(semilla, jefe, adivino, vectores, narrar=None, limites=False):
    """Juega una partida entera y devuelve un Resultado.

    narrar: una función a la que se le pasa cada línea de lo que pasa (por ejemplo print).
    limites: si es True, una pista o un toque fuera de tiempo hace que la partida cuente 25,
    como en el concurso.
    """
    cartas = [Carta(w, col, False) for w, col in reparto(semilla, vectores)]
    decir = narrar or (lambda _linea: None)
    historial, invalidas = [], 0
    max_pista = max_toque = 0.0
    fuera = False

    def vista_jefe(turno):
        return Tablero([Carta(c.palabra, c.color, c.descubierta) for c in cartas], list(historial), turno)

    def vista_adivino(turno):
        return Tablero([Carta(c.palabra, c.color if c.descubierta else None, c.descubierta) for c in cartas],
                       list(historial), turno)

    def final(puntos, acabada, asesino):
        return Resultado(semilla, puntos, acabada, asesino, historial, invalidas, max_pista, max_toque, fuera)

    for turno in range(1, MAX_TURNOS + 1):
        t0 = time.perf_counter()
        dicho = jefe.pista(vista_jefe(turno))
        dt = time.perf_counter() - t0
        max_pista = max(max_pista, dt)
        if dt > LIMITE_PISTA:
            fuera = True
            decir(f"  ¡la pista ha tardado {dt:.1f} s (el límite es {LIMITE_PISTA:.0f} s)!")
            if limites:
                return final(CASTIGO, False, False)
        try:
            palabra, n = dicho
            n = int(n)
        except (TypeError, ValueError):
            raise AgenteFallido(f"pista() tiene que devolver (palabra, número), y ha devuelto {dicho!r}")
        tablero = vista_jefe(turno)
        if n < 1 or not vectores.vale_como_pista(palabra, tablero):
            invalidas += 1
            historial.append(Turno(str(palabra), n, []))
            decir(f"Turno {turno}: {str(palabra).upper()} {n}, que no vale como pista: se pierde el turno")
            continue
        palabra = vectores.palabras[vectores.indice(palabra)]
        tocadas = []
        decir(f"Turno {turno}: {palabra.upper()} {n}")
        while len(tocadas) < n + 1:
            t0 = time.perf_counter()
            k = adivino.toca(vista_adivino(turno), palabra, n, list(tocadas))
            dt = time.perf_counter() - t0
            max_toque = max(max_toque, dt)
            if dt > LIMITE_TOQUE:
                fuera = True
                decir(f"  ¡el adivino ha tardado {dt:.1f} s (el límite es {LIMITE_TOQUE:.0f} s)!")
                if limites:
                    historial.append(Turno(palabra, n, tocadas))
                    return final(CASTIGO, False, False)
            if k is None:
                decir("  se planta")
                break
            if not isinstance(k, (int, np.integer)) or not 0 <= k < 25 or cartas[k].descubierta:
                raise AgenteFallido(f"toca() tiene que devolver la posición de una carta sin descubrir "
                                    f"(o None para plantarse), y ha devuelto {k!r}")
            k = int(k)
            c = cartas[k]
            c.descubierta = True
            tocadas.append(k)
            decir(f"  toca {c.palabra.upper()}: {c.color}")
            if c.color == ASESINO:
                historial.append(Turno(palabra, n, tocadas))
                decir("  ¡el asesino! La partida cuenta 25")
                return final(CASTIGO, False, True)
            if c.color == RIVAL and all(x.descubierta for x in cartas if x.color == RIVAL):
                historial.append(Turno(palabra, n, tocadas))
                decir("  ¡ya están todas las del rival! La partida cuenta 25")
                return final(CASTIGO, False, False)
            if all(x.descubierta for x in cartas if x.color == VUESTRA):
                historial.append(Turno(palabra, n, tocadas))
                decir(f"  ¡las 9! Partida acabada en {turno} turnos")
                return final(turno, True, False)
            if c.color != VUESTRA:
                break
        historial.append(Turno(palabra, n, tocadas))
    decir(f"A los {MAX_TURNOS} turnos sin acabar: la partida cuenta 25")
    return final(CASTIGO, False, False)


def jugar_equipo(semilla, agentes, vectores, ruido=RUIDO, narrar=None, limites=False):
    """Una partida como en el concurso: el jefe de espías con los vectores limpios y el adivino
    con los vectores con ruido. agentes es la función agentes() de vuestro grupo."""
    jefe, _ = agentes(vectores)
    _, adivino = agentes(vectores.con_ruido(ruido, semilla) if ruido else vectores)
    return jugar(semilla, jefe, adivino, vectores, narrar=narrar, limites=limites)


def dibujar(semilla, vectores):
    """El tablero de la partida como texto, con la tarjeta de colores a la vista."""
    marca = {VUESTRA: "+", RIVAL: "-", NEUTRAL: " ", ASESINO: "X"}
    filas = []
    rep = reparto(semilla, vectores)
    for f in range(5):
        filas.append("  ".join(f"{marca[col]}{w.upper():<11}" for w, col in rep[f * 5:f * 5 + 5]))
    return "\n".join(filas) + "\n(+ vuestra, - del rival, X el asesino, sin marca neutral)"

"""Vuestro equipo. Poned vuestra letra en lugar de YY en el nombre de la carpeta (y en los import de los programas)."""
from .adivino import Adivino
from .jefe import Jefe


def agentes(vectores):
    """El jefe de espías y el adivino que entregáis como los vuestros (los del concurso)."""
    return Jefe(vectores), Adivino(vectores)

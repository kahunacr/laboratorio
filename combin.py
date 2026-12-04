"""COMBIN: potencia ponderada de estudios colaborativos (port de COMBIN.BAS)."""
import math
from dataclasses import dataclass

from estadistica import chi2_95


@dataclass
class Prueba:
    potencia: float
    desvio: float | None = None          # desvio estandar del log10 de la potencia
    lim_sup: float | None = None
    lim_inf: float | None = None


@dataclass
class ResultadoCombin:
    potencia: float
    desvio: float
    chi2: float
    gl: int
    chi2_tabla: float
    homogeneo: bool


def calcular(pruebas: list[Prueba]) -> ResultadoCombin:
    n = len(pruebas)
    if n < 2:
        raise ValueError("Se necesitan al menos 2 pruebas de potencia.")
    w1 = y = z = 0.0
    for pr in pruebas:
        if pr.potencia <= 0:
            raise ValueError("La potencia debe ser mayor que 0.")
        a = math.log10(pr.potencia)
        if pr.desvio is not None:
            l1, l2 = 10 ** (a + 1.96 * pr.desvio), 10 ** (a - 1.96 * pr.desvio)
        else:
            l1, l2 = pr.lim_sup, pr.lim_inf
        if not l1 or not l2 or l1 <= l2 or l2 <= 0:
            raise ValueError("Cada prueba necesita desvio > 0, o limite superior > limite inferior > 0.")
        w = 15.3663998 / (math.log10(l1) - math.log10(l2)) ** 2
        w1 += a * w
        y += a * a * w
        z += w
    m = w1 / z
    q = y - w1**2 / z
    gl = n - 1
    tabla = chi2_95(gl)
    return ResultadoCombin(potencia=10**m, desvio=math.sqrt(1 / z), chi2=q, gl=gl,
                           chi2_tabla=tabla, homogeneo=q <= tabla)

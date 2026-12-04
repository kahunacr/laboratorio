"""Potencia de la vacuna BCG, WHO/TB/Technical Guide/77.9 (port de BCG.BAS)."""
import math
from dataclasses import dataclass


@dataclass
class ResultadoBCG:
    chi2: list[float]            # dispersion por dosis (3)
    gl: list[int]
    t1: float
    t2: float
    potencia: float              # colonias viables / ml
    rama: int                    # 0..3, rama de calculo usada por el original


def calcular(omega: float, volumen: float, dosis: list[float], conteos: list[list[float]]) -> ResultadoBCG:
    if len(dosis) != 3 or len(conteos) != 3:
        raise ValueError("Se requieren exactamente 3 dosis.")
    if omega <= 0 or volumen <= 0 or any(d <= 0 for d in dosis):
        raise ValueError("Omega, volumen y dosis deben ser mayores que 0.")
    if any(len(c) == 0 for c in conteos) or any(v < 0 for c in conteos for v in c):
        raise ValueError("Cada dosis necesita al menos un conteo (no negativo).")
    sumas = [sum(c) for c in conteos]
    if any(s == 0 for s in sumas):
        raise ValueError("Una dosis tiene todos los conteos en 0: no se puede calcular la dispersion.")
    a = [len(c) for c in conteos]
    cuad = [sum(v * v for v in c) for c in conteos]
    medias = [s / k for s, k in zip(sumas, a)]
    e, l, x = medias
    chi2 = [a[i] * cuad[i] / sumas[i] - sumas[i] for i in range(3)]
    t1 = (l - 2 * x) / math.sqrt(l / a[1] + 4 * x / a[2])
    t2 = (e - (l + 2 * x)) / math.sqrt(e / a[0] + l / a[1] + 4 * x / a[2])
    o = 2 * omega
    h = [o + 1, e + l + 2 * x, l + 2 * x, 2 * x]       # H(0..3)
    k = next(i for i in (3, 2, 1, 0) if h[i] >= o)
    v = volumen
    if k == 0:
        n1 = dosis[0] / v * 0.5 * h[1]
    elif k == 1:
        n1 = dosis[1] / v * (omega * e / (o + e - h[2]))
    elif k == 2:
        n1 = dosis[2] / v * (omega * l / (o + l - 2 * x))
    else:
        n1 = dosis[2] / v * x
    return ResultadoBCG(chi2=chi2, gl=[k_ - 1 for k_ in a], t1=t1, t2=t2, potencia=n1, rama=k)

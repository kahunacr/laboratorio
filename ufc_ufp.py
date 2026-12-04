"""UFC-UFP: titulo medio y desvio de conteos de colonias o placas (port de UFC-UFP.BAS)."""
import math
from dataclasses import dataclass


@dataclass
class ResultadoUFC:
    titulo: float
    desvio: float            # desvio estandar del conteo medio (como el original, sin multiplicar por la dosis)
    lim_sup: float
    lim_inf: float
    cv: float                # coeficiente de variacion, %


def calcular(conteos_por_dilucion: list[list[float]], factor: float, dosis_inicial: float) -> ResultadoUFC:
    """conteos_por_dilucion[t] = conteos de cada placa/tubo de la dilucion t+1 (de la mas concentrada)."""
    if factor <= 0 or factor == 1:
        raise ValueError("El factor de dilucion debe ser mayor que 0 y distinto de 1.")
    if dosis_inicial <= 0:
        raise ValueError("La dosis inicial debe ser mayor que 0.")
    h = 1 / dosis_inicial if int(dosis_inicial) == 0 else dosis_inicial
    total = sum(sum(c) for c in conteos_por_dilucion)
    a = sum(len(c) / factor**t for t, c in enumerate(conteos_por_dilucion))
    if a == 0 or total <= 0:
        raise ValueError("Se necesita al menos una placa con conteo mayor que 0.")
    m = total / a
    sm = math.sqrt(m / a)
    ms = sm * 1.96
    return ResultadoUFC(titulo=m * h, desvio=sm, lim_sup=(m + ms) * h, lim_inf=(m - ms) * h,
                        cv=sm / m * 100)

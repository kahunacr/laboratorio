"""Utilidades estadisticas compartidas."""
import math

# Valores criticos de chi-cuadrado al 95 % para 1..30 grados de libertad.
_CHI2_95 = [
    3.841, 5.991, 7.815, 9.488, 11.07, 12.592, 14.067, 15.507, 16.919, 18.307,
    19.675, 21.026, 22.362, 23.685, 24.996, 26.296, 27.587, 28.869, 30.144, 31.41,
    32.671, 33.924, 35.172, 36.415, 37.652, 38.885, 40.113, 41.337, 42.557, 43.773,
]


def chi2_95(gl: int) -> float | None:
    """Valor critico de chi-cuadrado (95 %). None si gl < 1."""
    if gl < 1:
        return None
    if gl <= len(_CHI2_95):
        return _CHI2_95[gl - 1]
    # Aproximacion de Wilson-Hilferty para gl > 30
    z = 1.6448536
    return gl * (1 - 2 / (9 * gl) + z * math.sqrt(2 / (9 * gl))) ** 3

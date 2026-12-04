"""Analisis Probit (Bliss, 1934) para neutralizacion de antiveneno en raton.

Port a Python de PROBIT1.BAS (L. Rodriguez Aguayo, OPS/OMS, 1987), conservando el
mismo algoritmo numerico para que los resultados coincidan con el programa
original: probit por aproximacion racional, integral de la normal por Simpson,
3 iteraciones maximo, regresion ponderada.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from estadistica import chi2_95

# Valores criticos de chi-cuadrado (95 %) para 1..8 grados de libertad (tabla del original).
CHI2_95 = [3.84, 5.99, 7.81, 9.49, 11.1, 12.6, 14.1, 15.5]


@dataclass
class Nivel:
    dosis: float       # nivel (mg de veneno neutralizado por ml de antiveneno)
    positivos: int     # animales muertos en ese nivel
    inoculados: int    # animales inoculados en ese nivel


@dataclass
class Resultado:
    de50: float
    log_de50: float
    factor_precision: float
    desv_x196: float
    limite_superior: float
    limite_inferior: float
    pendiente: float
    intercepto: float
    desv_pendiente: float
    chi2_linealidad: float
    grados_libertad: int
    chi2_tabla: float | None
    potencia: float | None = None
    potencia_lim_sup: float | None = None
    potencia_lim_inf: float | None = None
    iteraciones: int = 0
    avisos: list[str] = field(default_factory=list)


def _probit(q: float) -> float:
    """Probit (z + 5) por aproximacion racional (Abramowitz-Stegun 26.2.23), como el original."""
    if q == 0.5:
        return 5.0
    z = q if q < 0.5 else 1 - q
    t = math.sqrt(math.log(1 / (z * z)))
    x = t - (2.515517 + 0.802853 * t + 0.010328 * t**2) / (
        1 + 1.432788 * t + 0.189269 * t**2 + 0.001308 * t**3
    )
    return (x if z < q else -x) + 5.0


def _normal_pdf(g: float, exacta: bool = False) -> float:
    # PROBIT1 usa la constante 0.39894; PROBIT-2 usa la expresion exacta.
    if exacta:
        return math.exp(-0.5 * g * g) / math.sqrt(2 * math.pi)
    return 0.39894 * math.exp(-0.5 * g * g)


def _cdf_simpson(b: float, c: int, exacta: bool = False) -> tuple[float, float]:
    """Area normal desde -5.5 hasta b-5 por Simpson con c intervalos.

    Devuelve (area, ordenada en el extremo). El original usa c=22 en la primera
    pasada y c=24 en la segunda; se conserva para reproducir sus resultados.
    """
    b -= 5
    a = -5.5
    d = (b - a) / c
    g = a
    i = _normal_pdf(g, exacta)
    for _ in range(c // 2):
        g += d
        i += _normal_pdf(g, exacta) * 4
        g += d
        i += _normal_pdf(g, exacta) * 2
    w = _normal_pdf(b, exacta)
    i -= w
    return d * i / 3, w


def calcular(
    niveles: list[Nivel],
    dosis_letal_50: float = 0.0,
) -> Resultado:
    n = len(niveles)
    if n < 3:
        raise ValueError("Se necesitan al menos 3 niveles.")
    for nv in niveles:
        if nv.dosis <= 0:
            raise ValueError("Cada nivel debe ser mayor que 0.")
        if nv.inoculados <= 0 or not 0 <= nv.positivos <= nv.inoculados:
            raise ValueError("Muertos debe estar entre 0 e inoculados, e inoculados > 0.")

    x = [math.log(nv.dosis) / math.log(10) for nv in niveles]
    nn = [nv.inoculados for nv in niveles]
    y = []  # proporciones observadas, con 0 -> 0.03 y 1 -> 0.97 como el original
    for nv in niveles:
        p = nv.positivos / nv.inoculados
        y.append(0.97 if p == 1 else 0.03 if p == 0 else p)

    # Regresion provisional sin pesos
    l = [_probit(p) for p in y]
    a3, b3, c3 = sum(x), sum(v * v for v in x), sum(l)
    e3 = sum(xv * lv for xv, lv in zip(x, l))
    bp = (e3 - a3 * c3 / n) / (b3 - a3**2 / n)
    ap = c3 / n - bp * a3 / n

    primera = True
    l6 = 0
    while True:
        z5, z6, z8, w4 = [], [], [], []
        a4 = b4 = c4 = d4 = e4 = f4 = 0.0
        for k in range(n):
            esperado = bp * x[k] + ap
            px, _ = _cdf_simpson(esperado, 22)
            sondeo = _probit(px)
            px2, w = _cdf_simpson(sondeo, 24)
            pp = px2 * (1 - px2)
            peso = nn[k] * w * w / pp
            z5.append(sondeo)
            z8.append(px2)
            z6.append((sondeo - px2 / w) + y[k] / w)
            w4.append(peso)
            a4 += x[k] * peso
            b4 += x[k] ** 2 * peso
            c4 += z6[k] * peso
            d4 += z6[k] ** 2 * peso
            e4 += x[k] * z6[k] * peso
            f4 += peso
        sx = b4 - a4**2 / f4
        sy = d4 - c4**2 / f4
        xy = e4 - a4 * c4 / f4
        mx, my = a4 / f4, c4 / f4
        s = xy / sx
        p_int = my - s * mx
        l6 += 1
        if l6 == 3:
            break
        if not any(abs(z6[k] - z5[k]) > 0.1 for k in range(n)):
            break
        bp, ap = s, p_int
        y = z8[:]  # el original reemplaza Y por la proporcion esperada (linea 320)

    b9 = s * xy
    qi = sy - b9
    c9 = 3.8415999 / (s**2 * sx)
    bd = 1 - c9
    e9 = (5 - p_int) / s
    va = 1.96 / (s * bd) * math.sqrt(bd / f4 + (e9 - mx) ** 2 / sx)
    corr = c9 / bd * (e9 - mx)
    li = 10 ** (e9 + corr + va)
    ls = 10 ** (e9 + corr - va)
    po = 10**e9
    sb = 1 / math.sqrt(sx)
    gl = n - 2

    res = Resultado(
        de50=po, log_de50=e9, factor_precision=c9, desv_x196=va,
        limite_superior=li, limite_inferior=ls, pendiente=s, intercepto=p_int,
        desv_pendiente=sb, chi2_linealidad=qi, grados_libertad=gl,
        chi2_tabla=CHI2_95[gl - 1] if 1 <= gl <= len(CHI2_95) else chi2_95(gl),
        iteraciones=l6,
    )
    if dosis_letal_50:
        res.potencia = 4 * dosis_letal_50 / po
        res.potencia_lim_sup = 4 * dosis_letal_50 / li
        res.potencia_lim_inf = 4 * dosis_letal_50 / ls
    if c9 >= 1:
        res.avisos.append("Factor de precision >= 1: la pendiente no es significativa, "
                          "los limites de confianza no son validos.")
    if res.chi2_tabla is not None and qi > res.chi2_tabla:
        res.avisos.append("Chi-cuadrado de linealidad supera el valor de tabla: "
                          "los datos no se ajustan bien a una recta probit.")
    return res


# --------------------------------------------------------------------------
# PROBIT-2: dos preparaciones (patron y prueba), pendiente comun
# --------------------------------------------------------------------------
@dataclass
class Resultado2:
    potencia: float
    limite_superior: float
    limite_inferior: float
    pendiente: float
    desv_pendiente: float
    de50_patron: float
    de50_prueba: float
    chi2_linealidad: float
    gl_linealidad: int
    chi2_linealidad_tabla: float | None
    chi2_paralelismo: float
    chi2_paralelismo_tabla: float
    avisos: list[str] = field(default_factory=list)


def _validar(niveles: list[Nivel]) -> None:
    for nv in niveles:
        if nv.dosis <= 0:
            raise ValueError("Cada nivel debe ser mayor que 0.")
        if nv.inoculados <= 0 or not 0 <= nv.positivos <= nv.inoculados:
            raise ValueError("Muertos debe estar entre 0 e inoculados, e inoculados > 0.")


def calcular_2(patron: list[Nivel], prueba: list[Nivel]) -> Resultado2:
    """Port de PROBIT-2.BAS (una sola pasada de pesos, como el original)."""
    mc, wc = len(patron), len(prueba)
    if mc < 2 or wc < 2:
        raise ValueError("Cada preparacion necesita al menos 2 niveles.")
    _validar(patron)
    _validar(prueba)
    todos = patron + prueba
    n = mc + wc
    x = [math.log(nv.dosis) / math.log(10) for nv in todos]
    nn = [nv.inoculados for nv in todos]
    y = []
    for nv in todos:
        p = nv.positivos / nv.inoculados
        y.append(0.97 if p == 1 else 0.03 if p == 0 else p)
    l = [_probit(p) for p in y]

    a5, b5 = sum(x[:mc]) / mc, sum(l[:mc]) / mc
    c5, d5 = sum(x[mc:]) / wc, sum(l[mc:]) / wc
    a3, b3, c3 = sum(x), sum(v * v for v in x), sum(l)
    e3 = sum(xv * lv for xv, lv in zip(x, l))
    bp = (e3 - a3 * c3 / n) / (b3 - a3**2 / n)
    ap, at = b5 - bp * a5, d5 - bp * c5

    z6, pesos = [], []
    for k in range(n):
        esperado = bp * x[k] + (ap if k < mc else at)
        px, _ = _cdf_simpson(esperado, 24, True)
        z5 = _probit(px)
        px2, w = _cdf_simpson(z5, 24, True)
        pesos.append(nn[k] * w * w / (px2 * (1 - px2)))
        z6.append((z5 - px2 / w) + y[k] / w)

    def reg(idx):
        a = b = c = d = e = f = 0.0
        for k in idx:
            a += x[k] * pesos[k]
            b += x[k] ** 2 * pesos[k]
            c += z6[k] * pesos[k]
            d += z6[k] ** 2 * pesos[k]
            e += x[k] * z6[k] * pesos[k]
            f += pesos[k]
        return b - a**2 / f, d - c**2 / f, e - a * c / f, a / f, c / f, 1 / f

    sx, sy, xy, mx, my, pw = reg(range(mc))
    xs, ys, yx, xm, ym, wp = reg(range(mc, n))
    s1, s2, s3 = sx + xs, sy + ys, xy + yx
    bc = s3 / s1
    p1 = mx - xm - (my - ym) / bc
    c7, c6 = 1 / s1, pw + wp
    gg = 3.8415999 / (bc**2 * s1)
    qp = xy**2 / sx + yx**2 / xs - s3**2 / s1
    ql = s2 - (xy**2 / sx + yx**2 / xs)
    g1 = 1 - gg
    pc = p1 / g1 + gg * (mx - xm) / g1
    vl = 1.96 / (bc * g1) * (g1 * c6 + (p1 - mx + xm) ** 2 * c7) ** 0.5

    gl = n - 4
    res = Resultado2(
        potencia=10**p1, limite_superior=10 ** (pc + vl), limite_inferior=10 ** (pc - vl),
        pendiente=bc, desv_pendiente=math.sqrt(c7),
        de50_patron=10 ** (mx + (5 - my) / bc), de50_prueba=10 ** (xm + (5 - ym) / bc),
        chi2_linealidad=ql, gl_linealidad=gl, chi2_linealidad_tabla=chi2_95(gl),
        chi2_paralelismo=qp, chi2_paralelismo_tabla=chi2_95(1),
    )
    if gg >= 1:
        res.avisos.append("La pendiente comun no es significativa: los limites de confianza no son validos.")
    if res.chi2_linealidad_tabla is not None and ql > res.chi2_linealidad_tabla:
        res.avisos.append("Chi-cuadrado de linealidad supera el valor de tabla: los datos no se ajustan a rectas probit.")
    if qp > res.chi2_paralelismo_tabla:
        res.avisos.append("Chi-cuadrado de paralelismo supera el valor de tabla: las rectas no son paralelas.")
    return res

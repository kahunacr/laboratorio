"""Spearman-Karber: DE50 y desvio estandar (port de KARBER.BAS)."""
import math
from dataclasses import dataclass


@dataclass
class Preparacion:
    dosis_mayor: float                 # dosis mas concentrada (>0) o su logaritmo (<=0, p.ej. -1)
    factor_dilucion: float             # factor entre diluciones (>1)
    filas: list[tuple[int, int]]       # (positivos, inoculados) por dosis, de la mas concentrada


@dataclass
class DE50:
    log_de50: float
    de50: float
    desvio_log: float


@dataclass
class ResultadoKarber:
    prueba: DE50
    patron: DE50 | None = None
    valor_antigenico: float | None = None
    potencia_ui: float | None = None
    desvio_log_valor_antigenico: float | None = None


def spearman_karber(p: Preparacion) -> DE50:
    if p.factor_dilucion <= 1:
        raise ValueError("El factor de dilucion debe ser mayor que 1.")
    if not p.filas:
        raise ValueError("Falta ingresar datos.")
    for pos, ino in p.filas:
        if ino < 2:
            raise ValueError("Se necesitan al menos 2 animales inoculados por dosis.")
        if not 0 <= pos <= ino:
            raise ValueError("Los positivos deben estar entre 0 y los inoculados.")
    xx = math.log10(p.dosis_mayor) if p.dosis_mayor > 0 else p.dosis_mayor
    dd = math.log10(p.factor_dilucion)
    prop = [pos / ino for pos, ino in p.filas]
    ll = sum(prop)
    mm = sum(q * (1 - q) / (ino - 1) for q, (_, ino) in zip(prop, p.filas))
    t = 0
    if prop[0] < 1:           # la primera dosis no es 100 % positiva: se agrega una dilucion previa
        t = 1
        xx += dd
    e = xx - dd * (ll + t - 0.5)
    return DE50(log_de50=e, de50=10**e, desvio_log=dd * math.sqrt(mm))


def calcular(prueba: Preparacion, patron: Preparacion | None = None, ui_patron: float = 0.0) -> ResultadoKarber:
    r = ResultadoKarber(prueba=spearman_karber(prueba))
    if patron is not None:
        r.patron = spearman_karber(patron)
        r.valor_antigenico = r.patron.de50 / r.prueba.de50
        if ui_patron:
            r.potencia_ui = r.valor_antigenico * ui_patron
        r.desvio_log_valor_antigenico = math.sqrt(r.prueba.desvio_log**2 + r.patron.desvio_log**2)
    return r

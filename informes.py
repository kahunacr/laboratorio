"""Textos de resultados (mismas etiquetas que los programas originales, en espanol)."""


def g(v, d=7):
    return f"{v:.{d}g}"


def _cab(titulo, muestra="", fecha=""):
    L = [titulo]
    if muestra or fecha:
        L.append(f"MUESTRA: {muestra}      FECHA DEL ANALISIS: {fecha}")
    return L


def _avisos(avisos):
    return [""] + [f"AVISO: {a}" for a in avisos] if avisos else []


def probit(r, niveles, muestra, fecha):
    L = _cab("DETERMINACION DE DOSIS EFECTIVA 50 % (DE50) - ANALISIS PROBIT (C.I. BLISS, 1934)", muestra, fecha)
    L += ["", "DATOS", "NIVEL (mg/ml)     MUERTOS / INOCULADOS"]
    L += [f"{g(n.dosis):<16}  {n.positivos:>4} / {n.inoculados}" for n in niveles]
    L += ["", "RESULTADOS",
          f"Neutralizacion media (DE50)         = {g(r.de50)}"]
    if r.potencia is not None:
        L.append(f"Potencia                            = {g(r.potencia)} mg/ml")
    L += [f"Logaritmo de la DE50                = {g(r.log_de50)}",
          f"Factor de precision                 = {g(r.factor_precision)}",
          f"Desvio estandar x 1.96 de la DE50   = {g(r.desv_x196)}",
          f"Limite superior de confianza (95 %) = {g(r.limite_superior)}"]
    if r.potencia is not None:
        L.append(f"Potencia limite superior            = {g(r.potencia_lim_sup)} mg/ml")
    L.append(f"Limite inferior de confianza (95 %) = {g(r.limite_inferior)}")
    if r.potencia is not None:
        L.append(f"Potencia limite inferior            = {g(r.potencia_lim_inf)} mg/ml")
    L += [f"Ecuacion de la recta: Y = {g(r.pendiente)} (X) + ({g(r.intercepto)})   X = log dosis, Y = probit",
          f"Desvio estandar de la inclinacion   = {g(r.desv_pendiente)}",
          f"Chi-cuadrado (linealidad)           = {g(r.chi2_linealidad)} con {r.grados_libertad} g.l.",
          f"Valor maximo de chi-cuadrado (tabla)= {r.chi2_tabla:g}" if r.chi2_tabla else ""]
    return "\n".join(L + _avisos(r.avisos))


def probit2(r, patron, prueba, muestra, fecha):
    L = _cab("POTENCIA POR EL METODO PROBIT, DOS PREPARACIONES (C.I. BLISS)", muestra, fecha)
    L += ["", "DATOS  (dosis / positivos / inoculados)", "Patron:"]
    L += [f"  {g(n.dosis):<12} {n.positivos:>4} / {n.inoculados}" for n in patron]
    L.append("Prueba:")
    L += [f"  {g(n.dosis):<12} {n.positivos:>4} / {n.inoculados}" for n in prueba]
    L += ["", "RESULTADOS",
          f"Potencia                              = {g(r.potencia)}",
          f"Limite superior de confianza (95 %)   = {g(r.limite_superior)}",
          f"Limite inferior de confianza (95 %)   = {g(r.limite_inferior)}",
          f"Inclinacion combinada                 = {g(r.pendiente)}  (desvio estandar {g(r.desv_pendiente)})",
          f"DE50 preparacion de referencia        = {g(r.de50_patron)}",
          f"DE50 preparacion de prueba            = {g(r.de50_prueba)}",
          f"Chi-cuadrado (linealidad)             = {g(r.chi2_linealidad)} con {r.gl_linealidad} g.l."
          + (f" (tabla {r.chi2_linealidad_tabla:g})" if r.chi2_linealidad_tabla else ""),
          f"Chi-cuadrado (paralelismo)            = {g(r.chi2_paralelismo)} con 1 g.l. (tabla {r.chi2_paralelismo_tabla:g})"]
    return "\n".join(L + _avisos(r.avisos))


def karber(r, prueba, patron, muestra):
    L = _cab("DE50 POR EL METODO DE SPEARMAN-KARBER", muestra)
    if patron is not None:
        L += ["", "Preparacion de referencia (positivos / inoculados):"]
        L += [f"  {i}:  {p} / {n}" for i, (p, n) in enumerate(patron.filas, 1)]
    L += ["", "Preparacion de prueba (positivos / inoculados):"]
    L += [f"  {i}:  {p} / {n}" for i, (p, n) in enumerate(prueba.filas, 1)]
    L.append("")
    if patron is None:
        L += ["RESULTADOS",
              f"Titulo                                   = {g(r.prueba.de50)}",
              f"Log del titulo                           = {g(r.prueba.log_de50)}",
              f"Desvio estandar del log de la DE50       = {g(r.prueba.desvio_log)}"]
    else:
        L += ["RESULTADOS",
              f"Valor antigenico                         = {g(r.valor_antigenico)}"]
        if r.potencia_ui is not None:
            L.append(f"Potencia                                 = {g(r.potencia_ui)} U.I./ml")
        L += [f"Desvio estandar del log del valor antigenico = {g(r.desvio_log_valor_antigenico)}",
              f"DE50 (patron) = {g(r.patron.de50)}   log DE50 = {g(r.patron.log_de50)}   reciproco = {g(1 / r.patron.de50)}",
              f"DE50 (prueba) = {g(r.prueba.de50)}   log DE50 = {g(r.prueba.log_de50)}   reciproco = {g(1 / r.prueba.de50)}"]
    return "\n".join(L)


def combin(r, pruebas):
    L = ["COMBIN - RESULTADOS DEL ESTUDIO COLABORATIVO", "", "Potencias ingresadas: " +
         ", ".join(g(p.potencia) for p in pruebas), "",
         f"Potencia ponderada       = {g(r.potencia)}",
         f"Desvio estandar (log10)  = {g(r.desvio)}", "",
         f"Chi-cuadrado de homogeneidad = {g(r.chi2)} con {r.gl} g.l. (tabla {r.chi2_tabla:g})"]
    if r.homogeneo:
        L.append("Los valores ingresados son homogeneos.")
    else:
        L.append("ATENCION: revise sus datos; hay una potencia aberrante. Ingrese los datos de nuevo, "
                 "sin la potencia que parezca aberrante.")
    return "\n".join(L)


def ufc(r, conteos, factor, dosis, muestra):
    L = _cab("UFC-UFP: TITULO MEDIO DE CONTEOS DE COLONIAS / PLACAS", muestra)
    L += ["", f"Factor de dilucion = {g(factor)}   Dosis inicial = {g(dosis)}", "Conteos por dilucion:"]
    L += [f"  {i}: {' '.join(g(v) for v in c)}" for i, c in enumerate(conteos, 1)]
    L += ["", "RESULTADOS",
          f"Titulo (media) de UFC/UFP                 = {g(r.titulo)}",
          f"Desvio estandar del conteo medio          = {g(r.desvio)}",
          f"Limite superior de confianza (95 %)       = {g(r.lim_sup)}",
          f"Limite inferior de confianza (95 %)       = {g(r.lim_inf)}",
          f"Coeficiente de variacion                  = {g(r.cv)} %"]
    return "\n".join(L)


def bcg(r, dosis, conteos, muestra, protocolo):
    L = _cab("POTENCIA DE VACUNA BCG (WHO/TB/Technical Guide/77.9)")
    L.append(f"MUESTRA: {muestra}      PROTOCOLO: {protocolo}")
    nombres = ["primera", "segunda", "tercera"]
    L += ["", "DATOS"]
    for i in range(3):
        L.append(f"Dosis {g(dosis[i])}: conteos {' '.join(g(v) for v in conteos[i])}")
        L.append(f"   chi-cuadrado ({nombres[i]} dosis) = {g(r.chi2[i])} con {r.gl[i]} g.l.")
    L += ["", f"t de Student 1 (limites +2 / -2) = {g(r.t1)}",
          f"t de Student 2 (limites +2 / -2) = {g(r.t2)}", "",
          f"POTENCIA = {g(r.potencia)} colonias viables / ml"]
    return "\n".join(L)

"""Prueba rapida de la ventana: rellena cada pestana, calcula y verifica la salida."""
import tkinter as tk
from tkinter import messagebox

import app

messagebox.showerror = lambda t, m: (_ for _ in ()).throw(AssertionError(m))
raiz = tk.Tk()
P = {c.__name__: c(raiz) for c in (app.PestanaProbit, app.PestanaProbit2, app.PestanaKarber,
                                  app.PestanaCombin, app.PestanaUFC, app.PestanaBCG)}

def poner(tabla, filas):
    while len(tabla.filas) < len(filas):
        tabla.agregar()
    for v, f in zip(tabla.filas, filas):
        for s, x in zip(v, f):
            s.set(str(x))

p = P["PestanaProbit"]
poner(p.tabla, [[2, 0, 5], [3, 1, 5], ["4,5", 3, 5], ["6.75", 5, 5]]); p.v_dl50.set("1")
p.calcular(); t = p._texto(); assert "3.96928" in t and "Potencia" in t, t
p2 = P["PestanaProbit2"]
std = [[2, 0, 5], [3, 1, 5], [4.5, 3, 5], [6.75, 5, 5]]
poner(p2.t_patron, std); poner(p2.t_prueba, std)
p2.calcular(); assert "Potencia                              = 1" in p2._texto(), p2._texto()
k = P["PestanaKarber"]
poner(k.t_prueba, [[5, 5], [5, 5], [3, 5], [0, 5]]); k.calcular(); assert "-3.1" in k._texto()
k.dos.set(True); k._alternar(); poner(k.t_patron, [[5, 5], [3, 5], [0, 5]]); k.v_ui.set("10"); k.calcular()
assert "U.I./ml" in k._texto()
c = P["PestanaCombin"]
poner(c.t_s, [[100, 0.05], [110, 0.05]]); c.calcular(); assert "homogeneos" in c._texto()
c.modo.set("L"); c._cambiar(); poner(c.t_l, [[100, 150, 70], [110, 160, 75]]); c.calcular()
u = P["PestanaUFC"]
u.v_factor.set("10"); u.v_dosis.set("1e-4"); poner(u.tabla, [["200 220"], ["20 22"]]); u.calcular()
assert "Titulo" in u._texto()
b = P["PestanaBCG"]
b.v_omega.set("10"); b.v_vol.set("0.1")
poner(b.tabla, [[1, "100 100"], [10, "40 40"], [100, "15 15"]]); b.calcular(); assert "15000" in b._texto()
# limpiar y error de validacion
p.limpiar()
try:
    p.calcular(); raise SystemExit("deberia fallar")
except AssertionError as e:
    print("validacion OK:", e)
raiz.destroy()
print("GUI OK")

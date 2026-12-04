"""Probito: calculos de potencia de sueros y vacunas (ventana grafica).

Port a Python de los programas BASIC de L. Rodriguez Aguayo (OPS/OMS, 1987):
PROBIT, PROBIT-2, KARBER, COMBIN, UFC-UFP y BCG.
"""
import os
import sys
import tempfile
import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk

import bcg
import combin
import informes
import karber
import probit
import ufc_ufp


# --------------------------------------------------------------------------
# Lectura de numeros
# --------------------------------------------------------------------------
def num(texto: str, nombre: str, tipo=float):
    s = texto.strip().replace(",", ".")
    try:
        v = tipo(s)
    except ValueError:
        raise ValueError(f"{nombre}: '{texto.strip()}' no es un numero valido.") from None
    return v


def lista_num(texto: str, nombre: str) -> list[float]:
    """Numeros separados por espacios o ';'. La coma se toma como separador decimal."""
    return [num(p, nombre) for p in texto.replace(";", " ").split()]


class Tabla(ttk.Frame):
    """Tabla editable con filas que se pueden agregar o quitar."""

    def __init__(self, master, columnas, filas=4, defecto=None, ancho=11):
        super().__init__(master)
        self.columnas = columnas
        self.defecto = defecto or [""] * len(columnas)
        self.ancho = ancho
        self.filas: list[list[tk.StringVar]] = []
        ttk.Label(self, text="#", width=3).grid(row=0, column=0)
        for j, c in enumerate(columnas):
            ttk.Label(self, text=c, anchor="center").grid(row=0, column=j + 1, padx=2)
        self.cuerpo = ttk.Frame(self)
        self.cuerpo.grid(row=1, column=0, columnspan=len(columnas) + 1)
        barra = ttk.Frame(self)
        barra.grid(row=2, column=0, columnspan=len(columnas) + 1, pady=(4, 0), sticky="w")
        ttk.Button(barra, text="+ Fila", width=8, command=self.agregar).pack(side="left", padx=2)
        ttk.Button(barra, text="- Fila", width=8, command=self.quitar).pack(side="left", padx=2)
        for _ in range(filas):
            self.agregar()

    def agregar(self, valores=None):
        vals = valores or self.defecto
        i = len(self.filas)
        ttk.Label(self.cuerpo, text=str(i + 1), width=3).grid(row=i, column=0)
        vars_ = []
        for j in range(len(self.columnas)):
            v = tk.StringVar(value=str(vals[j]))
            ttk.Entry(self.cuerpo, textvariable=v, width=self.ancho, justify="right").grid(
                row=i, column=j + 1, padx=2, pady=1)
            vars_.append(v)
        self.filas.append(vars_)

    def quitar(self):
        if len(self.filas) <= 1:
            return
        self.filas.pop()
        celdas = self.cuerpo.grid_slaves(row=len(self.filas))
        for w in celdas:
            w.destroy()

    def limpiar(self, filas=None):
        for v in self.filas:
            for s in v:
                s.set("")
        for v in self.filas:
            for s, d in zip(v, self.defecto):
                if d != "":
                    s.set(str(d))

    def texto(self) -> list[tuple[int, list[str]]]:
        """Filas no vacias (se ignoran las filas completamente en blanco)."""
        out = []
        for i, v in enumerate(self.filas, 1):
            celdas = [s.get().strip() for s in v]
            # fila sin usar: vacia, o solo con los valores por defecto
            if all(c == "" or c == str(d) for c, d in zip(celdas, self.defecto)):
                continue
            out.append((i, celdas))
        return out

    def numeros(self, tipos) -> list[list]:
        res = []
        for i, celdas in self.texto():
            fila = []
            for c, t, nombre in zip(celdas, tipos, self.columnas):
                if not c:
                    raise ValueError(f"Fila {i}: falta '{nombre}'.")
                fila.append(num(c, f"Fila {i}, {nombre}", t))
            res.append(fila)
        return res


# --------------------------------------------------------------------------
# Pestana base
# --------------------------------------------------------------------------
class Pestana(ttk.Frame):
    titulo = ""
    ayuda = ""

    def __init__(self, master):
        super().__init__(master, padding=8)
        izq = ttk.Frame(self)
        izq.pack(side="left", fill="y", padx=(0, 10))
        der = ttk.Frame(self)
        der.pack(side="left", fill="both", expand=True)

        ttk.Label(izq, text=self.ayuda, wraplength=380, justify="left", foreground="#444").pack(
            anchor="w", pady=(0, 8))
        self.construir(izq)
        botones = ttk.Frame(izq)
        botones.pack(anchor="w", pady=10)
        ttk.Button(botones, text="Calcular", command=self.calcular).pack(side="left", padx=2)
        ttk.Button(botones, text="Nuevo analisis", command=self.limpiar).pack(side="left", padx=2)

        self.salida = tk.Text(der, wrap="none", font=("Consolas" if os.name == "nt" else "Menlo", 10),
                              width=70, height=30, state="disabled", background="#fbfbfb")
        sy = ttk.Scrollbar(der, command=self.salida.yview)
        self.salida.configure(yscrollcommand=sy.set)
        pie = ttk.Frame(der)
        pie.pack(side="bottom", fill="x", pady=(6, 0))
        ttk.Button(pie, text="Copiar", command=self.copiar).pack(side="left", padx=2)
        ttk.Button(pie, text="Guardar...", command=self.guardar).pack(side="left", padx=2)
        if os.name == "nt":
            ttk.Button(pie, text="Imprimir", command=self.imprimir).pack(side="left", padx=2)
        sy.pack(side="right", fill="y")
        self.salida.pack(side="left", fill="both", expand=True)

    # a sobrescribir
    def construir(self, padre):
        raise NotImplementedError

    def informe(self) -> str:
        raise NotImplementedError

    def limpiar(self):
        raise NotImplementedError

    # comunes
    def campo(self, padre, etiqueta, valor="", ancho=18):
        fila = ttk.Frame(padre)
        fila.pack(anchor="w", pady=1, fill="x")
        ttk.Label(fila, text=etiqueta, width=30, anchor="w").pack(side="left")
        v = tk.StringVar(value=valor)
        ttk.Entry(fila, textvariable=v, width=ancho).pack(side="left")
        return v

    def encabezado(self, padre):
        self.v_muestra = self.campo(padre, "Identificacion de la muestra", "", 24)
        self.v_fecha = self.campo(padre, "Fecha del analisis", date.today().strftime("%d/%m/%Y"), 24)

    def calcular(self):
        try:
            texto = self.informe()
        except (ValueError, ZeroDivisionError, OverflowError) as e:
            if isinstance(e, ZeroDivisionError):
                e = "No se puede calcular con estos datos (division por cero). Revise los valores."
            elif isinstance(e, OverflowError):
                e = "Los datos producen un resultado fuera de rango. Revise los valores."
            messagebox.showerror("Datos no validos", str(e))
            return
        self.salida.configure(state="normal")
        self.salida.delete("1.0", "end")
        self.salida.insert("1.0", texto)
        self.salida.configure(state="disabled")

    def _texto(self) -> str:
        return self.salida.get("1.0", "end").strip()

    def copiar(self):
        t = self._texto()
        if t:
            self.clipboard_clear()
            self.clipboard_append(t)

    def guardar(self):
        t = self._texto()
        if not t:
            messagebox.showinfo("Guardar", "Primero calcule un resultado.")
            return
        ruta = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Texto", "*.txt")],
                                            initialfile=f"{self.titulo.replace(' ', '_')}.txt")
        if ruta:
            with open(ruta, "a", encoding="utf-8") as f:
                f.write(t + "\n\n")

    def imprimir(self):
        t = self._texto()
        if not t:
            messagebox.showinfo("Imprimir", "Primero calcule un resultado.")
            return
        try:
            with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
                f.write(t)
            os.startfile(f.name, "print")  # solo Windows
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Imprimir", f"No se pudo imprimir: {e}")


# --------------------------------------------------------------------------
# Pestanas
# --------------------------------------------------------------------------
class PestanaProbit(Pestana):
    titulo = "Probit"
    ayuda = ("Neutralizacion media (DE50) con limites de confianza al 95 % por analisis probit (Bliss, 1934).\n"
             "Ingrese cada nivel (mg de veneno neutralizado por ml de antiveneno), cuantos animales murieron "
             "y cuantos se inocularon. Si indica la dosis letal 50 % del veneno (mg) tambien se calcula la potencia.")

    def construir(self, p):
        self.encabezado(p)
        self.v_dl50 = self.campo(p, "Dosis letal 50 % del veneno (mg)", "0")
        ttk.Label(p, text="(0 = no calcular potencia)", foreground="#666").pack(anchor="w")
        self.tabla = Tabla(p, ["Nivel (mg/ml)", "Muertos", "Inoculados"], filas=4,
                           defecto=["", "", "5"])
        self.tabla.pack(anchor="w", pady=8)

    def informe(self):
        filas = self.tabla.numeros([float, int, int])
        niveles = [probit.Nivel(*f) for f in filas]
        dl50 = num(self.v_dl50.get() or "0", "Dosis letal 50 %")
        res = probit.calcular(niveles, dl50)
        return informes.probit(res, niveles, self.v_muestra.get(), self.v_fecha.get())

    def limpiar(self):
        self.tabla.limpiar()
        self.v_muestra.set("")
        self.v_dl50.set("0")


class PestanaProbit2(Pestana):
    titulo = "Probit-2"
    ayuda = ("Potencia relativa de una preparacion de prueba frente a un patron (dos preparaciones, pendiente comun), "
             "con limites de confianza, linealidad y paralelismo. Cada preparacion necesita al menos 2 niveles.")

    def construir(self, p):
        self.encabezado(p)
        ttk.Label(p, text="Preparacion PATRON", font=("TkDefaultFont", 10, "bold")).pack(anchor="w", pady=(8, 0))
        self.t_patron = Tabla(p, ["Dosis", "Positivos", "Inoculados"], filas=4, defecto=["", "", "5"])
        self.t_patron.pack(anchor="w")
        ttk.Label(p, text="Preparacion PRUEBA", font=("TkDefaultFont", 10, "bold")).pack(anchor="w", pady=(8, 0))
        self.t_prueba = Tabla(p, ["Dosis", "Positivos", "Inoculados"], filas=4, defecto=["", "", "5"])
        self.t_prueba.pack(anchor="w")

    def informe(self):
        pa = [probit.Nivel(*f) for f in self.t_patron.numeros([float, int, int])]
        pr = [probit.Nivel(*f) for f in self.t_prueba.numeros([float, int, int])]
        return informes.probit2(probit.calcular_2(pa, pr), pa, pr, self.v_muestra.get(), self.v_fecha.get())

    def limpiar(self):
        self.t_patron.limpiar()
        self.t_prueba.limpiar()
        self.v_muestra.set("")


class PestanaKarber(Pestana):
    titulo = "Karber"
    ayuda = ("DE50 por el metodo de Spearman-Karber, con una preparacion (titulo) o con dos (prueba y patron: "
             "valor antigenico y, si da las U.I./ml del patron, la potencia).\n"
             "Dosis mayor: positiva (p. ej. 0.1) o su logaritmo (p. ej. -1). Filas: de la dosis mas concentrada "
             "a la mas diluida. Cada dosis necesita al menos 2 animales.")

    def construir(self, p):
        self.v_muestra = self.campo(p, "Identificacion de la muestra", "", 24)
        self.dos = tk.BooleanVar(value=False)
        ttk.Checkbutton(p, text="Comparar contra un patron (dos preparaciones)", variable=self.dos,
                        command=self._alternar).pack(anchor="w", pady=4)
        ttk.Label(p, text="Preparacion PRUEBA", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        self.v_dosis = self.campo(p, "Dosis mayor (o su log)", "0.1")
        self.v_factor = self.campo(p, "Factor de dilucion", "10")
        self.t_prueba = Tabla(p, ["Positivos", "Inoculados"], filas=5, defecto=["", "5"])
        self.t_prueba.pack(anchor="w", pady=4)
        self.marco_patron = ttk.Frame(p)
        ttk.Label(self.marco_patron, text="Preparacion PATRON (referencia)",
                  font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        self.v_ui = self.campo(self.marco_patron, "U.I./ml del patron (0 = sin U.I.)", "0")
        self.v_dosis_p = self.campo(self.marco_patron, "Dosis mayor (o su log)", "0.1")
        self.v_factor_p = self.campo(self.marco_patron, "Factor de dilucion", "10")
        self.t_patron = Tabla(self.marco_patron, ["Positivos", "Inoculados"], filas=5, defecto=["", "5"])
        self.t_patron.pack(anchor="w", pady=4)

    def _alternar(self):
        if self.dos.get():
            self.marco_patron.pack(anchor="w")
        else:
            self.marco_patron.pack_forget()

    def _prep(self, v_dosis, v_factor, tabla):
        filas = tabla.numeros([int, int])
        return karber.Preparacion(num(v_dosis.get(), "Dosis mayor"), num(v_factor.get(), "Factor de dilucion"),
                                  [tuple(f) for f in filas])

    def informe(self):
        prueba = self._prep(self.v_dosis, self.v_factor, self.t_prueba)
        patron, ui = None, 0.0
        if self.dos.get():
            patron = self._prep(self.v_dosis_p, self.v_factor_p, self.t_patron)
            ui = num(self.v_ui.get() or "0", "U.I./ml del patron")
        res = karber.calcular(prueba, patron, ui)
        return informes.karber(res, prueba, patron, self.v_muestra.get())

    def limpiar(self):
        self.t_prueba.limpiar()
        self.t_patron.limpiar()
        self.v_muestra.set("")


class PestanaCombin(Pestana):
    titulo = "Combin"
    ayuda = ("Potencia final ponderada de un estudio colaborativo, con su desvio estandar y prueba de homogeneidad. "
             "Para cada prueba ingrese la potencia y ya sea el desvio estandar (del log10 de la potencia) o los "
             "limites de confianza superior e inferior.")

    def construir(self, p):
        self.modo = tk.StringVar(value="S")
        f = ttk.Frame(p)
        f.pack(anchor="w", pady=4)
        ttk.Radiobutton(f, text="Potencia y desvio estandar", variable=self.modo, value="S",
                        command=self._cambiar).pack(anchor="w")
        ttk.Radiobutton(f, text="Potencia y limites de confianza", variable=self.modo, value="L",
                        command=self._cambiar).pack(anchor="w")
        self.marco = ttk.Frame(p)
        self.marco.pack(anchor="w")
        self.t_s = Tabla(self.marco, ["Potencia", "Desvio estandar"], filas=4)
        self.t_l = Tabla(self.marco, ["Potencia", "Lim. superior", "Lim. inferior"], filas=4)
        self.t_s.pack(anchor="w")

    def _cambiar(self):
        self.t_s.pack_forget()
        self.t_l.pack_forget()
        (self.t_s if self.modo.get() == "S" else self.t_l).pack(anchor="w")

    def informe(self):
        if self.modo.get() == "S":
            pruebas = [combin.Prueba(a, desvio=b) for a, b in self.t_s.numeros([float, float])]
        else:
            pruebas = [combin.Prueba(a, lim_sup=b, lim_inf=c) for a, b, c in self.t_l.numeros([float] * 3)]
        return informes.combin(combin.calcular(pruebas), pruebas)

    def limpiar(self):
        self.t_s.limpiar()
        self.t_l.limpiar()


class PestanaUFC(Pestana):
    titulo = "UFC-UFP"
    ayuda = ("Titulo medio de conteos de colonias (UFC) o unidades formadoras de placas (UFP), con desvio estandar, "
             "limites de confianza al 95 % y coeficiente de variacion.\n"
             "Una fila por dilucion, de la mas concentrada a la mas diluida; en 'Conteos' escriba el conteo de "
             "cada placa o tubo separado por espacios.")

    def construir(self, p):
        self.v_muestra = self.campo(p, "Identificacion de la muestra", "", 24)
        self.v_factor = self.campo(p, "Factor de dilucion", "10")
        self.v_dosis = self.campo(p, "Dosis inicial (p. ej. 1.5E-4)", "")
        self.tabla = Tabla(p, ["Conteos de las placas (separados por espacios)"], filas=4, ancho=44)
        self.tabla.pack(anchor="w", pady=8)

    def informe(self):
        conteos = []
        for i, celdas in self.tabla.texto():
            vals = lista_num(celdas[0], f"Fila {i}")
            if any(v < 0 for v in vals):
                raise ValueError(f"Fila {i}: los conteos no pueden ser negativos.")
            conteos.append(vals)
        if not conteos:
            raise ValueError("Ingrese los conteos de al menos una dilucion.")
        factor = num(self.v_factor.get(), "Factor de dilucion")
        dosis = num(self.v_dosis.get(), "Dosis inicial")
        res = ufc_ufp.calcular(conteos, factor, dosis)
        return informes.ufc(res, conteos, factor, dosis, self.v_muestra.get())

    def limpiar(self):
        self.tabla.limpiar()
        self.v_muestra.set("")


class PestanaBCG(Pestana):
    titulo = "BCG"
    ayuda = ("Potencia (colonias viables/ml) de la vacuna BCG segun WHO/TB/Technical Guide/77.9.\n"
             "Tres dosis, de la mas concentrada a la mas diluida; en 'Conteos' escriba el conteo de colonias de "
             "cada tubo legible, separado por espacios. Use notacion cientifica si hace falta (p. ej. .5E-4).")

    def construir(self, p):
        self.v_muestra = self.campo(p, "Identificacion de la muestra", "", 24)
        self.v_prot = self.campo(p, "Protocolo numero", "", 24)
        self.v_omega = self.campo(p, "Nro. ideal de colonias (omega)", "")
        self.v_vol = self.campo(p, "Volumen de inoculacion", "")
        self.tabla = Tabla(p, ["Dosis", "Conteos de colonias (espacios)"], filas=3, ancho=30)
        self.tabla.pack(anchor="w", pady=8)

    def informe(self):
        filas = self.tabla.texto()
        if len(filas) != 3:
            raise ValueError("Ingrese exactamente 3 dosis.")
        dosis, conteos = [], []
        for i, celdas in filas:
            if not celdas[0] or not celdas[1]:
                raise ValueError(f"Fila {i}: falta la dosis o los conteos.")
            dosis.append(num(celdas[0], f"Fila {i}, dosis"))
            conteos.append(lista_num(celdas[1], f"Fila {i}, conteos"))
        omega = num(self.v_omega.get(), "Omega")
        vol = num(self.v_vol.get(), "Volumen de inoculacion")
        res = bcg.calcular(omega, vol, dosis, conteos)
        return informes.bcg(res, dosis, conteos, self.v_muestra.get(), self.v_prot.get())

    def limpiar(self):
        self.tabla.limpiar()
        for v in (self.v_muestra, self.v_prot, self.v_omega, self.v_vol):
            v.set("")


# --------------------------------------------------------------------------
def main():
    raiz = tk.Tk()
    raiz.title("Probito - potencia de sueros y vacunas")
    raiz.geometry("1180x800")
    try:
        ttk.Style().theme_use("vista" if os.name == "nt" else "clam")
    except tk.TclError:
        pass
    cuaderno = ttk.Notebook(raiz)
    cuaderno.pack(fill="both", expand=True, padx=6, pady=6)
    for cls in (PestanaProbit, PestanaProbit2, PestanaKarber, PestanaCombin, PestanaUFC, PestanaBCG):
        cuaderno.add(cls(cuaderno), text=cls.titulo)
    raiz.mainloop()


if __name__ == "__main__":
    sys.exit(main())

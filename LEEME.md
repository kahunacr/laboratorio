# Probito (version Python)

Port a Python de los programas BASIC de L. Rodriguez Aguayo (OPS/OMS, 1987) usados para calcular
la potencia de sueros antiofidicos y vacunas. Ventana con una pestana por programa:

| Pestana | Programa original | Calcula |
|---|---|---|
| Probit | PROBIT, PROBIT1 | DE50 (neutralizacion media) con limites 95 %, potencia si se da la DL50 |
| Probit-2 | PROBIT-2 | Potencia relativa patron/prueba, linealidad, paralelismo |
| Karber | KARBER | DE50 por Spearman-Karber (1 o 2 preparaciones) |
| Combin | COMBIN | Potencia ponderada de un estudio colaborativo |
| UFC-UFP | UFC-UFP | Titulo medio, limites 95 %, CV |
| BCG | BCG | Potencia de vacuna BCG (colonias viables/ml) |

No se porto `TT.BAS` (STATLAB): es otro programa, no lo llama el menu.

## Uso
- Con Python 3.10+ instalado: doble clic en `Iniciar_Probito.bat` (o `python app.py`).
- Sin Python en los equipos: en un Windows con Python ejecutar `construir_exe.bat`; genera `dist\Probito.exe`.
- Los resultados se pueden copiar, guardar en .txt o imprimir.
- Decimales con punto o coma. Las filas en blanco se ignoran.

## Pruebas
`python -m unittest test_probit test_otros` (el modulo Probit reproduce los valores de la captura del programa original).

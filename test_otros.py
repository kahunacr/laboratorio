import math
import unittest

import bcg, combin, karber, ufc_ufp
from probit import Nivel, calcular_2

STD = [Nivel(2, 0, 5), Nivel(3, 1, 5), Nivel(4.5, 3, 5), Nivel(6.75, 5, 5)]


class Probit2Test(unittest.TestCase):
    def test_preparaciones_identicas(self):
        r = calcular_2(STD, list(STD))
        self.assertAlmostEqual(r.potencia, 1.0, places=9)
        self.assertAlmostEqual(r.chi2_paralelismo, 0.0, places=6)
        self.assertAlmostEqual(r.de50_patron, r.de50_prueba, places=9)

    def test_prueba_con_dosis_dobles(self):
        prueba = [Nivel(n.dosis * 2, n.positivos, n.inoculados) for n in STD]
        r = calcular_2(STD, prueba)
        self.assertAlmostEqual(r.potencia, 0.5, places=6)
        self.assertAlmostEqual(r.de50_prueba / r.de50_patron, 2.0, places=6)
        self.assertLess(r.limite_inferior, r.potencia)
        self.assertGreater(r.limite_superior, r.potencia)


class KarberTest(unittest.TestCase):
    def test_ejemplo_manual(self):
        # p = 1, 1, .6, 0  ->  log DE50 = -1 - 1*(2.6 - .5) = -3.1
        p = karber.Preparacion(0.1, 10, [(5, 5), (5, 5), (3, 5), (0, 5)])
        r = karber.calcular(p)
        self.assertAlmostEqual(r.prueba.log_de50, -3.1)
        self.assertAlmostEqual(r.prueba.desvio_log, math.sqrt(0.6 * 0.4 / 4))

    def test_logaritmo_directo_y_dosis_previa(self):
        # la primera dosis no es 100 % positiva: se agrega una dilucion previa (T=1)
        r = karber.spearman_karber(karber.Preparacion(-1, 10, [(4, 5), (2, 5), (0, 5)]))
        self.assertAlmostEqual(r.log_de50, 0 - (0.8 + 0.4 + 1 - 0.5))

    def test_dos_preparaciones(self):
        p = karber.Preparacion(0.1, 10, [(5, 5), (3, 5), (0, 5)])
        q = karber.Preparacion(0.1, 10, [(5, 5), (5, 5), (3, 5), (0, 5)])
        r = karber.calcular(q, p, ui_patron=10)
        self.assertAlmostEqual(r.patron.log_de50, -1 - (1 + 0.6 - 0.5))
        self.assertAlmostEqual(r.valor_antigenico, r.patron.de50 / r.prueba.de50)
        self.assertAlmostEqual(r.potencia_ui, r.valor_antigenico * 10)


class CombinTest(unittest.TestCase):
    def test_media_ponderada(self):
        r = combin.calcular([combin.Prueba(100, 0.05), combin.Prueba(110, 0.05)])
        self.assertAlmostEqual(r.potencia, math.sqrt(100 * 110), places=6)
        self.assertAlmostEqual(r.desvio, math.sqrt(1 / 800), places=9)  # W = 1/0.05^2 = 400 por prueba; Z = 800
        self.assertTrue(r.homogeneo)

    def test_limites_equivalen_a_desvio(self):
        a = combin.calcular([combin.Prueba(100, 0.1), combin.Prueba(150, 0.2)])
        b = combin.calcular([
            combin.Prueba(100, lim_sup=10 ** (2 + 1.96 * 0.1), lim_inf=10 ** (2 - 1.96 * 0.1)),
            combin.Prueba(150, lim_sup=10 ** (math.log10(150) + 1.96 * 0.2), lim_inf=10 ** (math.log10(150) - 1.96 * 0.2)),
        ])
        self.assertAlmostEqual(a.potencia, b.potencia, places=6)

    def test_aberrante(self):
        r = combin.calcular([combin.Prueba(100, 0.05), combin.Prueba(400, 0.05)])
        self.assertFalse(r.homogeneo)


class UFCTest(unittest.TestCase):
    def test_titulo(self):
        r = ufc_ufp.calcular([[200, 220], [20, 22]], factor=10, dosis_inicial=1e-4)
        a = 2 + 2 / 10
        self.assertAlmostEqual(r.titulo, 462 / a * 1e4, places=3)
        self.assertAlmostEqual(r.desvio, math.sqrt(462 / a / a))

    def test_dosis_mayor_o_igual_a_uno(self):
        r = ufc_ufp.calcular([[10, 10]], factor=10, dosis_inicial=5)
        self.assertAlmostEqual(r.titulo, 10 * 5)


class BCGTest(unittest.TestCase):
    def test_rama_dosis_alta(self):
        # media de la 3a dosis (15) >= omega (10): N1 = X(3)/V * media3
        r = bcg.calcular(10, 0.1, [1, 10, 100], [[100, 100], [40, 40], [15, 15]])
        self.assertEqual(r.rama, 3)
        self.assertAlmostEqual(r.potencia, 100 / 0.1 * 15)

    def test_rama_cero(self):
        r = bcg.calcular(100, 0.1, [1, 10, 100], [[10, 10], [5, 5], [1, 1]])
        self.assertEqual(r.rama, 0)
        self.assertAlmostEqual(r.potencia, 1 / 0.1 * 0.5 * (10 + 5 + 2))

    def test_validacion(self):
        with self.assertRaises(ValueError):
            bcg.calcular(10, 0.1, [1, 10, 100], [[0, 0], [1], [1]])


if __name__ == "__main__":
    unittest.main()

import unittest

from probit import Nivel, calcular

ORIGINAL = [Nivel(2, 0, 5), Nivel(3, 1, 5), Nivel(4.5, 3, 5), Nivel(6.75, 5, 5)]


class ProbitTest(unittest.TestCase):
    def test_coincide_con_programa_original(self):
        # Valores de la captura de PROBIT1.BAS (el original usa precision simple)
        r = calcular(ORIGINAL)
        self.assertAlmostEqual(r.de50, 3.969279, delta=3.969279e-5)
        self.assertAlmostEqual(r.log_de50, 0.5987116, delta=1e-5)
        self.assertAlmostEqual(r.factor_precision, 0.5087598, delta=1e-5)
        self.assertAlmostEqual(r.desv_x196, 0.1525217, delta=1e-5)
        self.assertAlmostEqual(r.limite_superior, 5.847156, delta=5.8e-5)
        self.assertAlmostEqual(r.limite_inferior, 2.896685, delta=2.9e-5)
        self.assertAlmostEqual(r.pendiente, 6.907666, delta=6.9e-5)
        self.assertAlmostEqual(r.intercepto, 0.8643008, delta=1e-5)
        self.assertAlmostEqual(r.desv_pendiente, 2.513805, delta=2.5e-5)
        self.assertEqual((r.grados_libertad, r.chi2_tabla), (2, 5.99))

    def test_potencia(self):
        r = calcular(ORIGINAL, dosis_letal_50=1.0)
        self.assertAlmostEqual(r.potencia, 4 / r.de50)

    def test_validacion(self):
        with self.assertRaises(ValueError):
            calcular(ORIGINAL[:2])
        with self.assertRaises(ValueError):
            calcular([Nivel(2, 6, 5), Nivel(3, 1, 5), Nivel(4, 2, 5)])


if __name__ == "__main__":
    unittest.main()

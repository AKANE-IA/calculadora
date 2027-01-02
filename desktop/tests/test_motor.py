import unittest

from akane.motor import ErrorCalculo, calcular

ORIGINALES = [
    ("8+7", "15"), ("2-5", "-3"), ("6*4", "24"), ("9/4", "2.25"),
    ("-7+2", "-5"), ("+4", "4"), ("3*-2", "-6"), ("0.1+0.2", "0.3"),
    ("1/3", "0.333333333333"), ("2+3*4", "14"), ("8/4*2", "4"),
    ("10%", "0.1"), ("200+10%", "220"), ("200-10%", "180"), ("200*10%", "20"),
    ("8/0", None), ("1..2", None), ("4+", None), ("abc", None), ("", None),
]


class PruebasMotor(unittest.TestCase):
    def comprobar(self, casos):
        for entrada, esperado in casos:
            with self.subTest(entrada=entrada):
                if esperado is None:
                    with self.assertRaises(ErrorCalculo):
                        calcular(entrada)
                else:
                    self.assertEqual(calcular(entrada), esperado)

    def test_casos_originales(self):
        self.comprobar(ORIGINALES)

    def test_formato_javascript(self):
        self.comprobar([
            ("1e20", "100000000000000000000"),
            ("123456789012*1000000000", "123456789012000000000"),
            ("1e21", "1e+21"),
            ("-1.5e300", "-1.5e+300"),
            ("0.000001", "0.000001"),
            ("0.0000001", "1e-7"),
            ("1/3000000", "3.33333333333e-7"),
            ("-0", "0"),
            ("100", "100"),
            ("5e-324", "5e-324"),
            ("999999999999.9", "1000000000000"),
            ("100000000000.5", "100000000001"),
            ("-100000000000.5", "-100000000001"),
            ("2/3", "0.666666666667"),
        ])

    def test_porcentajes_y_signos(self):
        self.comprobar([
            ("50%+10%", "0.55"),
            ("200+10%*2", "200.2"),
            ("200+10%/2", "200.05"),
            ("-200-10%", "-180"),
            ("3--2", "5"),
            ("10/-4", "-2.5"),
            ("10%%", None),
        ])

    def test_espacios_y_entradas_invalidas(self):
        self.comprobar([
            (" 1 + 2 ", "3"), ("\ufeff4\u00a0", "4"),
            ("2 3", None), ("1e400", None), ("1e308*10", None),
            ("1e308*10*0", None), ("8/-0", None), ("1_0", None),
            ("\u0661+1", None), ("1,5", None), ("(1)", None), ("nan", None),
        ])
        with self.assertRaises(ErrorCalculo):
            calcular(None)

    def test_mensajes(self):
        with self.assertRaisesRegex(ErrorCalculo, "^División por cero$"):
            calcular("8/0")
        with self.assertRaisesRegex(ErrorCalculo, "^Expresión inválida$"):
            calcular("4+")

    def test_expresion_larga(self):
        self.assertEqual(calcular("+".join(["1"] * 5000)), "5000")


if __name__ == "__main__":
    unittest.main()

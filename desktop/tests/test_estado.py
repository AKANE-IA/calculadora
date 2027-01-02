import unittest

from akane.estado import Calculadora, mostrar, traducir


def pulsar(teclas, calculadora=None):
    calculadora = calculadora or Calculadora()
    for tecla in teclas:
        calculadora.pulsar(tecla)
    return calculadora


class PruebasEstado(unittest.TestCase):
    def test_entrada(self):
        for teclas, esperado in (
            ("", ""), ("007", "7"), ("0.5", "0.5"), (".5", "0.5"),
            ("1..2", "1.2"), ("-5", "-5"), ("+5", "0+5"), ("5+*", "5*"),
            ("5*-", "5*-"), ("5*-+", "5+"), ("5--", "5-"), ("%", ""),
            ("5%%", "5%"), ("5%3", "5%"), ("5+%", "5+"), ("5%+3", "5%+3"),
            ("1234567890123", "123456789012"),
        ):
            with self.subTest(teclas=teclas):
                self.assertEqual(pulsar(teclas).expresion, esperado)

    def test_cambio_de_signo(self):
        for antes, despues in (
            ("", ""), ("5", "-5"), ("-5", "5"), ("3+5", "3-5"), ("3-5", "3+5"),
            ("3*5", "3*-5"), ("3*-5", "3*5"), ("5%", "-5%"), ("3+", "3+"),
            ("1e+21", "-1e+21"), ("2+1e-7", "2-1e-7"),
        ):
            with self.subTest(antes=antes):
                calculadora = Calculadora()
                calculadora.expresion = antes
                calculadora.pulsar("±")
                self.assertEqual(calculadora.expresion, despues)

    def test_borrar_y_limpiar(self):
        calculadora = pulsar(["1", "2", "⌫"])
        self.assertEqual(calculadora.expresion, "1")
        calculadora.pulsar("AC")
        self.assertEqual(calculadora.pantalla, "0")

    def test_limite_de_expresion(self):
        calculadora = pulsar("1+" * 60)
        self.assertLessEqual(len(calculadora.expresion), 91)

    def test_resultado(self):
        calculadora = pulsar("2+2=")
        self.assertEqual((calculadora.pantalla, calculadora.previo), ("4", "2+2 ="))
        calculadora.pulsar("=")
        self.assertEqual(len(calculadora.historial), 1)
        pulsar("*3=", calculadora)
        self.assertEqual(calculadora.pantalla, "12")
        calculadora.pulsar("7")
        self.assertEqual((calculadora.expresion, calculadora.previo), ("7", ""))

    def test_punto_tras_resultado(self):
        self.assertEqual(pulsar("2+2=.").expresion, "0.")

    def test_error_recuperable(self):
        calculadora = pulsar("8/0=")
        self.assertEqual(calculadora.pantalla, "División por cero")
        self.assertEqual(calculadora.previo, "8÷0")
        self.assertEqual(calculadora.historial, [])
        calculadora.pulsar("5")
        self.assertEqual(calculadora.pantalla, "8÷5")

    def test_igual_vacio(self):
        self.assertEqual(pulsar("=").historial, [])

    def test_historial(self):
        calculadora = Calculadora()
        for numero in range(35):
            pulsar(["AC", *f"{numero}+1", "="], calculadora)
        self.assertEqual(len(calculadora.historial), 30)
        self.assertEqual(calculadora.historial[0], ("34+1", "35"))
        self.assertEqual(calculadora.historial[-1], ("5+1", "6"))
        calculadora.recuperar(29)
        self.assertEqual((calculadora.pantalla, calculadora.previo), ("6", "5+1 ="))
        self.assertTrue(calculadora.resultado)
        calculadora.limpiar_historial()
        self.assertEqual(calculadora.historial, [])
        self.assertEqual(calculadora.pantalla, "6")
        self.assertEqual(Calculadora().historial, [])

    def test_teclado(self):
        for tecla, caracter, esperado in (
            ("Return", "\r", "="), ("KP_Enter", "\r", "="), ("Escape", "\x1b", "AC"),
            ("Delete", "\x7f", "AC"), ("BackSpace", "\b", "⌫"), ("comma", ",", "."),
            ("x", "x", "*"), ("X", "X", None), ("5", "5", "5"), ("equal", "=", "="),
            ("a", "a", None), ("Shift_L", "", None),
        ):
            with self.subTest(tecla=tecla):
                self.assertEqual(traducir(tecla, caracter), esperado)

    def test_simbolos(self):
        self.assertEqual(mostrar("8/2*-3"), "8÷2×−3")


if __name__ == "__main__":
    unittest.main()

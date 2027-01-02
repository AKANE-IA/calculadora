import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace

from akane.interfaz import Aplicacion, envolver, recortar, tamano_valor
from akane.preferencias import Preferencias


class PruebasTexto(unittest.TestCase):
    def test_envolver(self):
        self.assertEqual(envolver("abcdefg", 3, lambda _: 1), ["abc", "def", "g"])
        self.assertEqual(envolver("ab", 1, lambda _: 5), ["a", "b"])

    def test_recortar(self):
        self.assertEqual(recortar("abcdef", 3, 0), ("def", 0))
        self.assertEqual(recortar("abcdef", 3, 99), ("abc", 3))
        self.assertEqual(recortar("ab", 3, 2), ("ab", 0))

    def test_tamano(self):
        self.assertEqual(tamano_valor("0"), 46)
        self.assertEqual(tamano_valor("1" * 90), 19)


class PruebasInterfaz(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.preferencias = Preferencias(Path(carpeta.name) / "preferencias.json")
        try:
            self.raiz = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        self.addCleanup(self.raiz.destroy)
        self.errores = []
        self.raiz.report_callback_exception = lambda *datos: self.errores.append(datos)
        self.app = Aplicacion(self.raiz, preferencias=self.preferencias)
        self.raiz.update()
        self.app.redibujar()

    def tearDown(self):
        self.assertEqual(self.errores, [])

    def teclear(self, tecla, caracter="", estado=0):
        return self.app.al_teclear(
            SimpleNamespace(keysym=tecla, char=caracter, state=estado)
        )

    def escribir(self, texto):
        for caracter in texto:
            self.teclear(caracter, caracter)

    def clic(self, nombre):
        control = self.app.control(nombre)
        self.assertIsNotNone(control, nombre)
        x, y = control.x + control.ancho // 2, control.y + control.alto // 2
        control.lienzo.event_generate("<ButtonPress-1>", x=x, y=y)
        control.lienzo.event_generate("<ButtonRelease-1>", x=x, y=y)
        self.raiz.update()

    def visible(self):
        return self.app.lienzo.itemcget("valor", "text")

    def test_teclado(self):
        self.escribir("1,5x2")
        self.assertEqual(self.visible(), "1.5×2")
        self.teclear("Return", "\r")
        self.assertEqual(self.visible(), "3")
        self.teclear("BackSpace", "\b")
        self.assertEqual(self.visible(), "0")
        self.escribir("12")
        self.teclear("Delete", "\x7f")
        self.assertEqual(self.visible(), "0")
        self.escribir("12")
        self.teclear("Escape", "\x1b")
        self.assertEqual(self.visible(), "0")

    def test_atajos_ignorados(self):
        self.teclear("5", "5", 0x0004)
        self.teclear("5", "5", 0x20000)
        self.assertEqual(self.visible(), "0")

    def test_raton(self):
        for tecla in ("AC", "2", "+", "3", "*", "4", "="):
            self.clic(f"tecla:{tecla}")
        self.assertEqual(self.visible(), "14")

    def test_soltar_fuera_cancela(self):
        control = self.app.control("tecla:5")
        self.app.lienzo.event_generate("<ButtonPress-1>", x=control.x + 5, y=control.y + 5)
        self.assertEqual(control.estado, "presionado")
        self.app.lienzo.event_generate("<ButtonRelease-1>", x=1, y=1)
        self.assertEqual(control.estado, "normal")
        self.assertEqual(self.visible(), "0")

    def test_tema_persistente(self):
        self.clic("tema")
        self.assertEqual(self.app.tema, "oscuro")
        self.assertEqual(self.preferencias.leer_tema(), "oscuro")
        self.clic("tema")
        self.assertEqual(self.preferencias.leer_tema(), "claro")

    def test_historial(self):
        self.escribir("2+2=")
        self.escribir("*3=")
        self.clic("historial")
        self.assertTrue(self.app.modal)
        self.escribir("9")
        self.assertEqual(self.app.calculadora.pantalla, "12")
        self.clic("fila:1")
        self.assertFalse(self.app.modal)
        self.assertEqual(self.visible(), "4")
        self.clic("historial")
        self.clic("limpiar")
        self.assertIsNone(self.app.control("fila:0"))
        self.assertIsNone(self.app.control("limpiar"))
        self.clic("cerrar")
        self.assertFalse(self.app.modal)

    def test_historial_largo(self):
        for numero in range(30):
            self.escribir(f"{numero}+123456789012+123456789012+123456789012=")
        self.clic("historial")
        for _ in range(31):
            self.teclear("Tab", "\t")
        self.assertEqual(self.app.foco, "fila:29")
        self.raiz.update()
        self.assertGreater(self.app.lista.canvasy(0), 0)
        self.teclear("Return", "\r")
        self.assertFalse(self.app.modal)
        self.assertEqual(self.app.calculadora.pantalla, "370370367036")

    def test_navegacion_con_teclado(self):
        self.teclear("Tab", "\t")
        self.assertEqual(self.app.foco, "tema")
        self.teclear("Tab", "\t")
        self.teclear("Return", "\r")
        self.assertTrue(self.app.modal)
        self.teclear("Escape", "\x1b")
        self.assertFalse(self.app.modal)
        self.teclear("Tab", "\t", 0x0001)
        self.assertEqual(self.app.foco, "tecla:=")

    def test_texto_largo_y_desplazamiento(self):
        self.escribir("123456789012+" * 7)
        final = self.visible()
        self.assertTrue(self.app.calculadora.pantalla.endswith(final))
        self.assertLess(len(final), len(self.app.calculadora.pantalla))
        x, y = self.app.origen
        evento = SimpleNamespace(
            delta=120, x=x + self.app.medida(200), y=y + self.app.medida(160)
        )
        for _ in range(50):
            self.app.al_rodar(evento)
        self.assertTrue(self.app.calculadora.pantalla.startswith(self.visible()))

    def test_redimensionar(self):
        self.escribir("42")
        for medida in ("270x419", "700x900"):
            self.raiz.geometry(medida)
            self.raiz.update()
            self.app.redibujar()
            self.assertEqual(self.visible(), "42")
            self.assertEqual(len(self.app.controles), 24)


if __name__ == "__main__":
    unittest.main()

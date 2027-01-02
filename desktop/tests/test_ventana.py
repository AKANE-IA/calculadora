import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace

from akane import dibujo, ventana
from akane.interfaz import ALTO, ANCHO, ESCALA_MINIMA, Aplicacion
from akane.preferencias import Preferencias
from akane.temas import TEMAS, alfa, rgb


class PruebasEstilos(unittest.TestCase):
    def test_estilo_sin_marco(self):
        original = (
            ventana.WS_CAPTION | ventana.WS_THICKFRAME | ventana.WS_MAXIMIZEBOX | 0x10000000
        )
        self.assertEqual(
            ventana.estilo_sin_marco(original),
            0x10000000 | ventana.WS_SYSMENU | ventana.WS_MINIMIZEBOX,
        )

    def test_estilo_de_aplicacion(self):
        original = ventana.WS_EX_TOOLWINDOW | ventana.WS_EX_TOPMOST | ventana.WS_EX_LAYERED
        self.assertEqual(
            ventana.estilo_de_aplicacion(original),
            ventana.WS_EX_LAYERED | ventana.WS_EX_APPWINDOW,
        )


class PruebasSilueta(unittest.TestCase):
    def test_transparencia_solo_fuera_de_la_tarjeta(self):
        clave = rgb(ventana.TRANSPARENTE)
        for tema, paleta in TEMAS.items():
            for escala in (0.6, 1.0, 1.25):
                for velada in (False, True):
                    with self.subTest(tema=tema, escala=escala, velada=velada):
                        ancho, alto = round(ANCHO * escala), round(ALTO * escala)
                        escena = dibujo.escena(ancho, alto, 0, 0, escala, paleta)
                        if velada:
                            escena = escena.velado(rgb(paleta.velo), alfa(paleta.velo))
                        dibujo.aislar(escena, 0, 0, escala, clave)
                        self.comprobar_filas(escena, bytes(clave))

    def comprobar_filas(self, escena, clave):
        ancho, alto = escena.ancho, escena.alto
        for fila in range(alto):
            inicio = fila * ancho * 3
            datos = escena.datos[inicio:inicio + ancho * 3]
            fuera = [datos[i:i + 3] == clave for i in range(0, ancho * 3, 3)]
            if False not in fuera:
                self.assertIn(fila, (0, alto - 1))
                continue
            primero = fuera.index(False)
            ultimo = ancho - fuera[::-1].index(False)
            self.assertNotIn(True, fuera[primero:ultimo])
        for x, y in ((0, 0), (ancho - 1, 0), (0, alto - 1), (ancho - 1, alto - 1)):
            i = (y * ancho + x) * 3
            self.assertEqual(escena.datos[i:i + 3], clave)
        medio = alto // 2 * ancho * 3
        self.assertNotEqual(escena.datos[medio:medio + 3], clave)


class PruebasVentana(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.preferencias = Preferencias(Path(carpeta.name) / "preferencias.json")
        try:
            self.raiz = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        self.errores = []
        self.raiz.report_callback_exception = lambda *datos: self.errores.append(datos)
        self.app = Aplicacion(self.raiz, preferencias=self.preferencias)
        self.addCleanup(self.app.cerrar_ventana)
        self.raiz.update()
        self.app.redibujar()
        self.raiz.update()

    def tearDown(self):
        self.assertEqual(self.errores, [])

    def esperar(self, condicion):
        limite = time.monotonic() + 3
        while time.monotonic() < limite:
            self.raiz.update()
            if condicion():
                return
            time.sleep(0.02)
        self.fail("La ventana no alcanzó el estado esperado")

    def centro(self, nombre):
        control = self.app.control(nombre)
        return control.x + control.ancho // 2, control.y + control.alto // 2

    def raton(self, tipo, x, y, dx=0, dy=0):
        self.app.lienzo.event_generate(
            tipo, x=x, y=y, rootx=500 + dx, rooty=500 + dy,
            state=0x100 if tipo == "<Motion>" else 0,
        )

    def arrastrar(self, x, y, dx, dy):
        self.raton("<ButtonPress-1>", x, y)
        self.raton("<Motion>", x, y, dx // 2, dy // 2)
        self.raton("<Motion>", x, y, dx, dy)
        self.raton("<ButtonRelease-1>", x, y, dx, dy)

    def punto(self, x, y):
        origen_x, origen_y = self.app.origen
        return origen_x + self.app.medida(x), origen_y + self.app.medida(y)

    def posicion(self):
        return self.raiz.winfo_x(), self.raiz.winfo_y()

    @unittest.skipUnless(ventana.WINDOWS, "Solo Windows")
    def test_estilos_reales(self):
        estilo, extendido = self.app.ventana.estilos()
        for marca in (ventana.WS_CAPTION, ventana.WS_THICKFRAME, ventana.WS_MAXIMIZEBOX):
            self.assertFalse(estilo & marca)
        for marca in (ventana.WS_SYSMENU, ventana.WS_MINIMIZEBOX):
            self.assertTrue(estilo & marca)
        for marca in (ventana.WS_EX_TOOLWINDOW, ventana.WS_EX_TOPMOST):
            self.assertFalse(extendido & marca)
        for marca in (ventana.WS_EX_APPWINDOW, ventana.WS_EX_LAYERED):
            self.assertTrue(extendido & marca)
        self.assertEqual(
            str(self.raiz.attributes("-transparentcolor")), ventana.TRANSPARENTE
        )
        self.assertEqual(float(self.raiz.attributes("-alpha")), 1.0)

    def test_mover_desde_la_cabecera(self):
        x, y = self.posicion()
        self.arrastrar(*self.punto(170, 20), 40, 24)
        self.esperar(lambda: self.posicion() == (x + 40, y + 24))
        self.assertIsNone(self.app.arrastre)

    def test_los_botones_no_mueven(self):
        posicion = self.posicion()
        self.arrastrar(*self.centro("tema"), 40, 24)
        self.arrastrar(*self.centro("tecla:5"), 40, 24)
        self.raiz.update()
        self.assertEqual(self.posicion(), posicion)
        self.assertEqual(self.app.tema, "oscuro")
        self.assertEqual(self.app.calculadora.pantalla, "5")

    def test_el_cuerpo_no_mueve(self):
        posicion = self.posicion()
        self.arrastrar(*self.punto(200, 150), 40, 24)
        self.raiz.update()
        self.assertEqual(self.posicion(), posicion)

    def test_ajustar_tamano(self):
        self.app.pulsar("7")
        ancho = self.raiz.winfo_width()
        self.arrastrar(*self.punto(366, 618), -60, -100)
        self.esperar(lambda: self.raiz.winfo_width() < ancho)
        self.app.redibujar()
        ancho, alto = self.raiz.winfo_width(), self.raiz.winfo_height()
        self.assertAlmostEqual(ancho / alto, ANCHO / ALTO, delta=0.01)
        self.assertEqual(self.app.lienzo.itemcget("valor", "text"), "7")
        self.arrastrar(*self.punto(366, 618), -3000, -3000)
        self.esperar(lambda: self.raiz.winfo_width() == round(ANCHO * ESCALA_MINIMA))

    @unittest.skipUnless(ventana.WINDOWS, "Solo Windows")
    def test_minimizar_y_restaurar(self):
        self.app.pulsar("8")
        for _ in range(2):
            x, y = self.centro("ventana:minimizar")
            self.raton("<ButtonPress-1>", x, y)
            self.raton("<ButtonRelease-1>", x, y)
            self.esperar(self.app.ventana.minimizada)
            self.app.ventana.restaurar()
            self.esperar(
                lambda: not self.app.ventana.minimizada() and self.raiz.winfo_viewable()
            )
            self.test_estilos_reales()
        self.app.redibujar()
        self.assertEqual(self.app.lienzo.itemcget("valor", "text"), "8")

    def test_cerrar_con_boton(self):
        x, y = self.centro("ventana:cerrar")
        self.raton("<ButtonPress-1>", x, y)
        control = self.app.presionado
        self.assertEqual(control.nombre, "ventana:cerrar")
        self.app.al_soltar(SimpleNamespace(widget=self.app.lienzo, x=x, y=y))
        self.assertTrue(self.app.cerrada)
        self.app.cerrar_ventana()

    def test_alt_f4(self):
        resultado = self.app.al_teclear(SimpleNamespace(keysym="F4", char="", state=0x20000))
        self.assertEqual(resultado, "break")
        self.assertTrue(self.app.cerrada)

    def test_f4_sin_alt_no_cierra(self):
        self.app.al_teclear(SimpleNamespace(keysym="F4", char="", state=0))
        self.assertFalse(self.app.cerrada)

    def test_teclado_llega_a_los_botones_de_ventana(self):
        for _ in range(4):
            self.app.al_teclear(SimpleNamespace(keysym="Tab", char="\t", state=0))
        self.assertEqual(self.app.foco, "ventana:cerrar")
        self.app.al_teclear(SimpleNamespace(keysym="Return", char="\r", state=0))
        self.assertTrue(self.app.cerrada)

    def test_controles_de_ventana_con_historial_abierto(self):
        self.app.abrir_historial()
        self.assertIsNotNone(self.app.control("ventana:cerrar"))
        self.assertIsNone(self.app.control("tecla:5"))
        x, y = self.posicion()
        self.arrastrar(*self.punto(170, 20), 30, 10)
        self.esperar(lambda: self.posicion() == (x + 30, y + 10))


if __name__ == "__main__":
    unittest.main()

import json
import re
import struct
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path
from unittest import mock

from akane.icono import RECURSOS, TAMANOS, icono_ico, icono_png
from akane.preferencias import Preferencias, ruta_predeterminada
from akane.temas import TEMAS, rgb

WEB = Path(__file__).resolve().parents[2] / "index.html"


def luminancia(color):
    canales = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in (valor / 255 for valor in rgb(color))
    ]
    return 0.2126 * canales[0] + 0.7152 * canales[1] + 0.0722 * canales[2]


def contraste(a, b):
    claro, oscuro = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (claro + 0.05) / (oscuro + 0.05)


class PruebasPreferencias(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.carpeta = Path(carpeta.name)
        self.ruta = self.carpeta / "sub" / "preferencias.json"

    def test_predeterminado(self):
        self.assertEqual(Preferencias(self.ruta).leer_tema(), "claro")

    def test_persistencia_solo_del_tema(self):
        self.assertTrue(Preferencias(self.ruta).guardar_tema("oscuro"))
        self.assertEqual(Preferencias(self.ruta).leer_tema(), "oscuro")
        self.assertEqual(json.loads(self.ruta.read_text("utf-8")), {"tema": "oscuro"})

    def test_archivo_danado(self):
        self.ruta.parent.mkdir()
        for contenido in (b"", b"{", b"[]", b'{"tema":1}', b'{"tema":[]}', b'{"tema":"x"}', b"\xff"):
            with self.subTest(contenido=contenido):
                self.ruta.write_bytes(contenido)
                self.assertEqual(Preferencias(self.ruta).leer_tema(), "claro")

    def test_sin_escritura(self):
        bloqueo = self.carpeta / "archivo"
        bloqueo.write_text("x")
        self.assertFalse(Preferencias(bloqueo / "p.json").guardar_tema("oscuro"))
        with mock.patch("pathlib.Path.write_text", side_effect=PermissionError):
            self.assertFalse(Preferencias(self.ruta).guardar_tema("oscuro"))

    def test_ruta_local(self):
        with mock.patch.dict("os.environ", {"LOCALAPPDATA": str(self.carpeta)}):
            self.assertEqual(ruta_predeterminada().parents[1], self.carpeta)


class PruebasTemas(unittest.TestCase):
    def test_colores_iguales_a_la_web(self):
        html = WEB.read_text(encoding="utf-8")
        for tema, selector in (("claro", ":root"), ("oscuro", ":root[data-tema=oscuro]")):
            with self.subTest(tema=tema):
                bloque = re.search(re.escape(selector) + r"\{([^}]*)\}", html)[1]
                colores = dict(re.findall(r"--([a-z-]+):(#[0-9a-f]+)", bloque))
                esperados = {
                    nombre.replace("_", "-"): color
                    for nombre, color in asdict(TEMAS[tema]).items()
                }
                self.assertEqual(colores, esperados)

    def test_contraste_oscuro(self):
        tema = TEMAS["oscuro"]
        for texto, fondo in (
            (tema.texto, tema.cuerpo), (tema.texto, tema.boton), (tema.texto, tema.op),
            (tema.texto, tema.ac), (tema.igual_texto, tema.igual),
            (tema.lcd_texto, tema.lcd), (tema.pie, tema.cuerpo),
        ):
            with self.subTest(texto=texto, fondo=fondo):
                self.assertGreaterEqual(contraste(texto, fondo), 4.5)

    def test_icono(self):
        datos = icono_ico()
        self.assertEqual(struct.unpack_from("<HHH", datos), (0, 1, len(TAMANOS)))
        self.assertEqual(TAMANOS, (16, 32, 48, 64, 96, 128))
        for indice, lado in enumerate(TAMANOS):
            with self.subTest(lado=lado):
                original = (RECURSOS / f"cat-{lado}.png").read_bytes()
                self.assertEqual(original[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(struct.unpack_from(">II", original, 16), (lado, lado))
                self.assertEqual(icono_png(lado), original)
                entrada = 6 + 16 * indice
                self.assertEqual(tuple(datos[entrada:entrada + 2]), (lado, lado))
                largo, posicion = struct.unpack_from("<II", datos, entrada + 8)
                self.assertEqual(datos[posicion:posicion + largo], original)
        self.assertEqual(posicion + largo, len(datos))

    def test_icono_no_disponible(self):
        with self.assertRaises(ValueError):
            icono_png(20)


if __name__ == "__main__":
    unittest.main()

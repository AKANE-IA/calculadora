import contextlib
import io
import re
import struct
import sys
import unittest
from pathlib import Path

from akane import VERSION
from akane.icono import icono_png

CARPETA = Path(__file__).resolve().parents[1] / "store"
sys.path.insert(0, str(CARPETA))

import recursos
import verificar


class PruebasTienda(unittest.TestCase):
    def comprobar(self, contenido):
        with contextlib.redirect_stdout(io.StringIO()):
            return verificar.comprobar_manifiesto(contenido)

    def test_manifiesto(self):
        logos = self.comprobar((CARPETA / "AppxManifest.xml").read_bytes())
        self.assertEqual(verificar.IDENTIDAD["Version"], f"{VERSION}.0")
        for logo in logos:
            base = logo.removeprefix("Assets\\").removesuffix(".png")
            ancho, alto = map(int, (re.findall(r"(\d+)x(\d+)", base) or [("50", "50")])[0])
            for escala in (1, 2):
                medidas = recursos.LOGOS[f"{base}.scale-{escala}00.png"]
                self.assertEqual(medidas[:2], (ancho * escala, alto * escala))

    def test_permiso_adicional_rechazado(self):
        contenido = (CARPETA / "AppxManifest.xml").read_text(encoding="utf-8")
        ampliado = contenido.replace(
            "</Capabilities>", '<Capability Name="internetClient" /></Capabilities>'
        )
        with self.assertRaises(SystemExit):
            self.comprobar(ampliado)

    def test_logos(self):
        for medidas in ((16, 16, 16), (24, 24, 24), (71, 71, 32), (310, 150, 64)):
            with self.subTest(medidas=medidas):
                datos = recursos.logo(*medidas)
                self.assertEqual(struct.unpack(">II", datos[16:24]), medidas[:2])
                self.assertEqual(len(recursos.decodificar(datos)[2]), medidas[0] * medidas[1] * 4)
        self.assertEqual(recursos.logo(48, 48, 48), icono_png(48))

    def test_relleno_conserva_el_gato(self):
        ancho, _, pixeles = recursos.decodificar(recursos.logo(44, 44, 32))
        original = recursos.decodificar(icono_png(32))[2]
        for fila in range(32):
            inicio = ((fila + 6) * ancho + 6) * 4
            self.assertEqual(pixeles[inicio:inicio + 128], original[fila * 128:(fila + 1) * 128])
        self.assertEqual(pixeles[:4], b"\0\0\0\0")


if __name__ == "__main__":
    unittest.main()

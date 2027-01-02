import tempfile
import unittest
import zipfile
from pathlib import Path

import licencias


class PruebasLicencias(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.base = Path(carpeta.name) / "base"
        (self.base / "tcl").mkdir(parents=True)
        (self.base / "LICENSE.txt").write_bytes(b"python\r\n")
        self.comprimir("libtcl9.0.5.zip", "tcl_library/license.terms", b"tcl\n")

    def comprimir(self, archivo, entrada, contenido):
        with zipfile.ZipFile(self.base / "tcl" / archivo, "w") as comprimido:
            comprimido.writestr(entrada, contenido)

    def test_copias_exactas(self):
        self.comprimir("libtk9.0.5.zip", "tk_library/license.terms", b"tk\r\n")
        destino = self.base.parent / "third-party-licenses"
        destino.mkdir()
        (destino / "antigua.txt").write_text("x")
        licencias.escribir(destino, licencias.reunir(self.base, b"pyinstaller\n"))
        self.assertEqual(
            {archivo.name: archivo.read_bytes() for archivo in destino.iterdir()},
            {
                "Python-LICENSE.txt": b"python\r\n",
                "Tcl-license.terms": b"tcl\n",
                "Tk-license.terms": b"tk\r\n",
                "PyInstaller-COPYING.txt": b"pyinstaller\n",
            },
        )

    def test_licencia_ausente(self):
        with self.assertRaises(FileNotFoundError):
            licencias.reunir(self.base, b"")


if __name__ == "__main__":
    unittest.main()

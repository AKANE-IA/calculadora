import re
import unittest
from pathlib import Path

from akane import VERSION

CARPETA = Path(__file__).resolve().parents[1] / "installer"


def leer(nombre):
    return (CARPETA / nombre).read_text(encoding="utf-8-sig")


class PruebasInstalador(unittest.TestCase):
    def setUp(self):
        self.guion = leer("akane.iss")
        bloque = self.guion.split("[Setup]")[1].split("[Languages]")[0]
        self.ajustes = dict(
            linea.split("=", 1) for linea in bloque.splitlines() if "=" in linea
        )

    def seccion(self, nombre):
        return re.search(rf"^\[{nombre}\]\n(.*?)(?=^\[|\Z)", self.guion, re.M | re.S)[1]

    def test_version(self):
        self.assertRegex(VERSION, r"^\d+\.\d+\.\d+$")
        self.assertEqual(self.ajustes["AppVersion"], "{#AppVersion}")

    def test_por_usuario_sin_administrador(self):
        self.assertEqual(self.ajustes["PrivilegesRequired"], "lowest")
        self.assertNotIn("PrivilegesRequiredOverridesAllowed", self.ajustes)
        self.assertEqual(
            self.ajustes["DefaultDirName"], r"{localappdata}\Programs\{#AppName}"
        )
        for prohibido in ("{autopf}", "{commonpf", "{commonprograms}", "HKLM", "runascurrentuser"):
            self.assertNotIn(prohibido, self.guion)

    def test_identidades_separadas(self):
        guias = re.findall(r'#define AppGuid "([^"]+)"', self.guion)
        self.assertEqual(len(set(guias)), 2)
        prueba = leer("test-installer.ps1")
        for guia in guias:
            self.assertRegex(guia, r"^[0-9A-F]{8}(-[0-9A-F]{4}){3}-[0-9A-F]{12}$")
            self.assertIn("{" + guia + "}_is1", prueba)

    def test_sin_registro_asociaciones_ni_preferencias(self):
        for prohibido in (
            "[Registry]", "[UninstallDelete]", "[InstallDelete]", "ChangesAssociations",
            "preferencias", "DelTree", "http://",
        ):
            self.assertNotIn(prohibido, self.guion)

    def test_archivos_y_avisos(self):
        archivos = self.seccion("Files")
        for origen in (
            r"{#SourceDir}\{#ExeName}", r"{#SourceDir}\LICENSE.txt",
            r"{#SourceDir}\third-party-licenses\*", r"{#CompilerPath}\license.txt",
        ):
            self.assertIn(f'Source: "{origen}"', archivos)
        self.assertEqual(self.ajustes["LicenseFile"], r"{#SourceDir}\LICENSE.txt")

    def test_acceso_e_icono(self):
        self.assertIn(r'Name: "{userprograms}\{#AppName}"', self.seccion("Icons"))
        self.assertEqual(self.ajustes["SetupIconFile"], "{#IconFile}")
        self.assertEqual(self.ajustes["UninstallDisplayIcon"], r"{app}\{#ExeName}")

    def test_compilador_verificado(self):
        preparar = leer("prepare-inno.ps1")
        self.assertRegex(preparar, r'\$Expected = "[0-9a-f]{64}"')
        self.assertIn("https://github.com/jrsoftware/issrc/releases/download/", preparar)
        self.assertLess(preparar.index("$Actual -ne $Expected"), preparar.index("Start-Process"))
        self.assertLess(preparar.index("Get-AuthenticodeSignature"), preparar.index("Start-Process"))


if __name__ == "__main__":
    unittest.main()

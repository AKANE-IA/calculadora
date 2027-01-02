import shutil
import sys
import zipfile
from importlib import metadata
from pathlib import Path


def leer_de_zip(carpeta, patron, entrada):
    for archivo in sorted(carpeta.glob(patron)):
        with zipfile.ZipFile(archivo) as comprimido:
            if entrada in comprimido.namelist():
                return comprimido.read(entrada)
    raise FileNotFoundError(f"{entrada} not found in {carpeta / patron}")


def licencia_pyinstaller():
    distribucion = metadata.distribution("pyinstaller")
    for archivo in distribucion.files or ():
        if archivo.as_posix().endswith(".dist-info/licenses/COPYING.txt"):
            return Path(distribucion.locate_file(archivo)).read_bytes()
    raise FileNotFoundError("PyInstaller COPYING.txt not found")


def reunir(base, pyinstaller):
    base = Path(base)
    return {
        "Python-LICENSE.txt": (base / "LICENSE.txt").read_bytes(),
        "Tcl-license.terms": leer_de_zip(
            base / "tcl", "libtcl*.zip", "tcl_library/license.terms"
        ),
        "Tk-license.terms": leer_de_zip(
            base / "tcl", "libtk*.zip", "tk_library/license.terms"
        ),
        "PyInstaller-COPYING.txt": pyinstaller,
    }


def escribir(destino, licencias):
    destino = Path(destino)
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    for nombre, contenido in licencias.items():
        (destino / nombre).write_bytes(contenido)


if __name__ == "__main__":
    escribir(sys.argv[1], reunir(sys.base_prefix, licencia_pyinstaller()))

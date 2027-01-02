import base64
import hashlib
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

BASE = "{http://schemas.microsoft.com/appx/manifest/foundation/windows10}"
UAP = "{http://schemas.microsoft.com/appx/manifest/uap/windows10}"
MAPA = "{http://schemas.microsoft.com/appx/2010/blockmap}"
RESTRINGIDA = (
    "{http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities}"
)
IDENTIDAD = {
    "Name": "Miquiliztli.AKANECalculator",
    "Publisher": "CN=FB18E053-0581-42F0-9C85-EF0ACBCCC7C9",
    "Version": "1.1.0.0",
    "ProcessorArchitecture": "x64",
}
FAMILIA = "Miquiliztli.AKANECalculator_gppebxxgrkh9t"
EJECUTABLE = "AKANE-Calculadora.exe"
AVISOS = (
    "LICENSE.txt",
    "third-party-licenses/Python-LICENSE.txt",
    "third-party-licenses/Tcl-license.terms",
    "third-party-licenses/Tk-license.terms",
    "third-party-licenses/PyInstaller-COPYING.txt",
)
GENERADOS = {"AppxManifest.xml", "AppxBlockMap.xml", "[Content_Types].xml", "resources.pri"}


def familia(nombre, editor):
    resumen = hashlib.sha256(editor.encode("utf-16le")).digest()[:8]
    valor = int.from_bytes(resumen, "big") << 1
    letras = "0123456789abcdefghjkmnpqrstvwxyz"
    return f"{nombre}_" + "".join(letras[valor >> 60 - 5 * i & 31] for i in range(13))


def exigir(condicion, mensaje):
    if not condicion:
        raise SystemExit(f"FAILED: {mensaje}")
    print(f"ok  {mensaje}")


def comprobar_manifiesto(contenido):
    raiz = ET.fromstring(contenido)
    identidad = raiz.find(f"{BASE}Identity").attrib
    exigir(identidad == IDENTIDAD, "identity, publisher, version and architecture")
    exigir(
        familia(identidad["Name"], identidad["Publisher"]) == FAMILIA,
        "package family name matches Partner Center",
    )
    exigir(
        raiz.findtext(f"{BASE}Properties/{BASE}PublisherDisplayName") == "Miquiliztli",
        "publisher display name",
    )
    permisos = [(p.tag, p.get("Name")) for p in raiz.find(f"{BASE}Capabilities")]
    exigir(
        permisos == [(f"{RESTRINGIDA}Capability", "runFullTrust")],
        "runFullTrust is the only capability",
    )
    aplicaciones = raiz.findall(f"{BASE}Applications/{BASE}Application")
    exigir(
        len(aplicaciones) == 1
        and aplicaciones[0].get("Executable") == EJECUTABLE
        and aplicaciones[0].get("EntryPoint") == "Windows.FullTrustApplication",
        "single full trust desktop application",
    )
    exigir(raiz.find(f".//{BASE}Extensions") is None, "no extensions")
    visual = aplicaciones[0].find(f"{UAP}VisualElements")
    atributos = {**visual.attrib, **visual.find(f"{UAP}DefaultTile").attrib}
    logos = {valor for clave, valor in atributos.items() if clave.endswith("Logo")}
    return logos | {raiz.findtext(f"{BASE}Properties/{BASE}Logo")}


def comprobar_bloques(paquete):
    mapa = ET.fromstring(paquete.read("AppxBlockMap.xml"))
    for archivo in mapa.findall(f"{MAPA}File"):
        datos = paquete.read(archivo.get("Name").replace("\\", "/"))
        bloques = [
            base64.b64encode(hashlib.sha256(datos[i:i + 65536]).digest()).decode()
            for i in range(0, len(datos), 65536)
        ]
        if bloques != [b.get("Hash") for b in archivo.findall(f"{MAPA}Block")]:
            return False
    return True


def principal(ruta, dist, desempaquetado):
    dist, desempaquetado = Path(dist), Path(desempaquetado)
    with zipfile.ZipFile(ruta) as paquete:
        exigir(paquete.testzip() is None, "ZIP integrity")
        nombres = set(paquete.namelist())
        logos = comprobar_manifiesto(paquete.read("AppxManifest.xml"))
        exigir(comprobar_bloques(paquete), "block map hashes")
        exe = paquete.read(EJECUTABLE)
        resumen = hashlib.sha256(exe).hexdigest()
        exigir(exe == (dist / EJECUTABLE).read_bytes(), "EXE is identical to dist")
        exigir(
            f"{resumen}  {EJECUTABLE}" in (dist / "SHA256SUMS.txt").read_text().splitlines(),
            "EXE matches SHA256SUMS.txt",
        )
        cabecera = struct.unpack_from("<I", exe, 0x3C)[0]
        exigir(
            exe[cabecera:cabecera + 6] == b"PE\0\0\x64\x86", "EXE architecture is x64"
        )
        for aviso in AVISOS:
            exigir(paquete.read(aviso) == (dist / aviso).read_bytes(), f"{aviso} is exact")
        recursos = {n for n in nombres if n.startswith("Assets/")}
        for logo in sorted(logos):
            base = logo.replace("\\", "/").removesuffix(".png")
            exigir(
                {f"{base}.scale-100.png", f"{base}.scale-200.png"} <= recursos,
                f"{base} has 100% and 200% assets",
            )
        exigir(
            nombres == recursos | GENERADOS | {EJECUTABLE, *AVISOS},
            "no unexpected files and no signature",
        )
        iguales = all(
            (desempaquetado / n).read_bytes() == paquete.read(n)
            for n in nombres - {"[Content_Types].xml"}
        )
        exigir(iguales, "MakeAppx unpack output matches")
    print(f"EXE SHA-256   {resumen}")
    print(f"MSIX SHA-256  {hashlib.sha256(Path(ruta).read_bytes()).hexdigest()}")


if __name__ == "__main__":
    principal(*sys.argv[1:])

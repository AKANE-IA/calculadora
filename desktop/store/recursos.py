import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from akane.dibujo import codificar_png
from akane.icono import TAMANOS, icono_png

LOGOS = {
    "StoreLogo.scale-100.png": (50, 50, 48),
    "StoreLogo.scale-200.png": (100, 100, 96),
    "Square44x44Logo.scale-100.png": (44, 44, 32),
    "Square44x44Logo.scale-200.png": (88, 88, 64),
    "Square71x71Logo.scale-100.png": (71, 71, 32),
    "Square71x71Logo.scale-200.png": (142, 142, 64),
    "Square150x150Logo.scale-100.png": (150, 150, 64),
    "Square150x150Logo.scale-200.png": (300, 300, 128),
    "Wide310x150Logo.scale-100.png": (310, 150, 64),
    "Wide310x150Logo.scale-200.png": (620, 300, 128),
}
for _lado in (16, 24, 32, 48, 64, 96, 256):
    for _forma in ("", "_altform-unplated", "_altform-lightunplated"):
        LOGOS[f"Square44x44Logo.targetsize-{_lado}{_forma}.png"] = (_lado, _lado, _lado)


def decodificar(datos):
    ancho, alto, bits, tipo, _, _, entrelazado = struct.unpack(">IIBBBBB", datos[16:29])
    if (bits, tipo, entrelazado) != (8, 6, 0):
        raise ValueError("Formato PNG no admitido")
    posicion, comprimido = 8, b""
    while posicion < len(datos):
        largo = struct.unpack_from(">I", datos, posicion)[0]
        if datos[posicion + 4:posicion + 8] == b"IDAT":
            comprimido += datos[posicion + 8:posicion + 8 + largo]
        posicion += largo + 12
    crudo, paso = zlib.decompress(comprimido), ancho * 4
    salida, previa = bytearray(), bytearray(paso)
    for y in range(alto):
        inicio = y * (paso + 1)
        filtro, fila = crudo[inicio], bytearray(crudo[inicio + 1:inicio + 1 + paso])
        for i in range(paso):
            a = fila[i - 4] if i >= 4 else 0
            b = previa[i]
            c = previa[i - 4] if i >= 4 else 0
            if filtro == 1:
                fila[i] = (fila[i] + a) & 255
            elif filtro == 2:
                fila[i] = (fila[i] + b) & 255
            elif filtro == 3:
                fila[i] = (fila[i] + (a + b) // 2) & 255
            elif filtro == 4:
                p = a + b - c
                cercano = min((a, b, c), key=lambda v: abs(p - v))
                fila[i] = (fila[i] + cercano) & 255
        salida += fila
        previa = fila
    return ancho, alto, salida


def _pesos(origen, destino):
    razon = origen / destino
    soporte = max(1.0, razon)
    filas = []
    for i in range(destino):
        centro = (i + 0.5) * razon - 0.5
        crudos = {}
        for j in range(int(centro - soporte), int(centro + soporte) + 2):
            peso = 1 - abs(j - centro) / soporte
            if peso > 0:
                indice = min(origen - 1, max(0, j))
                crudos[indice] = crudos.get(indice, 0) + peso
        suma = sum(crudos.values())
        filas.append([(j, peso / suma) for j, peso in crudos.items()])
    return filas


def escalar(lado, pixeles, destino):
    premultiplicado = [
        [
            (*(pixeles[i + k] * pixeles[i + 3] / 255 for k in range(3)), pixeles[i + 3])
            for i in range(y * lado * 4, (y + 1) * lado * 4, 4)
        ]
        for y in range(lado)
    ]
    pesos = _pesos(lado, destino)
    filas = [
        [tuple(sum(fila[j][k] * p for j, p in peso) for k in range(4)) for peso in pesos]
        for fila in premultiplicado
    ]
    salida = bytearray()
    for peso in pesos:
        for x in range(destino):
            *color, alfa = (sum(filas[j][x][k] * p for j, p in peso) for k in range(4))
            if alfa > 0:
                salida += bytes(min(255, round(c * 255 / alfa)) for c in color)
            else:
                salida += b"\0\0\0"
            salida.append(min(255, round(alfa)))
    return salida


def gato(lado):
    if lado in TAMANOS:
        return decodificar(icono_png(lado))[2]
    origen = next((n for n in TAMANOS if n >= lado), TAMANOS[-1])
    return escalar(origen, decodificar(icono_png(origen))[2], lado)


def logo(ancho, alto, lado):
    if ancho == alto == lado and lado in TAMANOS:
        return icono_png(lado)
    pixeles, lienzo = gato(lado), bytearray(ancho * alto * 4)
    x, y = (ancho - lado) // 2, (alto - lado) // 2
    for fila in range(lado):
        inicio = ((y + fila) * ancho + x) * 4
        lienzo[inicio:inicio + lado * 4] = pixeles[fila * lado * 4:(fila + 1) * lado * 4]
    return codificar_png(ancho, alto, bytes(lienzo), 4)


def escribir(carpeta):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre, medidas in LOGOS.items():
        (carpeta / nombre).write_bytes(logo(*medidas))


if __name__ == "__main__":
    escribir(sys.argv[1])
    Path(sys.argv[2]).write_bytes(logo(300, 300, 256))

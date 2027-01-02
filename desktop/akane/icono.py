import struct
import sys
from pathlib import Path

RECURSOS = Path(__file__).resolve().parent / "assets"
TAMANOS = (16, 32, 48, 64, 96, 128)


def icono_png(lado):
    if lado not in TAMANOS:
        raise ValueError("Tamaño de icono no disponible")
    return (RECURSOS / f"cat-{lado}.png").read_bytes()


def icono_ico():
    imagenes = [icono_png(lado) for lado in TAMANOS]
    posicion = 6 + 16 * len(imagenes)
    directorio = bytearray(struct.pack("<HHH", 0, 1, len(imagenes)))
    for lado, imagen in zip(TAMANOS, imagenes):
        directorio += struct.pack(
            "<BBBBHHII", lado, lado, 0, 0, 1, 32, len(imagen), posicion
        )
        posicion += len(imagen)
    return bytes(directorio) + b"".join(imagenes)


if __name__ == "__main__":
    destino = Path(sys.argv[1])
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(icono_ico())

import struct
import zlib
from math import ceil, cos, erf, floor, hypot, radians, sin, sqrt

from .temas import alfa, mezclar, rgb

ANCHO_CUERPO = 390
ALTO_CUERPO = 638
RADIO_CUERPO = 34
CANTO = 9
MARGEN_FOCO = 6
MARGEN_MARCO = 2
MARGEN = 28
PANTALLA = (28, 81, 362, 202)
GATO = (
    (4, 1, 6, 6),
    (4, 3, 8, 6),
    (16, 1, 18, 6),
    (14, 3, 18, 6),
    (2, 5, 20, 14),
    (5, 13, 17, 16),
)
OJOS = ((6, 8, 8, 10), (14, 8, 16, 10), (10, 11, 12, 12))
MEJILLAS = ((4, 11, 7, 12), (15, 11, 18, 12))


def limitar(valor):
    return 0.0 if valor <= 0 else 1.0 if valor >= 1 else valor


def normal(valor):
    return 0.5 * (1 + erf(valor / sqrt(2)))


class Lienzo:
    def __init__(self, ancho, alto, color):
        self.ancho = ancho
        self.alto = alto
        self.datos = bytearray(bytes(color) * (ancho * alto))

    def punto(self, x, y, color, cantidad=1.0):
        if cantidad <= 0 or not (0 <= x < self.ancho and 0 <= y < self.alto):
            return
        i = (y * self.ancho + x) * 3
        if cantidad >= 1:
            self.datos[i:i + 3] = bytes(color)
        else:
            self.datos[i:i + 3] = bytes(mezclar(self.datos[i:i + 3], color, cantidad))

    def tramo(self, x0, x1, y, color, cantidad=1.0):
        x0, x1 = max(0, x0), min(self.ancho, x1)
        if x0 >= x1 or not 0 <= y < self.alto:
            return
        if cantidad >= 1:
            i = (y * self.ancho + x0) * 3
            self.datos[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)
        else:
            for x in range(x0, x1):
                self.punto(x, y, color, cantidad)

    def rectangulo(self, x0, y0, x1, y1, color):
        for y in range(floor(y0), ceil(y1)):
            vertical = min(y + 1, y1) - max(y, y0)
            for x in range(floor(x0), ceil(x1)):
                self.punto(x, y, color, vertical * (min(x + 1, x1) - max(x, x0)))

    def redondeado(self, x0, y0, x1, y1, radio, color):
        for y in range(max(0, floor(y0) - 1), min(self.alto, ceil(y1) + 1)):
            tono = color(y) if callable(color) else color
            centro = y + 0.5
            dy = max(y0 + radio - centro, centro - (y1 - radio), 0)
            cubierto = limitar(radio + 0.5 - dy)
            if not cubierto:
                continue
            if dy > 0:
                izquierda, derecha = ceil(x0 + radio), floor(x1 - radio)
            else:
                izquierda, derecha = ceil(x0) + 1, floor(x1) - 1
            derecha = max(izquierda, derecha)
            for columnas in (
                range(floor(x0) - 1, izquierda),
                range(derecha, ceil(x1) + 1),
            ):
                for x in columnas:
                    dx = max(x0 + radio - x - 0.5, x + 0.5 - (x1 - radio), 0)
                    self.punto(x, y, tono, limitar(radio + 0.5 - hypot(dx, dy)))
            self.tramo(izquierda, derecha, y, tono, cubierto)

    def anillo(self, x0, y0, x1, y1, radio, grosor, color):
        for y in range(max(0, floor(y0)), min(self.alto, ceil(y1))):
            dy = max(y0 + radio - y - 0.5, y + 0.5 - (y1 - radio), 0)
            for x in range(max(0, floor(x0)), min(self.ancho, ceil(x1))):
                dx = max(x0 + radio - x - 0.5, x + 0.5 - (x1 - radio), 0)
                distancia = hypot(dx, dy) - radio
                self.punto(
                    x, y, color,
                    limitar(0.5 - distancia) * limitar(0.5 + distancia + grosor),
                )

    def velado(self, color, cantidad):
        copia = Lienzo(0, 0, (0, 0, 0))
        copia.ancho, copia.alto = self.ancho, self.alto
        copia.datos = bytearray(len(self.datos))
        for canal in range(3):
            tabla = bytes(
                round(valor + (color[canal] - valor) * cantidad) for valor in range(256)
            )
            copia.datos[canal::3] = self.datos[canal::3].translate(tabla)
        return copia

    def png(self, mascara=None):
        if mascara is None:
            return codificar_png(self.ancho, self.alto, self.datos, 3)
        return codificar_png(self.ancho, self.alto, self.rgba(mascara), 4)

    def rgba(self, mascara):
        datos = bytearray(self.ancho * self.alto * 4)
        for canal in range(3):
            datos[canal::4] = self.datos[canal::3]
        datos[3::4] = mascara.datos[0::3]
        return datos


def codificar_png(ancho, alto, datos, canales):
    def bloque(tipo, contenido):
        suma = zlib.crc32(tipo + contenido)
        return struct.pack(">I", len(contenido)) + tipo + contenido + struct.pack(">I", suma)

    paso = ancho * canales
    filas = b"".join(b"\0" + datos[i:i + paso] for i in range(0, paso * alto, paso))
    cabecera = struct.pack(">IIBBBBB", ancho, alto, 8, 2 if canales == 3 else 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + bloque(b"IHDR", cabecera)
        + bloque(b"IDAT", zlib.compress(filas, 1))
        + bloque(b"IEND", b"")
    )


def dibujar_gato(lienzo, x, y, unidad, paleta, nitido=True):
    ajustar = round if nitido else float
    for figuras, color in (
        (GATO, paleta.lcd_texto),
        (OJOS, paleta.lcd),
        (MEJILLAS, paleta.mejilla),
    ):
        for x0, y0, x1, y1 in figuras:
            lienzo.rectangulo(
                ajustar(x + x0 * unidad),
                ajustar(y + y0 * unidad),
                ajustar(x + x1 * unidad),
                ajustar(y + y1 * unidad),
                rgb(color),
            )


def _extremos(fila, x, y, escala):
    ancho, radio = ANCHO_CUERPO * escala, RADIO_CUERPO * escala
    centro = fila + 0.5
    entrantes = []
    for desplazamiento in (0, CANTO * escala):
        arriba = y + desplazamiento
        abajo = arriba + ALTO_CUERPO * escala
        if arriba <= centro <= abajo:
            dy = max(arriba + radio - centro, centro - (abajo - radio), 0)
            entrantes.append(radio - sqrt(max(0, radio * radio - dy * dy)))
    if not entrantes:
        return None
    entrante = min(entrantes)
    return ceil(x + entrante - 0.5), floor(x + ancho - entrante - 0.5) + 1


def aislar(lienzo, x, y, escala, color):
    for fila in range(lienzo.alto):
        extremos = _extremos(fila, x, y, escala)
        izquierda, derecha = extremos or (lienzo.ancho, lienzo.ancho)
        lienzo.tramo(0, izquierda, fila, color)
        lienzo.tramo(derecha, lienzo.ancho, fila, color)


def _pantalla(lienzo, x, y, escala, paleta):
    x0, y0, x1, y1 = (
        origen + round(valor * escala)
        for origen, valor in zip((x, y, x, y), PANTALLA)
    )
    grosor = max(1, round(6 * escala))
    lienzo.redondeado(x0, y0, x1, y1, 18 * escala, rgb(paleta.lcd_borde))
    x0, y0, x1, y1 = x0 + grosor, y0 + grosor, x1 - grosor, y1 - grosor
    alto = (y1 - y0) / escala
    fondo = rgb(paleta.lcd)
    linea = mezclar(fondo, rgb(paleta.lcd_linea), alfa(paleta.lcd_linea))
    sombra, fuerza = rgb(paleta.lcd_sombra), alfa(paleta.lcd_sombra)

    def tono(fila):
        relativo = (fila + 0.5 - y0) / escala
        base = linea if relativo % 3 < 1 else fondo
        luz = normal((relativo - 4) / 3) * normal((alto + 4 - relativo) / 3)
        return mezclar(base, sombra, fuerza * (1 - luz))

    lienzo.redondeado(x0, y0, x1, y1, max(1, 12 * escala), tono)
    for distancia in range(ceil(8 * escala)):
        cantidad = fuerza * (1 - normal((distancia + 0.5) / (3 * escala)))
        for fila in range(y0, y1):
            lienzo.punto(x0 + distancia, fila, sombra, cantidad)
            lienzo.punto(x1 - 1 - distancia, fila, sombra, cantidad)
    dibujar_gato(lienzo, x + 46 * escala, y + 97 * escala, 1.75 * escala, paleta)


def _rayas(lienzo, x, y, escala, paleta):
    ancho, alto = 70, 12
    x0, y0 = x + round(292 * escala), y + round(596.5 * escala)
    seno, coseno = sin(radians(115)), -cos(radians(115))
    inicio = (ancho * seno + alto * coseno) / 2
    for fila in range(round(alto * escala)):
        for columna in range(round(ancho * escala)):
            posicion = (
                ((columna + 0.5) / escala - ancho / 2) * seno
                + ((fila + 0.5) / escala - alto / 2) * coseno
                + inicio
            ) % 8
            distancia = min(posicion - 5, 8 - posicion) if posicion >= 5 else -min(posicion, 5 - posicion)
            lienzo.punto(
                x0 + columna, y0 + fila, rgb(paleta.rayas),
                limitar(0.5 + distancia * escala),
            )


def _agarre(lienzo, x, y, escala, paleta):
    lado = 2.5 * escala
    for columna, fila in ((2, 0), (1, 1), (2, 1), (0, 2), (1, 2), (2, 2)):
        izquierda = x + (361 + 5 * columna) * escala
        arriba = y + (613 + 5 * fila) * escala
        lienzo.rectangulo(
            izquierda, arriba, izquierda + lado, arriba + lado, rgb(paleta.rayas)
        )


def _cuerpo(lienzo, x, y, alto, escala, paleta):
    ancho, alto, radio = ANCHO_CUERPO * escala, alto * escala, RADIO_CUERPO * escala
    grosor = max(1, round(2 * escala))
    for desplazamiento, color in (
        (CANTO * escala, paleta.canto_borde),
        (7 * escala, paleta.canto),
        (0, paleta.contorno),
    ):
        lienzo.redondeado(
            x, y + desplazamiento, x + ancho, y + alto + desplazamiento, radio, rgb(color)
        )
    lienzo.redondeado(
        x + grosor, y + grosor, x + ancho - grosor, y + alto - grosor,
        radio - grosor, rgb(paleta.cuerpo),
    )


def escena(ancho, alto, x, y, escala, paleta):
    lienzo = Lienzo(ancho, alto, rgb(paleta.canto_borde))
    _cuerpo(lienzo, x, y, ALTO_CUERPO, escala, paleta)
    _pantalla(lienzo, x, y, escala, paleta)
    _rayas(lienzo, x, y, escala, paleta)
    _agarre(lienzo, x, y, escala, paleta)
    return lienzo


def ventana_modal(alto, escala, paleta):
    ancho_total = floor(ANCHO_CUERPO * escala + 0.5)
    alto_total = ceil((alto + CANTO) * escala)
    lienzo = Lienzo(ancho_total, alto_total, rgb(paleta.canto_borde))
    _cuerpo(lienzo, 0, 0, alto, escala, paleta)
    mascara = Lienzo(ancho_total, alto_total, (0, 0, 0))
    for desplazamiento in (0, CANTO * escala):
        mascara.redondeado(
            0, desplazamiento, ANCHO_CUERPO * escala, alto * escala + desplazamiento,
            RADIO_CUERPO * escala, (255, 255, 255),
        )
    return lienzo.png(mascara)


def boton_marco(ancho, alto, radio, escala, paleta, tipo, estado, foco):
    margen = round(MARGEN_MARCO * escala)
    lienzo = Lienzo(ancho + 2 * margen, alto + 2 * margen, rgb(paleta.cuerpo))
    if estado != "normal":
        cara = rgb(paleta.igual if tipo == "salir" else paleta.boton_sombra)
        if estado == "presionado":
            cara = mezclar(cara, rgb(paleta.cuerpo), 0.3)
        lienzo.redondeado(
            margen, margen, margen + ancho, margen + alto, max(1, radio * escala), cara
        )
    if foco:
        lienzo.anillo(
            0, 0, lienzo.ancho, lienzo.alto,
            max(1, radio * escala + margen), max(1, margen), rgb(paleta.foco),
        )
    return lienzo.png()


def boton(ancho, alto, radio, escala, paleta, tipo, estado, foco):
    if tipo in ("marco", "salir"):
        return boton_marco(ancho, alto, radio, escala, paleta, tipo, estado, foco)
    brillo = 0.95 if estado != "normal" else 1

    def tinte(color):
        return tuple(round(c * brillo) for c in rgb(color))

    cara, sombra = {
        "op": (paleta.op, paleta.op_sombra),
        "ac": (paleta.ac, paleta.ac_sombra),
        "igual": (paleta.igual, paleta.igual_sombra),
    }.get(tipo, (paleta.boton, paleta.boton_sombra))
    margen = round(MARGEN_FOCO * escala)
    lienzo = Lienzo(ancho + 2 * margen, alto + 2 * margen, rgb(paleta.cuerpo))
    grosor = max(1, int(1.5 * escala))
    radio = min(radio * escala, ancho / 2, alto / 2)
    x0, x1 = margen, margen + ancho
    bajada = round(4 * escala) if estado == "presionado" else 0
    if bajada:
        capas = ((bajada + escala, paleta.boton_base),)
    elif tipo == "plano":
        capas = ()
    else:
        capas = ((5 * escala, paleta.boton_base), (4 * escala, sombra))
    for desplazamiento, color in capas + ((bajada, paleta.borde),):
        lienzo.redondeado(
            x0, margen + desplazamiento, x1, margen + alto + desplazamiento,
            radio, tinte(color),
        )
    lienzo.redondeado(
        x0 + grosor, margen + bajada + grosor,
        x1 - grosor, margen + alto + bajada - grosor,
        max(1, radio - grosor), tinte(cara),
    )
    if foco:
        lienzo.anillo(
            0, 0, lienzo.ancho, lienzo.alto,
            radio + margen, max(1, 3 * escala), rgb(paleta.foco),
        )
    return lienzo.png()

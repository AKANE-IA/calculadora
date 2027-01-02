from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Paleta:
    pagina: str
    punto: str
    texto: str
    cuerpo: str
    contorno: str
    canto: str
    canto_borde: str
    sombra: str
    boton: str
    borde: str
    boton_sombra: str
    boton_base: str
    op: str
    op_sombra: str
    ac: str
    ac_sombra: str
    igual: str
    igual_sombra: str
    igual_texto: str
    lcd_borde: str
    lcd: str
    lcd_texto: str
    lcd_linea: str
    lcd_sombra: str
    mejilla: str
    flor: str
    pie: str
    rayas: str
    foco: str
    velo: str


TEMAS = {
    "claro": Paleta(
        pagina="#eee9e0",
        punto="#c4b9ac80",
        texto="#343841",
        cuerpo="#fffaf0",
        contorno="#44454b",
        canto="#d7cfbf",
        canto_borde="#45444a",
        sombra="#47382633",
        boton="#fffefa",
        borde="#555355",
        boton_sombra="#cec8bd",
        boton_base="#474549",
        op="#bcdad5",
        op_sombra="#88afa9",
        ac="#ffd4c4",
        ac_sombra="#db9985",
        igual="#ed6857",
        igual_sombra="#b5473f",
        igual_texto="#291e22",
        lcd_borde="#363b40",
        lcd="#c6d7ad",
        lcd_texto="#253e34",
        lcd_linea="#63835712",
        lcd_sombra="#40542a40",
        mejilla="#ea9272",
        flor="#e0564f",
        pie="#77726c",
        rayas="#aaa499",
        foco="#247288",
        velo="#27263066",
    ),
    "oscuro": Paleta(
        pagina="#17181b",
        punto="#4a4c5480",
        texto="#ece8df",
        cuerpo="#24262b",
        contorno="#565962",
        canto="#15161a",
        canto_borde="#4a4d55",
        sombra="#00000080",
        boton="#34373e",
        borde="#62656e",
        boton_sombra="#1b1d21",
        boton_base="#555861",
        op="#2f504c",
        op_sombra="#1a322f",
        ac="#6b3d33",
        ac_sombra="#42241d",
        igual="#ed6857",
        igual_sombra="#9c3d36",
        igual_texto="#291e22",
        lcd_borde="#0d0f11",
        lcd="#1f2d26",
        lcd_texto="#b9d9a5",
        lcd_linea="#a5cf8f12",
        lcd_sombra="#00000080",
        mejilla="#ea9272",
        flor="#f0786f",
        pie="#a29c93",
        rayas="#6a665f",
        foco="#7cc4d6",
        velo="#000000a0",
    ),
}


def rgb(color):
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def alfa(color):
    return int(color[7:9], 16) / 255 if len(color) == 9 else 1.0


def mezclar(base, encima, cantidad):
    return tuple(round(a + (b - a) * cantidad) for a, b in zip(base, encima))


def atenuar(paleta):
    velo, cantidad = rgb(paleta.velo), alfa(paleta.velo)
    return Paleta(**{
        nombre: "#%02x%02x%02x" % mezclar(rgb(color), velo, cantidad) + color[7:]
        for nombre, color in asdict(paleta).items()
    })

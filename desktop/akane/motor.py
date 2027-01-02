import math
import re
from decimal import ROUND_HALF_UP, Context, Decimal

NUMERO = re.compile(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
ESPACIOS = frozenset(
    "\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006"
    "\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
)
REDONDEO = Context(prec=12, rounding=ROUND_HALF_UP)


class ErrorCalculo(ValueError):
    pass


def formatear(valor):
    if valor == 0:
        return "0"
    redondeado = float(REDONDEO.create_decimal_from_float(valor))
    signo, cifras, exponente = Decimal(repr(redondeado)).normalize().as_tuple()
    digitos = "".join(map(str, cifras))
    largo = len(digitos)
    punto = largo + exponente
    if largo <= punto <= 21:
        texto = digitos + "0" * (punto - largo)
    elif 0 < punto <= 21:
        texto = digitos[:punto] + "." + digitos[punto:]
    elif -6 < punto <= 0:
        texto = "0." + "0" * -punto + digitos
    else:
        mantisa = digitos[0] + ("." + digitos[1:] if largo > 1 else "")
        texto = f"{mantisa}e{punto - 1:+d}"
    return "-" + texto if signo else texto


class _Analizador:
    def __init__(self, texto):
        self.texto = texto
        self.i = 0

    def siguiente(self):
        while self.i < len(self.texto) and self.texto[self.i] in ESPACIOS:
            self.i += 1
        return self.texto[self.i] if self.i < len(self.texto) else ""

    def factor(self):
        self.siguiente()
        captura = NUMERO.match(self.texto, self.i)
        if captura is None:
            raise ErrorCalculo("Expresión inválida")
        self.i = captura.end()
        valor = float(captura[0])
        if not math.isfinite(valor):
            raise ErrorCalculo("Expresión inválida")
        if self.siguiente() == "%":
            self.i += 1
            return valor / 100, True
        return valor, False

    def termino(self, base):
        valor, porcentaje = self.factor()
        operador = self.siguiente()
        if porcentaje and operador not in ("*", "/"):
            return base * valor
        while operador in ("*", "/"):
            self.i += 1
            otro, _ = self.factor()
            if operador == "/":
                if otro == 0:
                    raise ErrorCalculo("División por cero")
                valor /= otro
            else:
                valor *= otro
            operador = self.siguiente()
        return valor

    def resolver(self):
        total = self.termino(1)
        while self.i < len(self.texto):
            operador = self.texto[self.i]
            self.i += 1
            if operador not in ("+", "-"):
                raise ErrorCalculo("Expresión inválida")
            valor = self.termino(total)
            total += valor if operador == "+" else -valor
        if not math.isfinite(total):
            raise ErrorCalculo("Expresión inválida")
        return total


def calcular(texto):
    if not isinstance(texto, str):
        raise ErrorCalculo("Expresión inválida")
    return formatear(_Analizador(texto).resolver())

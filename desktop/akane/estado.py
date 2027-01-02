import re

from .motor import ErrorCalculo, calcular

TECLAS = (
    "AC", "⌫", "%", "/",
    "7", "8", "9", "*",
    "4", "5", "6", "-",
    "1", "2", "3", "+",
    "±", "0", ".", "=",
)
ICONOS = {"/": "÷", "*": "×", "-": "−"}
TECLADO = {
    "Return": "=",
    "KP_Enter": "=",
    "Escape": "AC",
    "Delete": "AC",
    "BackSpace": "⌫",
}
CARACTERES = {",": ".", "x": "*"}
LIMITE_HISTORIAL = 30
LIMITE_EXPRESION = 90
LIMITE_CIFRAS = 12

DIGITOS = frozenset("0123456789")
OPERADORES = frozenset("+-*/")
ULTIMO_NUMERO = re.compile(
    r"(?:^|[+*/-])(-?)([0-9]+\.?[0-9]*(?:e[+-]?[0-9]+)?%?)\Z", re.IGNORECASE
)
OPERADORES_FINALES = re.compile(r"[+*/-]+\Z")
SEPARADORES = re.compile(r"[+*/-]")


def mostrar(texto):
    return "".join(ICONOS.get(c, c) for c in texto)


def traducir(tecla, caracter):
    if tecla in TECLADO:
        return TECLADO[tecla]
    simbolo = CARACTERES.get(caracter, caracter)
    return simbolo if simbolo in TECLAS else None


def _cambiar_signo(captura):
    signo, numero = captura.groups()
    todo = captura[0]
    operador = todo[:len(todo) - len(signo) - len(numero)]
    if operador == "-" and captura.start() == 0:
        return numero
    if operador == "-":
        return "+" + numero
    if operador == "+":
        return "-" + numero
    return operador + ("" if signo else "-") + numero


class Calculadora:
    def __init__(self):
        self.expresion = ""
        self.resultado = False
        self.previo = ""
        self.error = ""
        self.historial = []

    @property
    def pantalla(self):
        return self.error or mostrar(self.expresion) or "0"

    def pulsar(self, tecla):
        if tecla not in TECLAS:
            return
        if tecla == "=":
            self._resolver()
            return
        self.error = ""
        self.previo = ""
        if self.resultado and (tecla in DIGITOS or tecla == "."):
            self.expresion = ""
        self.resultado = False
        if tecla == "AC":
            self.expresion = ""
        elif tecla == "⌫":
            self.expresion = self.expresion[:-1]
        elif tecla == "±":
            self.expresion = ULTIMO_NUMERO.sub(_cambiar_signo, self.expresion, count=1)
        elif tecla == "%":
            if self.expresion[-1:] in DIGITOS:
                self.expresion += "%"
        elif tecla in OPERADORES:
            self._operador(tecla)
        else:
            self._cifra(tecla)

    def _resolver(self):
        if not self.expresion or self.resultado:
            return
        try:
            total = calcular(self.expresion)
        except ErrorCalculo as error:
            self.previo = mostrar(self.expresion)
            self.error = str(error)
            return
        self.error = ""
        self.previo = mostrar(self.expresion) + " ="
        self.historial.insert(0, (self.expresion, total))
        del self.historial[LIMITE_HISTORIAL:]
        self.expresion = total
        self.resultado = True

    def _operador(self, tecla):
        ultimo = self.expresion[-1:]
        if not ultimo:
            self.expresion = "-" if tecla == "-" else "0" + tecla
        elif ultimo not in OPERADORES or (tecla == "-" and ultimo in "*/"):
            self.expresion += tecla
        else:
            self.expresion = OPERADORES_FINALES.sub(tecla, self.expresion)

    def _cifra(self, tecla):
        if len(self.expresion) >= LIMITE_EXPRESION or self.expresion.endswith("%"):
            return
        numero = SEPARADORES.split(self.expresion)[-1]
        if tecla == ".":
            if "." not in numero:
                self.expresion += "." if numero else "0."
        elif len(numero.replace(".", "")) < LIMITE_CIFRAS:
            if numero == "0":
                self.expresion = self.expresion[:-1]
            self.expresion += tecla

    def recuperar(self, indice):
        operacion, total = self.historial[indice]
        self.expresion = total
        self.resultado = True
        self.error = ""
        self.previo = mostrar(operacion) + " ="

    def limpiar_historial(self):
        self.historial.clear()

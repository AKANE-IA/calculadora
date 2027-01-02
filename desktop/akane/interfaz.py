import tkinter as tk
from dataclasses import dataclass
from functools import partial
from tkinter import font as tkfont
from typing import Any, Callable

from . import NOMBRE, dibujo
from .estado import ICONOS, TECLAS, Calculadora, mostrar, traducir
from .icono import icono_png
from .preferencias import Preferencias
from .temas import TEMAS, alfa, atenuar, rgb
from .ventana import Ventana, activar_ppp, identificar_aplicacion

ANCHO = dibujo.ANCHO_CUERPO
ALTO = dibujo.ALTO_CUERPO + dibujo.CANTO
ALTO_CABECERA = 81
AGARRE = (354, 606)
ESCALA_MINIMA = 0.6
CONTROL = 0x0004
MAYUSCULAS = 0x0001
ALT = 0x20000
TEXTO_NORMAL = "Segoe UI"
TEXTO_FUERTE = "Segoe UI Semibold"
SIMBOLOS = "Segoe UI Symbol"
MONOESPACIADA = "Consolas"
ANCHO_VALOR = 294
ANCHO_PREVIO = 244


@dataclass(eq=False)
class Control:
    nombre: str
    lienzo: tk.Canvas
    x: int
    y: int
    ancho: int
    alto: int
    radio: float
    tipo: str
    texto: str
    fuente: Any
    accion: Callable[[], None]
    paleta: Any
    marca: str
    derecha: bool = False
    estado: str = "normal"

    @property
    def de_marco(self):
        return self.tipo in ("marco", "salir")

    def contiene(self, x, y):
        return self.x <= x < self.x + self.ancho and self.y <= y < self.y + self.alto


@dataclass(frozen=True)
class Arrastre:
    zona: str
    puntero: tuple
    posicion: tuple
    escala: float


def envolver(texto, limite, medir):
    lineas, linea, ocupado = [], "", 0
    for caracter in texto:
        ancho = medir(caracter)
        if linea and ocupado + ancho > limite:
            lineas.append(linea)
            linea, ocupado = "", 0
        linea += caracter
        ocupado += ancho
    lineas.append(linea)
    return lineas


def recortar(texto, visibles, desplazamiento):
    desplazamiento = max(0, min(desplazamiento, len(texto) - visibles))
    fin = len(texto) - desplazamiento
    return texto[max(0, fin - visibles):fin], desplazamiento


def tamano_valor(texto):
    return max(19, min(46, (ANCHO_VALOR - 6) / (len(texto) * 0.61)))


class Aplicacion:
    def __init__(self, raiz, calculadora=None, preferencias=None):
        self.raiz = raiz
        self.calculadora = calculadora or Calculadora()
        self.preferencias = preferencias or Preferencias()
        self.tema = self.preferencias.leer_tema()
        self.modal = False
        self.controles = []
        self.controles_modal = []
        self.foco = None
        self.sobre = None
        self.presionado = None
        self.pendiente = None
        self.arrastre = None
        self.cerrada = False
        self.ventana = Ventana(raiz)
        self.escala = 1.0
        self.origen = (0, 0)
        self.paleta = TEMAS[self.tema]
        self.desplazamientos = {"previo": 0, "valor": 0}
        self.fuentes = {}
        self.anchos = {}
        self.imagenes = {}
        self.escenas = {}
        self.marcas = 0
        self.contenido_lista = 1

        raiz.title(NOMBRE)
        self.iconos = [
            tk.PhotoImage(master=raiz, data=icono_png(lado)) for lado in (64, 32, 16)
        ]
        raiz.iconphoto(True, *self.iconos)
        self._dimensionar()
        self.lienzo = tk.Canvas(
            raiz, highlightthickness=0, borderwidth=0, takefocus=1,
            background=self.ventana.fondo(self.paleta),
        )
        self.lienzo.pack(fill="both", expand=True)
        self.lista = tk.Canvas(
            self.lienzo, highlightthickness=0, borderwidth=0, takefocus=0,
            yscrollcommand=self._pintar_barra,
        )
        for lienzo in (self.lienzo, self.lista):
            lienzo.bind("<Motion>", self.al_mover)
            lienzo.bind("<Leave>", self.al_salir)
            lienzo.bind("<ButtonPress-1>", self.al_presionar)
            lienzo.bind("<ButtonRelease-1>", self.al_soltar)
            lienzo.bind("<MouseWheel>", self.al_rodar)
        self.lienzo.bind("<Configure>", self.al_redimensionar)
        raiz.bind("<KeyPress>", self.al_teclear)
        raiz.protocol("WM_DELETE_WINDOW", self.cerrar_ventana)
        self.lienzo.focus_set()
        self.ventana.preparar()
        self.al_redimensionar()

    def _dimensionar(self):
        escala = self.raiz.winfo_fpixels("1i") / 96
        escala = min(
            escala,
            (self.raiz.winfo_screenheight() - 90) / ALTO,
            (self.raiz.winfo_screenwidth() - 20) / ANCHO,
        )
        escala = max(ESCALA_MINIMA, escala)
        ancho, alto = round(ANCHO * escala), round(ALTO * escala)
        x = max(0, (self.raiz.winfo_screenwidth() - ancho) // 2)
        y = max(0, (self.raiz.winfo_screenheight() - 60 - alto) // 2)
        self.raiz.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.raiz.minsize(round(ANCHO * ESCALA_MINIMA), round(ALTO * ESCALA_MINIMA))

    def medida(self, valor):
        return round(valor * self.escala)

    def fuente(self, familia, tamano, peso="normal"):
        clave = familia, max(1, self.medida(tamano)), peso
        if clave not in self.fuentes:
            self.fuentes[clave] = tkfont.Font(
                root=self.raiz, family=familia, size=-clave[1], weight=peso
            )
        return self.fuentes[clave]

    def medir(self, fuente, texto):
        clave = str(fuente), texto
        if clave not in self.anchos:
            self.anchos[clave] = fuente.measure(texto)
        return self.anchos[clave]

    @property
    def activos(self):
        return self.controles_modal if self.modal else self.controles

    def control(self, nombre):
        return next((c for c in self.alcanzables if c.nombre == nombre), None)

    @property
    def alcanzables(self):
        if not self.modal:
            return self.controles
        return self.controles_modal + [c for c in self.controles if c.de_marco]

    def al_redimensionar(self, _evento=None):
        if self.pendiente is None and not self.cerrada:
            self.pendiente = self.raiz.after(40, self.redibujar)

    def redibujar(self):
        if self.pendiente is not None:
            self.raiz.after_cancel(self.pendiente)
            self.pendiente = None
        ancho, alto = self.lienzo.winfo_width(), self.lienzo.winfo_height()
        if ancho < 50 or alto < 50:
            return
        self.escala = max(0.3, min(ancho / ANCHO, alto / ALTO))
        self.origen = (
            round((ancho - dibujo.ANCHO_CUERPO * self.escala) / 2),
            max(0, round((alto - (dibujo.ALTO_CUERPO + 9) * self.escala) / 2)),
        )
        original = TEMAS[self.tema]
        self.paleta = atenuar(original) if self.modal else original
        self.lienzo.delete("all")
        self.lista.delete("all")
        self.lista.place_forget()
        self.lienzo.configure(background=self.ventana.fondo(self.paleta))
        self.fuentes.clear()
        self.anchos.clear()
        self.imagenes.clear()
        self.controles, self.controles_modal = [], []
        self.sobre = self.presionado = None
        self._pintar_escena(ancho, alto)
        self._pintar_cabecera()
        self._pintar_teclado()
        self._pintar_pie()
        self.pintar_pantalla()
        if self.modal:
            self._pintar_historial(ancho, alto, original)
        for control in self.controles + self.controles_modal:
            self._pintar_control(control)
            if self.modal and control in self.controles:
                self.lienzo.tag_lower(control.marca, "modal")
        enfocado = self.control(self.foco)
        if enfocado is not None:
            self._pintar_control(enfocado)
        self.ventana.revelar()

    def _pintar_escena(self, ancho, alto):
        clave = ancho, alto, self.tema
        if any(previa[:2] != clave[:2] for previa in self.escenas):
            self.escenas.clear()
        if clave not in self.escenas:
            self.escenas[clave] = dibujo.escena(
                ancho, alto, *self.origen, self.escala, TEMAS[self.tema]
            )
        escena = self.escenas[clave]
        if self.modal:
            velo = TEMAS[self.tema].velo
            escena = escena.velado(rgb(velo), alfa(velo))
        dibujo.aislar(
            escena, *self.origen, self.escala, rgb(self.ventana.fondo(self.paleta))
        )
        self.imagenes["escena"] = tk.PhotoImage(master=self.raiz, data=escena.png())
        self.lienzo.create_image(0, 0, image=self.imagenes["escena"], anchor="nw")

    def _espaciado(self, x, y, texto, fuente, separacion, color):
        for caracter in texto:
            self.lienzo.create_text(
                x, y, text=caracter, font=fuente, fill=color, anchor="w"
            )
            x += self.medir(fuente, caracter) + self.medida(separacion)

    def _agregar(self, grupo, **datos):
        self.marcas += 1
        grupo.append(Control(marca=f"control{self.marcas}", **datos))

    def _pastilla(self, grupo, nombre, texto, derecha, centro, accion, paleta, izquierda=None):
        fuente = self.fuente(SIMBOLOS if len(texto) == 1 else TEXTO_FUERTE, 14)
        ancho = self.medir(fuente, texto) + self.medida(27)
        alto = self.medida(33)
        x = derecha - ancho if izquierda is None else izquierda
        self._agregar(
            grupo, nombre=nombre, lienzo=self.lienzo, x=x, y=centro - alto // 2,
            ancho=ancho, alto=alto, radio=20, tipo="plano", texto=texto,
            fuente=fuente, accion=accion, paleta=paleta,
        )
        return x

    def _pintar_cabecera(self):
        x, y = self.origen
        centro = y + self.medida(45.5)
        inicio = x + self.medida(dibujo.MARGEN)
        flor = self.fuente(SIMBOLOS, 24)
        self.lienzo.create_text(
            inicio, centro, text="✿", font=flor, fill=self.paleta.flor, anchor="w"
        )
        self._espaciado(
            inicio + self.medir(flor, "✿") + self.medida(8), centro, "AKANE",
            self.fuente(TEXTO_NORMAL, 19, "bold"), 4, self.paleta.texto,
        )
        derecha = x + self.medida(362)
        izquierda = self._pastilla(
            self.controles, "historial", "↺ Historial", derecha, centro,
            self.abrir_historial, self.paleta,
        )
        self._pastilla(
            self.controles, "tema", "☾" if self.tema == "claro" else "☀",
            izquierda - self.medida(8), centro, self.cambiar_tema, self.paleta,
        )
        self.controles.reverse()
        for nombre, tipo, texto, izquierda, accion in (
            ("ventana:minimizar", "marco", "−", 318, self.minimizar),
            ("ventana:cerrar", "salir", "✕", 342, self.cerrar_ventana),
        ):
            self._agregar(
                self.controles, nombre=nombre, lienzo=self.lienzo,
                x=x + self.medida(izquierda), y=y + self.medida(6),
                ancho=self.medida(20), alto=self.medida(16), radio=5, tipo=tipo,
                texto=texto, fuente=self.fuente(SIMBOLOS, 11), accion=accion,
                paleta=self.paleta,
            )

    def _pintar_teclado(self):
        x, y = self.origen
        for indice, tecla in enumerate(TECLAS):
            fila, columna = divmod(indice, 4)
            tipo = {"=": "igual", "AC": "ac"}.get(tecla, "op" if tecla in "*/+-" else "tecla")
            self._agregar(
                self.controles, nombre=f"tecla:{tecla}", lienzo=self.lienzo,
                x=x + self.medida(28 + 86 * columna),
                y=y + self.medida(224 + 72.2 * fila),
                ancho=self.medida(76), alto=self.medida(59.2), radio=16, tipo=tipo,
                texto=ICONOS.get(tecla, tecla),
                fuente=self.fuente(SIMBOLOS if tecla == "⌫" else TEXTO_FUERTE, 23),
                accion=partial(self.pulsar, tecla), paleta=self.paleta,
            )

    def _pintar_pie(self):
        x, y = self.origen
        self._espaciado(
            x + self.medida(28), y + self.medida(602.5), "NEKO · 01",
            self.fuente(MONOESPACIADA, 11, "bold"), 2, self.paleta.pie,
        )

    def pintar_pantalla(self):
        self.lienzo.delete("pantalla")
        x, y = self.origen
        valor = self.calculadora.pantalla
        for nombre, texto, tamano, peso, ancho, centro in (
            ("previo", self.calculadora.previo, 16, "normal", ANCHO_PREVIO, 108),
            ("valor", valor, tamano_valor(valor), "bold", ANCHO_VALOR, 158),
        ):
            fuente = self.fuente(MONOESPACIADA, tamano, peso)
            visibles = max(1, self.medida(ancho) // max(1, self.medir(fuente, "0")))
            parte, self.desplazamientos[nombre] = recortar(
                texto, visibles, self.desplazamientos[nombre]
            )
            self.lienzo.create_text(
                x + self.medida(342), y + self.medida(centro), text=parte, font=fuente,
                fill=self.paleta.lcd_texto, anchor="e", tags=("pantalla", nombre),
            )

    def _pintar_historial(self, ancho, alto, paleta):
        historial = self.calculadora.historial
        fuente = self.fuente(TEXTO_FUERTE, 14)
        separacion = self.medida(9)
        filas, contenido = [], separacion
        for operacion, total in historial:
            lineas = envolver(
                f"{mostrar(operacion)} = {mostrar(total)}", self.medida(308),
                partial(self.medir, fuente),
            )
            alto_fila = len(lineas) * fuente.metrics("linespace") + self.medida(14)
            filas.append((contenido, alto_fila, "\n".join(lineas)))
            contenido += alto_fila + separacion
        if not historial:
            contenido = self.medida(30)
        fijo = self.medida(2 * dibujo.MARGEN + 33 + (33 if historial else 0))
        visible = max(self.medida(40), min(contenido, int(alto * 0.86) - fijo))
        alto_modal = fijo + visible
        x = self.origen[0]
        y = (alto - alto_modal) // 2
        self.imagenes["modal"] = tk.PhotoImage(
            master=self.raiz,
            data=dibujo.ventana_modal(alto_modal / self.escala, self.escala, paleta),
        )
        self.lienzo.create_image(
            x, y, image=self.imagenes["modal"], anchor="nw", tags="modal"
        )
        izquierda, derecha = x + self.medida(28), x + self.medida(362)
        centro = y + self.medida(44.5)
        self.lienzo.create_text(
            izquierda, centro, text="Historial", anchor="w", fill=paleta.texto,
            font=self.fuente(TEXTO_NORMAL, 16, "bold"),
        )
        self._pastilla(
            self.controles_modal, "cerrar", "Cerrar", derecha, centro,
            self.cerrar_historial, paleta,
        )
        arriba = y + self.medida(61)
        if not historial:
            self.lienzo.create_text(
                izquierda, arriba + visible // 2, text="Aún no hay operaciones.",
                anchor="w", fill=paleta.texto, font=self.fuente(TEXTO_NORMAL, 16),
            )
            return
        margen = self.medida(6)
        ancho_lista = self.medida(334)
        self.contenido_lista = contenido
        self.lista.configure(
            background=paleta.cuerpo,
            scrollregion=(0, 0, ancho_lista + 2 * margen, contenido),
        )
        self.lista.place(
            x=izquierda - margen, y=arriba, width=ancho_lista + 2 * margen, height=visible
        )
        self.lista.yview_moveto(0)
        for indice, (posicion, alto_fila, texto) in enumerate(filas):
            self._agregar(
                self.controles_modal, nombre=f"fila:{indice}", lienzo=self.lista,
                x=margen, y=posicion, ancho=ancho_lista, alto=alto_fila, radio=10,
                tipo="plano", texto=texto, fuente=fuente,
                accion=partial(self.recuperar, indice), paleta=paleta, derecha=True,
            )
        self._pastilla(
            self.controles_modal, "limpiar", "Borrar historial", None,
            arriba + visible + self.medida(16.5), self.limpiar_historial, paleta,
            izquierda=izquierda,
        )

    def _pintar_barra(self, inicio, fin):
        self.lienzo.delete("barra")
        inicio, fin = float(inicio), float(fin)
        if not self.modal or not self.calculadora.historial or fin - inicio >= 1:
            return
        x = self.origen[0] + self.medida(376)
        y = int(self.lista.place_info().get("y", 0))
        alto = self.lista.winfo_height()
        self.lienzo.create_line(
            x, y + inicio * alto, x, y + fin * alto, width=max(2, self.medida(4)),
            fill=TEMAS[self.tema].rayas, capstyle="round", tags="barra",
        )

    def _pintar_control(self, control):
        foco = control.nombre == self.foco and control in self.activos
        clave = (
            control.ancho, control.alto, control.radio, control.tipo,
            control.estado, foco, control.paleta.cuerpo,
        )
        if clave not in self.imagenes:
            self.imagenes[clave] = tk.PhotoImage(
                master=self.raiz,
                data=dibujo.boton(
                    control.ancho, control.alto, control.radio, self.escala,
                    control.paleta, control.tipo, control.estado, foco,
                ),
            )
        margen = self.medida(
            dibujo.MARGEN_MARCO if control.de_marco else dibujo.MARGEN_FOCO
        )
        lienzo = control.lienzo
        lienzo.delete(control.marca)
        lienzo.create_image(
            control.x - margen, control.y - margen, image=self.imagenes[clave],
            anchor="nw", tags=control.marca,
        )
        hundido = control.estado == "presionado" and not control.de_marco
        bajada = self.medida(4) if hundido else 0
        sobre_coral = control.tipo == "igual" or (
            control.tipo == "salir" and control.estado != "normal"
        )
        color = control.paleta.igual_texto if sobre_coral else control.paleta.texto
        if control.derecha:
            x, ancla = control.x + control.ancho - self.medida(13), "e"
        else:
            x, ancla = control.x + control.ancho / 2, "center"
        lienzo.create_text(
            x, control.y + control.alto / 2 + bajada, text=control.texto,
            font=control.fuente, fill=color, anchor=ancla, justify="right",
            tags=control.marca,
        )

    def minimizar(self):
        self._cambiar_estado(self.sobre, "normal")
        self.sobre = self.arrastre = None
        self.ventana.minimizar()

    def cerrar_ventana(self):
        if self.cerrada:
            return
        self.cerrada = True
        if self.pendiente is not None:
            self.raiz.after_cancel(self.pendiente)
            self.pendiente = None
        self.raiz.destroy()

    def pulsar(self, tecla):
        self.calculadora.pulsar(tecla)
        self.desplazamientos = {"previo": 0, "valor": 0}
        self.pintar_pantalla()

    def cambiar_tema(self):
        self.tema = "oscuro" if self.tema == "claro" else "claro"
        self.preferencias.guardar_tema(self.tema)
        self.redibujar()

    def abrir_historial(self):
        self.modal = True
        self.foco = "cerrar" if self.foco else None
        self.redibujar()

    def cerrar_historial(self):
        self.modal = False
        self.foco = None
        self.redibujar()

    def recuperar(self, indice):
        self.calculadora.recuperar(indice)
        self.desplazamientos = {"previo": 0, "valor": 0}
        self.cerrar_historial()

    def limpiar_historial(self):
        self.calculadora.limpiar_historial()
        self.foco = "cerrar" if self.foco else None
        self.redibujar()

    def _buscar(self, evento):
        x, y = evento.widget.canvasx(evento.x), evento.widget.canvasy(evento.y)
        return next(
            (c for c in self.alcanzables if c.lienzo is evento.widget and c.contiene(x, y)),
            None,
        )

    def _zona(self, evento):
        if evento.widget is not self.lienzo:
            return None
        x = (evento.x - self.origen[0]) / self.escala
        y = (evento.y - self.origen[1]) / self.escala
        if not (0 <= x < ANCHO and 0 <= y < ALTO):
            return None
        if y < ALTO_CABECERA:
            return "mover"
        return "ajustar" if x >= AGARRE[0] and y >= AGARRE[1] else None

    def _arrastrar(self, evento):
        arrastre = self.arrastre
        dx = evento.x_root - arrastre.puntero[0]
        dy = evento.y_root - arrastre.puntero[1]
        if arrastre.zona == "mover":
            x, y = arrastre.posicion
            self.raiz.geometry(f"+{x + dx}+{y + dy}")
            return
        escala = arrastre.escala + (dx * ANCHO + dy * ALTO) / (ANCHO ** 2 + ALTO ** 2)
        maxima = min(
            self.raiz.winfo_screenwidth() / ANCHO, self.raiz.winfo_screenheight() / ALTO
        )
        escala = max(ESCALA_MINIMA, min(escala, maxima))
        self.raiz.geometry(f"{round(ANCHO * escala)}x{round(ALTO * escala)}")

    def _cambiar_estado(self, control, estado):
        if control is not None and control.estado != estado:
            control.estado = estado
            self._pintar_control(control)

    def al_mover(self, evento):
        if self.arrastre is not None:
            self._arrastrar(evento)
            return
        if self.presionado is not None:
            return
        control = self._buscar(evento)
        if control is not self.sobre:
            self._cambiar_estado(self.sobre, "normal")
            self._cambiar_estado(control, "sobre")
            self.sobre = control
        if control is not None:
            cursor = "hand2"
        else:
            cursor = "size_nw_se" if self._zona(evento) == "ajustar" else ""
        if str(evento.widget.cget("cursor")) != cursor:
            evento.widget.configure(cursor=cursor)

    def al_salir(self, _evento):
        if self.presionado is None:
            self._cambiar_estado(self.sobre, "normal")
            self.sobre = None

    def al_presionar(self, evento):
        self.lienzo.focus_force()
        self._enfocar(None)
        self.presionado = self._buscar(evento)
        self._cambiar_estado(self.presionado, "presionado")
        zona = self._zona(evento) if self.presionado is None else None
        if zona:
            self.arrastre = Arrastre(
                zona, (evento.x_root, evento.y_root),
                (self.raiz.winfo_x(), self.raiz.winfo_y()), self.escala,
            )

    def al_soltar(self, evento):
        self.arrastre = None
        control, self.presionado = self.presionado, None
        if control is None:
            return
        dentro = self._buscar(evento) is control
        self._cambiar_estado(control, "sobre" if dentro else "normal")
        self.sobre = control if dentro else None
        if dentro:
            control.accion()

    def al_rodar(self, evento):
        paso = -1 if evento.delta > 0 else 1
        if self.modal:
            if self.calculadora.historial:
                self.lista.yview_scroll(paso, "units")
            return
        x = (evento.x - self.origen[0]) / self.escala
        y = (evento.y - self.origen[1]) / self.escala
        x0, y0, x1, y1 = dibujo.PANTALLA
        if x0 <= x <= x1 and y0 <= y <= y1:
            self.desplazamientos["previo" if y < 129 else "valor"] -= paso * 3
            self.pintar_pantalla()

    def _enfocar(self, nombre):
        anterior = self.control(self.foco)
        self.foco = nombre
        actual = self.control(nombre)
        for control in (anterior, actual):
            if control is not None:
                self._pintar_control(control)
        if actual is not None and actual.lienzo is self.lista:
            self._mostrar_fila(actual)

    def _mostrar_fila(self, control):
        total = self.contenido_lista
        arriba = self.lista.canvasy(0)
        alto = self.lista.winfo_height()
        margen = self.medida(9)
        if control.y - margen < arriba:
            self.lista.yview_moveto((control.y - margen) / total)
        elif control.y + control.alto + margen > arriba + alto:
            self.lista.yview_moveto((control.y + control.alto + margen - alto) / total)

    def _mover_foco(self, paso):
        nombres = [c.nombre for c in self.activos]
        if not nombres:
            return
        if self.foco in nombres:
            indice = (nombres.index(self.foco) + paso) % len(nombres)
        else:
            indice = 0 if paso > 0 else len(nombres) - 1
        self._enfocar(nombres[indice])

    def al_teclear(self, evento):
        tecla = evento.keysym
        if tecla == "F4" and evento.state & ALT:
            self.cerrar_ventana()
            return "break"
        if evento.state & (CONTROL | ALT):
            return None
        if tecla in ("Tab", "ISO_Left_Tab"):
            atras = tecla == "ISO_Left_Tab" or evento.state & MAYUSCULAS
            self._mover_foco(-1 if atras else 1)
            return "break"
        enfocado = self.control(self.foco)
        if self.modal:
            self._teclear_modal(tecla, enfocado)
            return "break"
        if tecla == "space":
            if enfocado is not None:
                enfocado.accion()
            return "break"
        if (
            tecla in ("Return", "KP_Enter")
            and enfocado is not None
            and not enfocado.nombre.startswith("tecla:")
        ):
            enfocado.accion()
            return "break"
        simbolo = traducir(tecla, evento.char)
        if simbolo is None:
            return None
        self.pulsar(simbolo)
        return "break"

    def _teclear_modal(self, tecla, enfocado):
        if tecla == "Escape":
            self.cerrar_historial()
        elif tecla in ("Return", "KP_Enter", "space"):
            (enfocado or self.control("cerrar")).accion()
        elif tecla in ("Up", "Down", "Prior", "Next") and self.calculadora.historial:
            self.lista.yview_scroll(
                -1 if tecla in ("Up", "Prior") else 1,
                "units" if tecla in ("Up", "Down") else "pages",
            )


def comprobar():
    raiz = tk.Tk()
    try:
        aplicacion = Aplicacion(raiz)
        raiz.update()
        aplicacion.redibujar()
        for tecla in ("2", "+", "3", "*", "4", "="):
            aplicacion.control(f"tecla:{tecla}").accion()
        correcto = aplicacion.calculadora.pantalla == "14"
        aplicacion.abrir_historial()
        raiz.update()
        correcto = correcto and aplicacion.control("fila:0") is not None
        return 0 if correcto else 1
    finally:
        raiz.destroy()


def principal(argumentos=()):
    activar_ppp()
    identificar_aplicacion()
    if "--comprobar" in argumentos:
        return comprobar()
    raiz = tk.Tk()
    aplicacion = Aplicacion(raiz)
    aplicacion.lienzo.focus_force()
    raiz.mainloop()
    return 0

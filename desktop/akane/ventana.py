import ctypes
import sys
from ctypes import wintypes

WINDOWS = sys.platform == "win32"
TRANSPARENTE = "#fe01fd"

GWL_STYLE = -16
GWL_EXSTYLE = -20
WS_CAPTION = 0x00C00000
WS_SYSMENU = 0x00080000
WS_THICKFRAME = 0x00040000
WS_MINIMIZEBOX = 0x00020000
WS_MAXIMIZEBOX = 0x00010000
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
WS_EX_LAYERED = 0x00080000
GA_ROOT = 2
SW_MINIMIZE = 6
SW_RESTORE = 9
HWND_NOTOPMOST = -2
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020


def estilo_sin_marco(estilo):
    return (
        estilo & ~(WS_CAPTION | WS_THICKFRAME | WS_MAXIMIZEBOX)
        | WS_SYSMENU | WS_MINIMIZEBOX
    )


def estilo_de_aplicacion(extendido):
    return extendido & ~(WS_EX_TOOLWINDOW | WS_EX_TOPMOST) | WS_EX_APPWINDOW


def _cargar_user32():
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    largo = ctypes.c_ssize_t
    if ctypes.sizeof(ctypes.c_void_p) == 8:
        leer, escribir = user32.GetWindowLongPtrW, user32.SetWindowLongPtrW
    else:
        leer, escribir = user32.GetWindowLongW, user32.SetWindowLongW
    leer.argtypes = [wintypes.HWND, ctypes.c_int]
    leer.restype = largo
    escribir.argtypes = [wintypes.HWND, ctypes.c_int, largo]
    escribir.restype = largo
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindow.restype = wintypes.BOOL
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.IsIconic.restype = wintypes.BOOL
    user32.SetWindowPos.argtypes = [
        wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, wintypes.UINT,
    ]
    user32.SetWindowPos.restype = wintypes.BOOL
    return user32, leer, escribir


class Ventana:
    def __init__(self, raiz):
        self.raiz = raiz
        self.revelada = not WINDOWS
        if WINDOWS:
            self.user32, self._leer, self._escribir = _cargar_user32()

    def preparar(self):
        if not WINDOWS:
            return
        self.raiz.attributes("-alpha", 0.0)
        self.raiz.attributes("-transparentcolor", TRANSPARENTE)
        self.raiz.overrideredirect(True)
        self.raiz.update_idletasks()
        self.raiz.withdraw()
        self.aplicar_estilos()
        self.raiz.deiconify()
        self.raiz.bind("<Map>", self._al_mostrar, add="+")

    def revelar(self):
        if not self.revelada:
            self.revelada = True
            self.raiz.attributes("-alpha", 1.0)
            self.aplicar_estilos()

    def fondo(self, paleta):
        return TRANSPARENTE if WINDOWS else paleta.pagina

    def _al_mostrar(self, evento):
        if evento.widget is self.raiz:
            self.aplicar_estilos()

    def identificador(self):
        return self.user32.GetAncestor(self.raiz.winfo_id(), GA_ROOT)

    def estilos(self):
        ventana = self.identificador()
        return self._leer(ventana, GWL_STYLE), self._leer(ventana, GWL_EXSTYLE)

    def aplicar_estilos(self):
        ventana = self.identificador()
        if not ventana:
            return
        estilo, extendido = self.estilos()
        nuevo, nuevo_extendido = estilo_sin_marco(estilo), estilo_de_aplicacion(extendido)
        if (estilo, extendido) == (nuevo, nuevo_extendido):
            return
        opciones = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED
        orden = None
        if extendido & WS_EX_TOPMOST:
            orden = HWND_NOTOPMOST
        else:
            opciones |= SWP_NOZORDER
        self._escribir(ventana, GWL_STYLE, nuevo)
        self._escribir(ventana, GWL_EXSTYLE, nuevo_extendido | extendido & WS_EX_TOPMOST)
        self.user32.SetWindowPos(ventana, orden, 0, 0, 0, 0, opciones)

    def minimizar(self):
        if WINDOWS:
            self.user32.ShowWindow(self.identificador(), SW_MINIMIZE)
        else:
            self.raiz.iconify()

    def restaurar(self):
        if WINDOWS:
            self.user32.ShowWindow(self.identificador(), SW_RESTORE)
        else:
            self.raiz.deiconify()

    def minimizada(self):
        if WINDOWS:
            return bool(self.user32.IsIconic(self.identificador()))
        return self.raiz.state() == "iconic"


def identificar_aplicacion():
    if WINDOWS:
        try:
            identificar = ctypes.WinDLL("shell32").SetCurrentProcessExplicitAppUserModelID
            identificar.argtypes = [wintypes.LPCWSTR]
            identificar.restype = ctypes.c_long
            identificar("AKANE.Calculadora")
        except (AttributeError, OSError):
            pass


def activar_ppp():
    if WINDOWS:
        try:
            ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass

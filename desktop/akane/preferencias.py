import json
import os
from pathlib import Path

from .temas import TEMAS

PREDETERMINADO = "claro"


def ruta_predeterminada():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/AppData/Local")
    return Path(base) / "AKANE Calculadora" / "preferencias.json"


class Preferencias:
    def __init__(self, ruta=None):
        self.ruta = Path(ruta) if ruta is not None else ruta_predeterminada()

    def leer_tema(self):
        try:
            datos = json.loads(self.ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return PREDETERMINADO
        tema = datos.get("tema") if isinstance(datos, dict) else None
        return tema if isinstance(tema, str) and tema in TEMAS else PREDETERMINADO

    def guardar_tema(self, tema):
        if tema not in TEMAS:
            raise ValueError("Tema desconocido")
        temporal = self.ruta.with_suffix(".tmp")
        try:
            self.ruta.parent.mkdir(parents=True, exist_ok=True)
            temporal.write_text(json.dumps({"tema": tema}), encoding="utf-8")
            os.replace(temporal, self.ruta)
        except OSError:
            return False
        return True

# Melotopia. © 2026 bee-17. Todos los derechos reservados.
"""Carga los instrumentos. Agregar uno nuevo = agregar un archivo .json."""
import json
from pathlib import Path

FOLDER = Path(__file__).parent / "instruments"


def load_instruments():
    layouts = json.loads((FOLDER / "_layouts.json").read_text(encoding="utf-8"))
    result = []
    for file in FOLDER.glob("*.json"):
        if file.name.startswith("_"):
            continue
        data = json.loads(file.read_text(encoding="utf-8"))
        data["layouts"] = [{"id": i, **layouts[i]} for i in data["layouts"]]
        result.append(data)
    result.sort(key=lambda d: d["order"])
    return {d["id"]: d for d in result}


def layout_keys(layout):
    """Devuelve {altura MIDI: tecla} de una distribución con notas."""
    return {pitch: key for row in layout["rows"] for key, pitch in row if pitch is not None}

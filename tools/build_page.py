# Melotopia. © 2026 bee-17. Todos los derechos reservados.
"""Prepara la demo de la página (docs/): arreglos ya hechos, sintetizador, fuente e ícono."""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from melotopia.api import TITLES_EN  # noqa: E402
from melotopia.arranger import _clean, arrange, suggest_roles  # noqa: E402
from melotopia.instruments_loader import layout_keys, load_instruments  # noqa: E402
from melotopia.song import load_song  # noqa: E402


def compact(events):
    return [[round(e["t"], 3), round(e["d"], 3), e["key"], e["pitch"], int(e["role"] == "melodia")] for e in events]


def without_arrangement(song, layout):
    """Lo que pasa al tocar todas las partes juntas: cada nota se mete como sea en las teclas."""
    keys, events = layout_keys(layout), []
    for note in (n for p in song.parts if not p.is_drum for n in p.notes):
        pitch = note.pitch
        while pitch < min(keys):
            pitch += 12
        while pitch > max(keys):
            pitch -= 12
        pitch = pitch if pitch in keys else min(keys, key=lambda p: abs(p - pitch))
        events.append({"t": note.start, "d": note.duration, "key": keys[pitch], "pitch": pitch, "role": "melodia"})
    return _clean(events)


def main():
    instruments = load_instruments().values()
    layouts = {i["layouts"][0]["id"]: i["layouts"][0] for i in instruments}
    songs = []
    for file in sorted((ROOT / "songs").glob("*.mid")):
        if "(solo" in file.name:
            continue
        song = load_song(file)
        roles = suggest_roles(song)
        songs.append({
            "title": song.title, "title_en": TITLES_EN.get(song.title, song.title), "length": round(song.length, 2),
            "good": {k: compact(arrange(song, roles, lay, 2 if k == "piano37" else 0)["events"])
                     for k, lay in layouts.items()},
            "raw": {k: compact(without_arrangement(song, lay)) for k, lay in layouts.items() if layout_keys(lay)}})
    data = {"songs": songs, "layouts": {k: v["rows"] for k, v in layouts.items()},
            "instruments": [{k: i[k] for k in ("id", "name", "name_en", "timbre", "color", "ink")} | {"layout": i["layouts"][0]["id"]}
                            for i in instruments]}
    docs = ROOT / "docs"
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (docs / "demo.js").write_text(f"const DEMO = {text};\n", encoding="utf-8")
    for source in ("player.js", "icon.ico", "fonts/Quicksand.ttf", "fonts/OFL.txt"):
        shutil.copy(ROOT / "web" / source, docs / Path(source).name)
    print("Página lista en", docs / "index.html")


if __name__ == "__main__":
    main()

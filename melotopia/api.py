# Melotopia. © 2026 bee-17. Todos los derechos reservados.
"""Funciones que la interfaz puede llamar desde JavaScript."""
import base64
import json
import os
import re
import webbrowser
from pathlib import Path

from .arranger import arrange, similarity, suggest_roles
from .band import arrange_band, save_part
from .game import GamePlayer, Hotkeys
from .instruments_loader import load_instruments
from .keysender import keep_on_top
from .song import load_song

BUNDLED = Path(__file__).parents[1] / "songs"
TITLES_EN = {"Noche de paz": "Silent Night"}  # las demás incluidas ya tienen título en inglés
HELP_FORM = "https://forms.gle/ws8mGVj6bJdcxaKa9"
INCLUDED = "incluida:"  # las canciones de la app se guardan por nombre: en el .exe su carpeta cambia


def real_path(path):
    return BUNDLED / path[len(INCLUDED):] if path.startswith(INCLUDED) else Path(path)


def stored_path(path):
    return INCLUDED + Path(path).name if Path(path).parent == BUNDLED else str(Path(path))


def data_file():
    return Path(os.environ.get("APPDATA", Path.home())) / "Melotopia" / "library.json"


class Api:
    def __init__(self, library=None):
        self._window = None
        self._file = Path(library) if library else data_file()
        self._instruments = load_instruments()
        self._cache = {}
        self._game = GamePlayer()
        self._hotkeys = Hotkeys({1: self._game.toggle, 2: self._game.rewind})
        self._size = None
        self._settings = self._file.with_name("settings.json")
        try:
            self._language = json.loads(self._settings.read_text(encoding="utf-8"))["language"]
        except (OSError, ValueError, KeyError, TypeError):
            self._language = None  # primera vez: la interfaz usa el idioma de Windows
        try:
            saved = json.loads(self._file.read_text(encoding="utf-8"))
            self._paths = [p if p.startswith(INCLUDED) else stored_path(p) for p in saved]
        except (OSError, ValueError):
            self._paths = [stored_path(p) for p in sorted(BUNDLED.glob("*.mid")) if "(solo" not in p.name]

    def _save(self):
        self._file.parent.mkdir(parents=True, exist_ok=True)
        self._file.write_text(json.dumps(self._paths, ensure_ascii=False, indent=1), encoding="utf-8")

    def _song(self, path):
        if path not in self._paths:
            raise ValueError("Esa canción no está en tu lista.")
        if path not in self._cache:
            self._cache[path] = load_song(real_path(path))
        return self._cache[path]

    def _title(self, path):
        title = real_path(path).stem.replace("_", " ")
        return TITLES_EN.get(title, title) if self._language == "en" and path.startswith(INCLUDED) else title

    def _library(self):
        return [{"path": p, "title": self._title(p), "missing": not real_path(p).exists()} for p in self._paths]

    def state(self):
        return {"library": self._library(), "instruments": list(self._instruments.values()),
                "language": self._language}

    def set_language(self, language):
        """Guarda el idioma elegido y devuelve la lista con sus títulos."""
        self._language = "en" if language == "en" else "es"
        self._settings.parent.mkdir(parents=True, exist_ok=True)
        self._settings.write_text(json.dumps({"language": self._language}), encoding="utf-8")
        return self._library()

    def _add(self, paths):
        errors = []
        for path in paths:
            path = stored_path(path)
            if path in self._paths:
                continue
            try:
                self._cache[path] = load_song(real_path(path))
                self._paths.append(path)
            except Exception:  # mido lanza errores muy distintos con archivos dañados
                errors.append(Path(path).name)
        self._save()
        return {"library": self._library(), "errors": errors}

    def add_files(self):
        import webview
        chosen = self._window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=True,
                                                 file_types=("MIDI (*.mid;*.midi)",))
        return self._add(chosen or [])

    def remove(self, path):
        """Quita la canción de la lista; nunca borra el archivo."""
        self._paths = [p for p in self._paths if p != path]
        self._save()
        return self._library()

    def set_mini(self, on, together=False):
        """Ventana pequeña siempre visible. Los atajos solo existen en este modo."""
        window = self._window
        if on:
            self._size = (window.width, window.height)
            window.resize(400, 262 if together else 218)
            keep_on_top(window.native.Handle.ToInt64(), True)
            return self._hotkeys.start()
        self._game.rewind()
        self._hotkeys.stop()
        keep_on_top(window.native.Handle.ToInt64(), False)
        window.resize(*(self._size or (1240, 860)))
        return True

    def open_help(self):
        """Abre el formulario de ayuda en el navegador."""
        webbrowser.open(HELP_FORM)

    def close(self):
        self._game.pause()
        self._hotkeys.stop()

    def game_load(self, events, length, speed, keep_position, together=False):
        self._game.together = together
        self._game.load(events, length, speed, keep_position)

    def game_nudge(self, seconds):
        self._game.offset = round(self._game.offset + seconds, 2)
        return self._game.offset

    def game_toggle(self):
        self._game.toggle()

    def game_rewind(self):
        self._game.rewind()

    def game_state(self):
        return {"status": self._game.status, "position": self._game.position, "countdown": self._game.countdown()}

    def open_song(self, path):
        try:
            song = self._song(path)
        except Exception as error:
            return {"error": str(error)}
        roles = suggest_roles(song)
        return {
            "title": self._title(path), "length": song.length,
            "parts": [{"id": p.id, "name": p.name, "drum": p.is_drum, "count": len(p.notes), "role": roles[p.id]}
                      for p in song.parts],
            "original": sorted(([round(n.start, 3), round(n.duration, 3), n.pitch]
                                for p in song.parts if not p.is_drum for n in p.notes)),
        }

    def _layout(self, instrument, layout):
        return next(x for x in self._instruments[instrument]["layouts"] if x["id"] == layout)

    def ratings(self, path, roles):
        """Parecido con la canción original en cada instrumento."""
        song, known = self._song(path), {}
        result = {}
        for id_, instrument in self._instruments.items():
            layout = instrument["layouts"][0]
            if layout["id"] not in known:
                known[layout["id"]] = similarity(song, roles, layout)
            result[id_] = known[layout["id"]]
        return result

    def band(self, path, roles, members, leader):
        return arrange_band(self._song(path), roles, [self._layout(*m) for m in members], leader)

    def save_band(self, path, roles, members, leader):
        import webview
        folder = self._window.create_file_dialog(webview.FOLDER_DIALOG)
        if not folder:
            return None
        return self._save_band(folder[0], path, roles, members, leader)

    def _save_band(self, folder, path, roles, members, leader):
        title = re.sub(r'[<>:"/\\|?*]', "", self._title(path))
        saved = []
        for i, (member, part) in enumerate(zip(members, self.band(path, roles, members, leader)["members"]), 1):
            if part["events"]:
                instrument = self._instruments[member[0]]
                name = instrument["name_en" if self._language == "en" else "name"]
                saved.append(save_part(part["events"], name, Path(folder) / f"{title} - {i} {name}.mid").name)
        return saved

    def save_card(self, data_url, title):
        import webview
        name = re.sub(r'[<>:"/\\|?*]', "", title) + " - Melotopia.png"
        chosen = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename=name,
                                                 file_types=("PNG (*.png)",))
        if not chosen:
            return False
        Path(chosen if isinstance(chosen, str) else chosen[0]).write_bytes(base64.b64decode(data_url.split(",", 1)[1]))
        return True

    def arrange(self, path, roles, instrument, layout, density, shift):
        return arrange(self._song(path), roles, self._layout(instrument, layout), density, shift)

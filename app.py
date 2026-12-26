# Melotopia. © 2026 bee-17. Todos los derechos reservados.
"""Ventana de Melotopia. Ejecutar con: python app.py"""
import ctypes
from pathlib import Path

import webview

from melotopia.api import Api
from melotopia.keysender import style_window

WEB = Path(__file__).parent / "web"

if __name__ == "__main__":
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("bee17.Melotopia")  # ícono propio en la barra
    api = Api()
    window = webview.create_window("Melotopia", str(WEB / "index.html"), js_api=api,
                                   width=1240, height=860, min_size=(380, 200), background_color="#efe9f6")
    api._window = window
    window.events.closing += lambda: api.close()
    window.events.shown += lambda: style_window(window.native.Handle.ToInt64())
    webview.start(icon=str(WEB / "icon.ico"))

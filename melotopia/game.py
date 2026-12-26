# Melotopia. © 2026 bee-17. Todos los derechos reservados.
"""Toca un arreglo dentro del juego, solo mientras el juego está en primer plano."""
import ctypes
import threading
import time
from ctypes import wintypes

from . import keysender

IDLE, WAITING, PLAYING = "detenido", "esperando", "tocando"


class GamePlayer:
    def __init__(self, send=keysender.send_key, is_active=keysender.game_is_active, delay=0.8):
        self._send, self._active, self._delay = send, is_active, delay
        self._lock = threading.RLock()
        self._thread, self._stop = None, threading.Event()
        self.actions, self.length, self.speed = [], 0, 1
        self.position, self.status = 0, IDLE
        self.together, self.offset, self._at = False, 0, None

    def countdown(self):
        """Segundos hasta la entrada de la banda, o None."""
        at = self._at
        return max(0, at - time.time()) if at and self.status == WAITING else None

    def load(self, events, length, speed=1, keep_position=False):
        with self._lock:
            again = self.status != IDLE
            self.pause()
            self.actions = sorted([(e["t"], 1, e["key"]) for e in events]
                                  + [(e["t"] + e["d"], 0, e["key"]) for e in events])
            self.length, self.speed = length, speed
            self.position = min(self.position, length) if keep_position else 0
            if again:
                self.play()

    def play(self):
        with self._lock:
            if self.status != IDLE or not self.actions:
                return
            if self.position >= self.length:
                self.position = 0
            self._stop, self.status = threading.Event(), WAITING
            # La banda entra en el siguiente :00 o :30 del reloj, igual en todas las PC.
            self._at = (time.time() + 5) // 30 * 30 + 30 if self.together else None
            self._thread = threading.Thread(target=self._run, args=(self._stop,), daemon=True)
            self._thread.start()

    def pause(self):
        with self._lock:
            self._stop.set()
            if self._thread and self._thread is not threading.current_thread():
                self._thread.join(2)
            self.status = IDLE

    def toggle(self):
        with self._lock:
            self.play() if self.status == IDLE else self.pause()

    def rewind(self):
        with self._lock:
            self.pause()
            self.position = 0

    def _run(self, stop):
        while not stop.is_set() and self.position < self.length:
            self.status = WAITING
            if not self._active():
                stop.wait(0.15)
                continue
            if self._at:
                late = time.time() - self._at - self.offset
                if late < 0:
                    stop.wait(min(-late, 0.05))
                    continue
                self.position = late * self.speed  # quien llega tarde entra donde va la banda
                if self.position >= self.length:
                    break
            elif stop.wait(self._delay):  # respiro para que el juego tome el foco
                break
            self.status = PLAYING
            self._perform(stop)
        if not stop.is_set():
            self.position, self.status = 0, IDLE

    def _perform(self, stop):
        """Toca hasta el final, una pausa o que el juego deje de estar delante."""
        origin, clock = self.position, time.perf_counter()
        pressed = set()
        now = lambda: origin + (time.perf_counter() - clock) * self.speed
        ctypes.windll.winmm.timeBeginPeriod(1)
        try:
            for at, down, key in self.actions:
                if at < origin:
                    continue
                while True:
                    self.position = min(now(), self.length)
                    left = (at - self.position) / self.speed
                    if stop.is_set() or not self._active():
                        return
                    if left <= 0:
                        break
                    time.sleep(min(left, 0.05))
                if down:
                    self._send(key, True)
                    pressed.add(key)
                elif key in pressed:
                    self._send(key, False)
                    pressed.discard(key)
            self.position = self.length
        finally:
            for key in pressed:
                self._send(key, False)
            ctypes.windll.winmm.timeEndPeriod(1)


class Hotkeys:
    """Atajos que funcionan aunque el juego esté delante."""
    KEYS = {1: 0x77, 2: 0x78}  # F8, F9

    def __init__(self, actions):
        self._actions, self._thread, self._id, self.ok = actions, None, None, False

    def start(self):
        if self._thread:
            return self.ok
        ready = threading.Event()
        self._thread = threading.Thread(target=self._listen, args=(ready,), daemon=True)
        self._thread.start()
        ready.wait(2)
        return self.ok

    def stop(self):
        if self._thread:
            ctypes.windll.user32.PostThreadMessageW(self._id, 0x0012, 0, 0)  # WM_QUIT
            self._thread.join(2)
            self._thread = None

    def _listen(self, ready):
        user32, message = ctypes.windll.user32, wintypes.MSG()
        self._id = ctypes.windll.kernel32.GetCurrentThreadId()
        user32.PeekMessageW(ctypes.byref(message), None, 0, 0, 0)  # crea la cola de mensajes
        self.ok = all([user32.RegisterHotKey(None, i, 0x4000, vk) for i, vk in self.KEYS.items()])
        ready.set()
        while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if message.message == 0x0312:
                self._actions[message.wParam]()
        for i in self.KEYS:
            user32.UnregisterHotKey(None, i)

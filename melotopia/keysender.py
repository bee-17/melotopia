# Melotopia. © 2026 bee-17. Todos los derechos reservados.
"""Envío de teclas en Windows y detección de la ventana activa."""
import ctypes
import os
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
kernel32.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                ctypes.POINTER(wintypes.DWORD))

GAME_EXE = "xdt.exe"  # así se llama el ejecutable de Heartopia

# Posición física de cada tecla (teclado estadounidense): sirve aunque Windows esté en español.
SCANCODES = {}
for first, row in ((0x02, "1234567890-="), (0x10, "qwertyuiop[]"), (0x1E, "asdfghjkl;"), (0x2C, "zxcvbnm,./")):
    SCANCODES.update({key: first + i for i, key in enumerate(row)})


class _Keyboard(ctypes.Structure):
    _fields_ = [("vk", wintypes.WORD), ("scan", wintypes.WORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]


class _Mouse(ctypes.Structure):  # solo para que la unión tenga el tamaño que Windows espera
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("data", wintypes.DWORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]


class _Union(ctypes.Union):
    _fields_ = [("ki", _Keyboard), ("mi", _Mouse)]


class _Input(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _Union)]


def send_key(key, down):
    flags = 0x0008 | (0 if down else 0x0002)  # SCANCODE | KEYUP
    event = _Input(1, _Union(ki=_Keyboard(0, SCANCODES[key], flags, 0, 0)))
    user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(_Input))



user32.SetWindowPos.argtypes = (wintypes.HWND, wintypes.HWND, *[ctypes.c_int] * 4, wintypes.UINT)


def keep_on_top(handle, on):
    """Ventana siempre visible. window.on_top de pywebview puede congelar la app desde otro hilo."""
    # NOSIZE | NOMOVE | NOACTIVATE | ASYNCWINDOWPOS
    user32.SetWindowPos(handle, -1 if on else -2, 0, 0, 0, 0, 0x4013)



def style_window(handle):
    """Barra de título morada con letras claras (Windows 11; en Windows 10 no cambia nada)."""
    for attribute, color in ((35, 0x9C4F6D), (36, 0xF2FAFF)):  # fondo y texto, en orden BGR
        value = wintypes.DWORD(color)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(wintypes.HWND(handle), attribute, ctypes.byref(value), 4)


def game_is_active():
    """True solo si la ventana que tienes delante es Heartopia."""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), ctypes.byref(pid))
    handle = kernel32.OpenProcess(0x1000, False, pid.value)
    if not handle:
        return False
    try:
        buffer, size = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        if not kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return False
        return os.path.basename(buffer.value).lower() == GAME_EXE
    finally:
        kernel32.CloseHandle(handle)

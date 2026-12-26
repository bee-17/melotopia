# Melotopia 🎵🐱

**Creado por bee-17** · [Página y descarga](https://bee-17.github.io/melotopia) · [English page](https://bee-17.github.io/melotopia/en/)

App de escritorio que adapta canciones MIDI a los instrumentos de Heartopia, que tienen entre 8 y 37 teclas, **sin perder la melodía**.

![Melotopia tocando Noche de paz en el piano](docs/arreglo.png)

## El problema

Un MIDI puede traer una orquesta entera. Si se toca todo junto en 15 teclas, el acompañamiento cae encima de la melodía y la canción deja de reconocerse. Melotopia hace un arreglo distinto para cada instrumento.

## Qué hace

- **Arreglo automático** para 9 instrumentos: piano, violín, flauta dulce, flauta china, ocarina, laúd, tambor de lengua, concha y cajón.
- **Comparación** entre la canción original y el arreglo, sin abrir el juego.
- **Parecido por instrumento**, para saber dónde suena mejor cada canción.
- **Modo banda:** reparte la canción entre 2 y 6 músicos, todos en el mismo tono.
- **Miniatura** siempre visible para tocar en el juego, con F8 (tocar o pausar) y F9 (reiniciar).
- **Tarjeta** en PNG para compartir el arreglo.
- **Español e inglés**, con un botón para cambiar.

| Modo banda | Tarjeta |
|---|---|
| ![Banda de violín, piano y cajón](docs/banda.png) | <img src="docs/tarjeta.png" alt="Tarjeta para compartir" width="300"> |

<img src="docs/miniatura.png" alt="Miniatura para usar sobre el juego" width="380">

## Cómo funciona el arreglo

1. **Separa las partes** del MIDI y puntúa cuál parece llevar la melodía, según su registro, su continuidad y su nombre. Se puede corregir a mano.
2. **Extrae la melodía**, siguiendo la voz más aguda.
3. **Prueba 97 transposiciones** y elige la que pone más melodía en teclas que existen.
4. **Agrega el fondo solo por debajo de la melodía.** Lo que estorba se descarta.
5. **Evita choques:** suelta cada tecla antes de repetirla.

En modo banda, todos los instrumentos comparten el tono y cada uno busca su mejor octava. Los músicos entran juntos en el siguiente :00 o :30 del reloj de la PC.

## Instalación

**La forma fácil:** descarga [Melotopia.exe](https://github.com/bee-17/melotopia/releases/latest/download/Melotopia.exe) y ábrelo. No necesita instalación ni Python.

**Desde el código:**

Necesitas Windows 10 u 11 y Python 3.10 o superior.

1. Descarga el proyecto.
2. Abre `Melotopia.bat`. La primera vez instala lo necesario.

O desde la terminal:

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```

## Tecnologías

- **Python** y **mido** para leer los MIDI y hacer el arreglo.
- **pywebview** con **HTML, CSS y JavaScript**, sin frameworks, para la interfaz.
- **Web Audio** para la escucha previa y **Canvas** para la partitura y la tarjeta.
- **API de Windows** (`ctypes`) para las teclas y los atajos.

## Estructura

| Ruta | Contenido |
|---|---|
| `melotopia/song.py` | Lectura del MIDI: partes, tempo y duración de las notas |
| `melotopia/arranger.py` | Arreglo para un instrumento |
| `melotopia/band.py` | Reparto entre la banda |
| `melotopia/game.py` | Reproducción dentro del juego y atajos |
| `melotopia/instruments/` | Un `.json` por instrumento |
| `web/` | Interfaz, sintetizador y tarjeta |
| `docs/` | Página web y capturas; la demo se genera con `tools/build_page.py` |
| `tools/make_christmas.py` | Genera los villancicos de `songs/` |
| `tests/` | Pruebas |

Para agregar un instrumento, crea otro `.json` en `melotopia/instruments/`.

## Crear el .exe

```bash
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python tools\build_exe.py
```

Queda en `dist/Melotopia.exe`.

## Pruebas

```bash
.venv\Scripts\python -m unittest
```

## Limitaciones

- La melodía sugerida puede fallar en canciones con muchas partes.
- La escucha previa usa sonidos aproximados, no los del juego.
- La sincronización de la banda depende del reloj de cada PC y de la conexión. Todavía no se ha probado con varias PC a la vez.

## Aviso

Es un proyecto de fans, sin relación con los creadores de Heartopia. Automatizar teclas puede ir contra las reglas del juego y costarte la cuenta; úsalo bajo tu responsabilidad. Melotopia solo envía teclas mientras el juego está en primer plano, no modifica sus archivos ni su memoria, y no intenta ocultarse. La escucha previa no interactúa con el juego.

## Autoría y licencia

© 2026 bee-17. Todos los derechos reservados. El código se publica como muestra de portafolio: puedes verlo y probarlo, pero no copiarlo, modificarlo ni redistribuirlo sin permiso. Detalles en [LICENSE](LICENSE).

## Créditos

- Villancicos de dominio público, transcritos para este proyecto.
- Tipografía [Quicksand](https://fonts.google.com/specimen/Quicksand), con licencia SIL OFL.

## Ayuda e ideas

¿Algo falló o quieres proponer algo? [Escríbeme por este formulario](https://forms.gle/ws8mGVj6bJdcxaKa9).

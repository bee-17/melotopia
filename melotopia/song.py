# Melotopia. © 2026 bee-17. Todos los derechos reservados.
"""Lee un MIDI conservando sus partes separadas y la duración real de cada nota."""
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import mido

DRUM_CHANNEL = 9
FAMILIES = ["Piano", "Campanas", "Órgano", "Guitarra", "Bajo", "Cuerdas", "Coro", "Metales",
            "Vientos", "Flauta", "Sintetizador", "Ambiente", "Efectos", "Étnico", "Percusión", "Efectos"]


@dataclass(frozen=True)
class Note:
    start: float
    duration: float
    pitch: int
    velocity: int = 80

    @property
    def end(self):
        return self.start + self.duration


@dataclass
class Part:
    id: str
    name: str
    is_drum: bool
    program: int
    notes: list = field(default_factory=list)


@dataclass
class Song:
    title: str
    parts: list
    length: float


def _tempo_map(mid):
    """Función ticks -> segundos que respeta los cambios de tempo de cualquier pista."""
    changes = {0: 500_000}
    for track in mid.tracks:
        tick = 0
        for msg in track:
            tick += msg.time
            if msg.type == "set_tempo":
                changes[tick] = msg.tempo
    ticks = sorted(changes)
    seconds = [0.0]
    for a, b in zip(ticks, ticks[1:]):
        seconds.append(seconds[-1] + mido.tick2second(b - a, mid.ticks_per_beat, changes[a]))

    def convert(tick):
        i = bisect_right(ticks, tick) - 1
        return seconds[i] + mido.tick2second(tick - ticks[i], mid.ticks_per_beat, changes[ticks[i]])
    return convert


def load_song(path):
    path = Path(path)
    mid = mido.MidiFile(str(path), clip=True)
    to_seconds = _tempo_map(mid)
    parts = []
    for index, track in enumerate(mid.tracks):
        tick = 0
        programs, notes, sounding = {}, defaultdict(list), defaultdict(list)
        for msg in track:
            tick += msg.time
            if msg.type == "program_change":
                programs.setdefault(msg.channel, msg.program)
            elif msg.type == "note_on" and msg.velocity > 0:
                sounding[msg.channel, msg.note].append((tick, msg.velocity))
            elif msg.type in ("note_on", "note_off") and sounding[msg.channel, msg.note]:
                start, velocity = sounding[msg.channel, msg.note].pop(0)
                a, b = to_seconds(start), to_seconds(tick)
                notes[msg.channel].append(Note(a, max(b - a, 0.05), msg.note, velocity))
        for (channel, pitch), pending in sounding.items():  # notas que nunca se soltaron
            notes[channel] += [Note(to_seconds(t), 0.25, pitch, v) for t, v in pending]
        for channel, found in sorted(notes.items()):
            if not found:
                continue
            drum, program = channel == DRUM_CHANNEL, programs.get(channel, 0)
            family = "Percusión" if drum else FAMILIES[program // 8]
            parts.append(Part(f"{index}-{channel}", track.name.strip() or f"{family} {len(parts) + 1}",
                              drum, program, sorted(found, key=lambda n: (n.start, n.pitch))))
    if not parts:
        raise ValueError("Este archivo no tiene notas.")
    return Song(path.stem.replace("_", " "), parts, max(n.end for p in parts for n in p.notes))

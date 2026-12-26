# Melotopia. © 2026 bee-17. Todos los derechos reservados.
"""Adapta una canción a un instrumento con pocas teclas, protegiendo la melodía.

1. Se extrae la melodía de las partes elegidas (la voz más aguda).
2. Se busca la transposición con la que más melodía cae en teclas que existen.
3. El fondo solo entra si cabe por debajo de la melodía; si estorba, se descarta.
"""
from bisect import bisect_right

from .instruments_loader import layout_keys

LEAD, BACK, MUTE = "melodia", "fondo", "silencio"
CHORD_WINDOW = 0.03   # notas tan juntas se consideran un acorde
MIN_GAP = 0.03        # tiempo para soltar una tecla antes de repetirla
MIN_PRESS = 0.05
LEAD_WORDS = ("melod", "lead", "vocal", "voice", "voz", "theme", "solo", "sing")

# Sonidos General MIDI -> golpes del cajón, según el sonido medido de cada tecla en el juego.
PAD_NOTES = {
    "i": (36, 35, 64),                      # grave y largo (72 Hz): bombo
    "l": (41, 43),                          # grave y corto (80 Hz)
    "u": (45, 47, 48, 50, 60, 61, 62, 63),  # medio, redondo (156 Hz): tambores
    "y": (38, 40),                          # golpe lleno: caja
    "o": (37, 39, 56, 75, 76, 77),          # seco, de madera
    "h": (42, 54, 69, 70),                  # toque agudo: platillo cerrado
    "k": (44, 51, 53, 59),                  # casi igual que H
    "j": (46, 49, 52, 55, 57),              # el más brillante: platillo abierto
}
DRUM_PADS = {note: pad for pad, notes in PAD_NOTES.items() for note in notes}


def _group(notes):
    group = []
    for note in sorted(notes, key=lambda n: (n.start, -n.pitch)):
        if group and note.start - group[0].start > CHORD_WINDOW:
            yield group
            group = []
        group.append(note)
    if group:
        yield group


def extract_melody(notes):
    """Voz superior, ignorando notas graves que entran mientras la melodía aún suena."""
    melody = []
    for chord in _group(notes):
        top = max(chord, key=lambda n: n.pitch)
        if melody:
            last = melody[-1]
            if last.end - top.start > 0.08 and last.pitch - top.pitch > 7:
                continue
        melody.append(top)
    return melody


def _lead_score(part, length):
    if part.is_drum:
        return float("-inf")
    mean = sum(n.pitch for n in part.notes) / len(part.notes)
    chords = sum(1 for _ in _group(part.notes))
    coverage = min(1.0, sum(n.duration for n in extract_melody(part.notes)) / max(length, 1))
    score = 2 * coverage + chords / len(part.notes) + min(chords / max(length, 1), 2) / 2
    score -= abs(mean - 74) / 12
    if any(word in part.name.lower() for word in LEAD_WORDS):
        score += 1.5
    if 32 <= part.program <= 39:
        score -= 2
    return score


def suggest_roles(song):
    best = max(song.parts, key=lambda p: _lead_score(p, song.length))
    return {p.id: LEAD if p is best and not p.is_drum else MUTE if p.is_drum else BACK
            for p in song.parts}


def best_shift(melody, background, pitches):
    """Semitonos que hay que mover la canción para perder lo menos posible."""
    classes = {p % 12 for p in pitches}
    weights = {}
    for n in melody:
        weights[n.pitch] = weights.get(n.pitch, 0) + min(n.duration, 1) + 0.1
    total = sum(weights.values()) or 1
    back = {}
    for n in background:
        back[n.pitch % 12] = back.get(n.pitch % 12, 0) + 1
    back_total = sum(back.values()) or 1

    def score(shift):
        lead = sum(w * (1 if p + shift in pitches else 0.5 if (p + shift) % 12 in classes else 0)
                   for p, w in weights.items()) / total
        rest = sum(c for p, c in back.items() if (p + shift) % 12 in classes) / back_total
        return lead + 0.15 * rest - 0.0005 * abs(shift)
    return max(range(-48, 49), key=score)


def _place_lead(pitch, previous, pitches):
    """Altura disponible para una nota de melodía: (altura, se conserva la nota)."""
    if pitch in pitches:
        return pitch, True
    same = [p for p in pitches if p % 12 == pitch % 12]
    if same:
        near = pitch if previous is None else (pitch + 2 * previous) / 3
        return min(same, key=lambda p: abs(p - near)), True
    low, high = min(pitches), max(pitches)
    while pitch < low - 1:
        pitch += 12
    while pitch > high + 1:
        pitch -= 12
    return min(pitches, key=lambda p: (abs(p - pitch), p)), False


def _clean(events):
    """Evita que una misma tecla se pise a sí misma. La melodía tiene prioridad."""
    result, last = [], {}
    for event in sorted(events, key=lambda e: (e["t"], e["role"] != LEAD)):
        previous = last.get(event["key"])
        if previous:
            free = event["t"] - MIN_GAP - previous["t"]
            if free < MIN_PRESS:
                if event["role"] == LEAD and previous["role"] == BACK:
                    result.remove(previous)
                else:
                    continue
            else:
                previous["d"] = min(previous["d"], free)
        last[event["key"]] = event
        result.append(event)
    for event in result:
        event["t"], event["d"] = round(event["t"], 4), round(event["d"], 4)
    return result


def _arrange_drums(song):
    events = [{"t": n.start, "d": 0.08, "key": DRUM_PADS[n.pitch], "pitch": None, "role": LEAD}
              for p in song.parts if p.is_drum for n in p.notes if n.pitch in DRUM_PADS]
    return {"events": _clean(events), "shift": 0, "exact": None, "kept": None, "back": 0}


def is_ready(song, pitches):
    return (len(song.parts) == 1 and song.parts[0].name.startswith("Melotopia: ")
            and all(n.pitch in pitches for n in song.parts[0].notes))


def similarity(song, roles, layout):
    """De 0 a 100, cuánto se parece la melodía en este instrumento. None si no puede tocarla."""
    result = arrange(song, roles, layout, 0)
    if not layout_keys(layout):
        return 100 if result["events"] else None
    if result["kept"] is None:
        return None
    return round(0.7 * result["kept"] + 0.3 * result["exact"])


def arrange(song, roles, layout, density=1, shift=None):
    """density: 0 = solo melodía; 1 o 2 = notas de fondo permitidas a la vez."""
    keys = layout_keys(layout)
    if not keys:
        return _arrange_drums(song)
    pitches = set(keys)
    if shift is None and is_ready(song, pitches):  # parte de banda guardada: se toca tal cual
        events = [{"t": n.start, "d": n.duration, "key": keys[n.pitch], "pitch": n.pitch, "role": LEAD}
                  for n in song.parts[0].notes]
        return {"events": _clean(events), "shift": 0, "exact": 100, "kept": 100, "back": 0}
    chosen = {LEAD: [], BACK: []}
    for part in song.parts:
        role = roles.get(part.id, MUTE)
        if role in chosen and not part.is_drum:
            chosen[role] += part.notes
    melody = extract_melody(chosen[LEAD])
    used = {id(n) for n in melody}
    background = chosen[BACK] + [n for n in chosen[LEAD] if id(n) not in used]
    if shift is None:
        shift = best_shift(melody or background, background, pitches)

    events, line, previous, exact, kept = [], [], None, 0, 0
    for n in melody:
        target = n.pitch + shift
        placed, same_note = _place_lead(target, previous, pitches)
        exact += placed == target
        kept += same_note
        previous = placed
        line.append((n.start, n.end, placed))
        events.append({"t": n.start, "d": n.duration, "key": keys[placed], "pitch": placed, "role": LEAD})

    starts = [s for s, _, _ in line]
    back_count = 0
    for chord in _group(background) if density else ():
        now = chord[0].start
        i = bisect_right(starts, now + CHORD_WINDOW) - 1
        near = [line[j][2] for j in (i, i + 1) if 0 <= j < len(line)
                and line[j][0] < now + 0.25 and line[j][1] > now - 0.25]
        ceiling = min(near) - 3 if near else max(pitches)
        placed = set()
        # primero el bajo, que sostiene la armonía; luego las voces de arriba
        for n in [chord[-1]] + chord[:-1]:
            target = n.pitch + shift
            options = [p for p in pitches if p % 12 == target % 12 and p <= ceiling]
            if len(placed) >= density:
                break
            if not options:
                continue
            pitch = min(options, key=lambda p: abs(p - target))
            if pitch not in placed:
                placed.add(pitch)
                events.append({"t": n.start, "d": n.duration, "key": keys[pitch], "pitch": pitch, "role": BACK})
        back_count += len(placed)
    count = len(melody) or 1
    return {"events": _clean(events), "shift": shift, "exact": round(100 * exact / count) if melody else None,
            "kept": round(100 * kept / count) if melody else None, "back": back_count}

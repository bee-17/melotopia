# Melotopia. © 2026 bee-17. Todos los derechos reservados.
"""Reparte una canción entre varios instrumentos, todos en el mismo tono."""
from pathlib import Path

import mido

from .arranger import (BACK, LEAD, MUTE, PAD_NOTES, _arrange_drums, _clean, _group, _lead_score, _place_lead,
                       extract_melody)
from .instruments_loader import layout_keys

VOICES = {"piano37": 3}  # notas a la vez al acompañar; el resto de teclados toca una
READY = "Melotopia: "


def _mean(notes):
    return sum(n.pitch for n in notes) / len(notes)


def _split(notes):
    """Separa una parte con acordes en voz de arriba y resto."""
    top = extract_melody(notes)
    used = {id(n) for n in top}
    return top, [n for n in notes if id(n) not in used]


def _lines(song, roles, wanted):
    """La melodía y hasta `wanted` líneas de acompañamiento, de más a menos importante."""
    pitched = [p for p in song.parts if not p.is_drum and roles.get(p.id, MUTE) != MUTE]
    lead = [n for p in pitched if roles[p.id] == LEAD for n in p.notes]
    melody, rest = _split(lead)
    others = sorted((p for p in pitched if roles[p.id] == BACK), key=lambda p: -_lead_score(p, song.length))
    lines, seen = [], {(round(n.start, 2), n.pitch) for n in melody}
    for notes in [p.notes for p in others] + [rest]:
        fresh = [n for n in notes if (round(n.start, 2), n.pitch) not in seen]
        if len(fresh) > 0.2 * len(notes):  # las copias de otra parte no aportan nada
            seen.update((round(n.start, 2), n.pitch) for n in fresh)
            lines.append(fresh)
    while lines and len(lines) < wanted:
        big = max(lines, key=len)
        parts = [p for p in _split(big) if p]
        if len(parts) < 2:
            break
        i = lines.index(big)
        lines[i:i + 1] = parts
    return melody, lines


def _fit(notes, shift, pitches):
    classes = {p % 12 for p in pitches}
    return sum(1 if n.pitch + shift in pitches else 0.5 if (n.pitch + shift) % 12 in classes else 0
               for n in notes) / max(len(notes), 1)


def _play(notes, shift, keys, voices, is_lead):
    pitches, events, previous, kept = set(keys), [], None, 0
    for chord in _group(notes):
        chosen = chord[:1] if voices == 1 else ([chord[-1]] + chord[:-1])[:voices]
        placed = set()
        for n in chosen:
            pitch, same = _place_lead(n.pitch + shift, previous if voices == 1 else None, pitches)
            kept += same
            if (same or is_lead) and pitch not in placed:
                placed.add(pitch)
                previous = pitch
                events.append({"t": n.start, "d": n.duration, "key": keys[pitch], "pitch": pitch, "role": LEAD})
    return _clean(events), kept


def _beat(song, notes):
    drums = _arrange_drums(song)["events"]
    if drums or not notes:
        return drums
    # sin percusión en el archivo: el cajón marca las notas más graves
    low = _mean(notes)
    return _clean([{"t": c[0].start, "d": .08, "key": "i", "pitch": None, "role": LEAD}
                   for c in _group(notes) if c[-1].pitch <= low])


def arrange_band(song, roles, layouts, leader=0):
    """layouts: distribución de cada músico. Devuelve los eventos de cada uno, en el mismo orden."""
    tonal = [i for i, lay in enumerate(layouts) if layout_keys(lay)]
    if tonal and leader not in tonal:
        leader = tonal[0]
    helpers = [i for i in tonal if i != leader]
    melody, lines = _lines(song, roles, len(helpers))
    assigned = {leader: melody} if tonal else {}
    # el piano toma lo más grave y también las líneas que sobran
    helpers.sort(key=lambda i: layouts[i]["id"] in VOICES)
    chosen = sorted(lines[:len(helpers)], key=lambda n: -_mean(n))
    assigned.update(zip(helpers, chosen))
    if helpers and layouts[helpers[-1]]["id"] in VOICES and helpers[-1] in assigned:
        assigned[helpers[-1]] = [n for line in [assigned[helpers[-1]]] + lines[len(helpers):] for n in line]

    keys = {i: layout_keys(layouts[i]) for i in tonal}

    def octave(i, tone):
        return max((tone + 12 * k for k in range(-4, 5)),
                   key=lambda s: (_fit(assigned[i], s, set(keys[i])), -abs(s)))

    def total(tone):
        return sum((3 if i == leader else 1) * _fit(notes, octave(i, tone), set(keys[i]))
                   for i, notes in assigned.items()) - 0.001 * abs(tone)
    tone = max(range(-6, 6), key=total) if assigned else 0

    every = [n for p in song.parts if not p.is_drum for n in p.notes]
    members = []
    for i, lay in enumerate(layouts):
        if i not in tonal:
            events, kept, amount = _beat(song, every), 0, 0
        else:
            notes = assigned.get(i, [])
            voices = 1 if i == leader else VOICES.get(lay["id"], 1)
            events, kept = _play(notes, octave(i, tone), keys[i], voices, i == leader) if notes else ([], 0)
            amount = len(notes)
        members.append({"events": events, "kept": round(100 * kept / amount) if i == leader and amount else None})
    return {"tone": tone, "leader": leader, "members": members}


def save_part(events, name, path):
    """Guarda la parte de un músico como MIDI ya arreglado."""
    mid = mido.MidiFile(ticks_per_beat=480)
    track = mido.MidiTrack([mido.MetaMessage("track_name", name=READY + name),
                             mido.MetaMessage("copyright", text="Arreglo hecho con Melotopia, de bee-17")])
    mid.tracks.append(track)
    raw = []
    for e in events:
        drum = e["pitch"] is None
        note, channel = (PAD_NOTES[e["key"]][0], 9) if drum else (e["pitch"], 0)
        raw += [(round(e["t"] * 960), 1, note, channel), (round((e["t"] + e["d"]) * 960), 0, note, channel)]
    last = 0
    for tick, on, note, channel in sorted(raw):  # 480 pulsos por negra a 120 = 960 por segundo
        track.append(mido.Message("note_on" if on else "note_off", channel=channel, note=note, time=tick - last))
        last = tick
    path = Path(path)
    base, count = path.stem, 2
    while path.exists():
        path = path.with_name(f"{base} ({count}).mid")
        count += 1
    mid.save(path)
    return path

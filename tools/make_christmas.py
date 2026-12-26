# Melotopia. © 2026 bee-17. Todos los derechos reservados.
"""Escribe villancicos de dominio público como MIDI, en Do mayor (solo teclas blancas).

Uso: python tools/make_christmas.py [carpeta]
Crea la versión completa y otra con solo la melodía, para instrumentos de 15 teclas.
"""
import re
import sys
from pathlib import Path

import mido

TPB = 480
STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
CHORDS = {"C": (48, 60, 64, 67), "F": (53, 60, 65, 69), "G": (43, 59, 62, 67),
          "Am": (45, 60, 64, 69), "Dm": (50, 62, 65, 69), "Em": (52, 59, 64, 67)}

# nota+octava:pulsos
JINGLE_VERSE = """G4:1 E5:1 D5:1 C5:1 G4:3 G4:.5 G4:.5 G4:1 E5:1 D5:1 C5:1 A4:4
A4:1 F5:1 E5:1 D5:1 B4:4 G5:1 G5:1 F5:1 D5:1 E5:4
G4:1 E5:1 D5:1 C5:1 G4:4 G4:1 E5:1 D5:1 C5:1 A4:3 A4:1
A4:1 F5:1 E5:1 D5:1 G5:1 G5:1 G5:1 G5:1 A5:1 G5:1 F5:1 D5:1 C5:2 G5:2"""
JINGLE_A = """E5:1 E5:1 E5:2 E5:1 E5:1 E5:2 E5:1 G5:1 C5:1.5 D5:.5 E5:4
F5:1 F5:1 F5:1.5 F5:.5 F5:1 E5:1 E5:1 E5:.5 E5:.5 """
JINGLE_CHORUS = JINGLE_A + "E5:1 D5:1 D5:1 E5:1 D5:2 G5:2 " + JINGLE_A + "G5:1 G5:1 F5:1 D5:1 C5:4"
SILENT = """G4:1.5 A4:.5 G4:1 E4:3 G4:1.5 A4:.5 G4:1 E4:3 D5:2 D5:1 B4:3 C5:2 C5:1 G4:3
A4:2 A4:1 C5:1.5 B4:.5 A4:1 G4:1.5 A4:.5 G4:1 E4:3 A4:2 A4:1 C5:1.5 B4:.5 A4:1 G4:1.5 A4:.5 G4:1 E4:3
D5:2 D5:1 F5:1.5 D5:.5 B4:1 C5:3 E5:3 C5:1 G4:1 E4:1 G4:1.5 F4:.5 D4:1 C4:3 C4:3"""
WISH = """G4:1 C5:1 C5:.5 D5:.5 C5:.5 B4:.5 A4:1 A4:1 A4:1 D5:1 D5:.5 E5:.5 D5:.5 C5:.5 B4:1 G4:1 G4:1
E5:1 E5:.5 F5:.5 E5:.5 D5:.5 C5:1 A4:1 G4:.5 G4:.5 A4:1 D5:1 B4:1 C5:2
G4:1 C5:1 C5:1 C5:1 B4:2 B4:1 C5:1 B4:1 A4:1 G4:2 D5:1 E5:1 D5:1 C5:1 G5:1 G4:1 G4:.5 G4:.5 A4:1 D5:1 B4:1 C5:2"""
JOY = """C6:1 B5:.75 A5:.25 G5:1.5 F5:.5 E5:1 D5:1 C5:1.5 G5:.5 A5:1.5 A5:.5 B5:1.5 B5:.5 C6:1.5 C6:.5
C6:.5 B5:.5 A5:.5 G5:.5 G5:.75 F5:.25 E5:.5 C6:.5 C6:.5 B5:.5 A5:.5 G5:.5 G5:.75 F5:.25 E5:.5 E5:.5
E5:.5 E5:.5 E5:.5 E5:.25 F5:.25 G5:1.5 F5:.25 E5:.25 D5:.5 D5:.5 D5:.5 D5:.25 E5:.25 F5:1.5 E5:.25 D5:.25
C5:.5 C6:1 A5:.5 G5:.75 F5:.25 E5:.5 F5:.5 E5:1 D5:1 C5:2"""
SONGS = [
    ("Jingle Bells", 176, 4, 0, JINGLE_VERSE + " " + JINGLE_CHORUS,
     "C C C F Dm G G C C C C F Dm G G C C C C C F C G G C C C C F C G C", 1),
    ("Noche de paz", 92, 3, 0, SILENT, "C C C C G G C C F F C C F F C C G G C C C G C C", 2),
    ("We Wish You a Merry Christmas", 150, 3, 1, WISH, "C F Dm G Em Am G C C G F G C C G C", 2),
    ("Joy to the World", 92, 2, 0, JOY, "C C G C F G C C C C C C C G G C C G C", 2),
]


def parse(text):
    for name, octave, beats in re.findall(r"([A-G])(\d):([\d.]+)", text):
        yield STEPS[name] + 12 * (int(octave) + 1), float(beats)


def build(bpm, meter, pickup, melody, chords, repeat, full):
    tracks = {"Melodía": (0, 10, []), "Acompañamiento": (1, 0, []), "Cascabeles": (9, 0, [])}
    lead, back, bells = (t[2] for t in tracks.values())
    notes, bars = list(parse(melody)), chords.split()
    beats = sum(b for _, b in notes)
    assert pickup + meter * len(bars) - beats in (0, pickup), (beats, len(bars) * meter)
    size = meter * len(bars)
    for r in range(repeat):
        pos = r * size
        for pitch, length in notes:
            lead.append((pos, length * .92, pitch, 100))
            pos += length
        for i, chord in enumerate(bars):
            start = pickup + r * size + i * meter
            bass, *rest = CHORDS[chord]
            back.append((start, 1, bass, 62))
            for beat in range(1, meter):
                if meter == 3 or beat % 2:
                    back += [(start + beat, .8, p, 50) for p in rest]
                else:
                    back.append((start + beat, .9, bass, 56))
            bells.append((start, .2, 36, 70))
            bells += [(start + b, .2, 42, 55) for b in range(1, meter)]
    mid = mido.MidiFile(ticks_per_beat=TPB)
    for name, (channel, program, found) in list(tracks.items())[:None if full else 1]:
        track = mido.MidiTrack([mido.MetaMessage("track_name", name=name)])
        if name == "Melodía":
            track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))
            track.append(mido.MetaMessage("time_signature", numerator=meter, denominator=4))
        track.append(mido.Message("program_change", channel=channel, program=program))
        raw = [x for s, d, p, v in found for x in ((round(s * TPB), 1, p, v), (round((s + d) * TPB), 0, p, 0))]
        last = 0
        for tick, on, pitch, velocity in sorted(raw):
            track.append(mido.Message("note_on" if on else "note_off", channel=channel, note=pitch,
                                      velocity=velocity, time=tick - last))
            last = tick
        mid.tracks.append(track)
    return mid


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parents[1] / "songs"
    folder.mkdir(parents=True, exist_ok=True)
    for title, *data in SONGS:
        build(*data, full=True).save(folder / f"{title}.mid")
        build(*data, full=False).save(folder / f"{title} (solo melodia).mid")
        print("Creado:", title)

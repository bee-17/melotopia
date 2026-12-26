# Melotopia. © 2026 bee-17. Todos los derechos reservados.
import unittest
from pathlib import Path

from melotopia.arranger import BACK, LEAD, arrange, extract_melody, suggest_roles
from melotopia.instruments_loader import layout_keys, load_instruments
from melotopia.song import Note, Part, Song, load_song

SONGS = Path(__file__).parents[1] / "songs"
INSTRUMENTS = load_instruments()


def layout(instrument, index=0):
    return INSTRUMENTS[instrument]["layouts"][index]


def song(*parts):
    parts = [Part(str(i), name, name == "drums", 0, notes) for i, (name, notes) in enumerate(parts)]
    return Song("x", parts, max(n.end for p in parts for n in p.notes))


class ArrangerTest(unittest.TestCase):
    def test_layouts_have_no_repeated_keys(self):
        for instrument in INSTRUMENTS.values():
            for lay in instrument["layouts"]:
                keys = [k for row in lay["rows"] for k, _ in row]
                self.assertEqual(len(keys), len(set(keys)), lay["id"])
        self.assertEqual(sorted(layout_keys(layout("piano"))), list(range(48, 85)))

    def test_transposes_to_white_keys(self):
        scale = [Note(i, .9, 61 + s) for i, s in enumerate((0, 2, 4, 5, 7, 9, 11, 12))]
        result = arrange(song(("melody", scale)), {"0": LEAD}, layout("violin"))
        self.assertEqual(result["exact"], 100)
        pitches = [e["pitch"] for e in result["events"]]
        self.assertEqual([b - a for a, b in zip(pitches, pitches[1:])], [2, 2, 1, 2, 2, 2, 1])

    def test_background_never_covers_melody(self):
        for name in ("piano", "laud"):
            for file in SONGS.glob("*.mid"):
                s = load_song(file)
                events = arrange(s, suggest_roles(s), layout(name), density=2)["events"]
                lead = {e["t"]: e["pitch"] for e in events if e["role"] == LEAD}
                for e in events:
                    if e["role"] == BACK and e["t"] in lead:
                        self.assertLess(e["pitch"], lead[e["t"]])

    def test_same_key_never_overlaps(self):
        for file in SONGS.glob("*.mid"):
            s = load_song(file)
            last = {}
            for e in arrange(s, suggest_roles(s), layout("piano"), density=2)["events"]:
                self.assertGreaterEqual(e["t"], last.get(e["key"], 0) - 1e-3)
                last[e["key"]] = e["t"] + e["d"]

    def test_drums_use_the_matching_pad(self):
        beat = [Note(i, .1, n) for i, n in enumerate((36, 38, 42, 46))]  # bombo, caja, platillos
        events = arrange(song(("drums", beat)), {}, layout("cajon"))["events"]
        self.assertEqual("".join(e["key"] for e in events), "iyhj")

    def test_melody_is_top_voice(self):
        notes = [Note(0, 1, 48), Note(0, 1, 72), Note(.5, .2, 50), Note(1, 1, 74)]
        self.assertEqual([n.pitch for n in extract_melody(notes)], [72, 74])

    def test_carols_are_exact_and_drums_go_to_cajon(self):
        for file in SONGS.glob("*.mid"):
            s = load_song(file)
            roles = suggest_roles(s)
            self.assertEqual(roles[s.parts[0].id], LEAD)
            self.assertEqual(arrange(s, roles, layout("violin"), 0)["exact"], 100, file.name)
            if any(p.is_drum for p in s.parts):
                self.assertTrue(arrange(s, roles, layout("cajon"))["events"])


if __name__ == "__main__":
    unittest.main()

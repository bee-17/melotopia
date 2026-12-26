# Melotopia. © 2026 bee-17. Todos los derechos reservados.
import tempfile
import unittest
from pathlib import Path

from melotopia.api import Api, stored_path
from melotopia.arranger import arrange, suggest_roles
from melotopia.band import arrange_band
from melotopia.song import load_song

SONGS = [p for p in sorted((Path(__file__).parents[1] / "songs").glob("*.mid")) if "(solo" not in p.name]
MEMBERS = [["violin", "15x2"], ["piano", "piano37"], ["cajon", "pads8"]]


class BandTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.api = Api(Path(self.tmp.name) / "lib.json")

    def test_everyone_plays_in_the_same_key(self):
        for file in SONGS:
            song = load_song(file)
            band = arrange_band(song, suggest_roles(song), [self.api._layout(*m) for m in MEMBERS])
            self.assertTrue(all(m["events"] for m in band["members"]), file.name)
            self.assertEqual(band["members"][0]["kept"], 100)
            notes = [n for p in song.parts if not p.is_drum for n in p.notes]
            for member in band["members"][:2]:
                for e in member["events"]:
                    self.assertIn(e["pitch"] % 12, {(n.pitch + band["tone"]) % 12 for n in notes
                                                   if abs(n.start - e["t"]) < .001})

    def test_cajon_cannot_lead(self):
        song = load_song(SONGS[0])
        band = arrange_band(song, suggest_roles(song), [self.api._layout(*m) for m in MEMBERS], 2)
        self.assertEqual(band["leader"], 0)

    def test_saved_parts_play_the_same(self):
        path = stored_path(SONGS[0])
        roles = suggest_roles(load_song(SONGS[0]))
        expected = self.api.band(path, roles, MEMBERS, 0)["members"]
        for _ in range(2):  # la segunda vez no debe sobrescribir
            names = self.api._save_band(self.tmp.name, path, roles, MEMBERS, 0)
        self.assertEqual(len(list(Path(self.tmp.name).glob("*.mid"))), 6)
        for name, member, part in zip(names, MEMBERS, expected):
            song = load_song(Path(self.tmp.name) / name)
            got = arrange(song, suggest_roles(song), self.api._layout(*member), 2)["events"]
            self.assertEqual(len(got), len(part["events"]))
            self.assertLess(max(abs(a["t"] - b["t"]) for a, b in zip(got, part["events"])), .01)

    def test_included_songs_do_not_depend_on_the_folder(self):
        self.api._add([SONGS[0]])
        self.api._save()
        again = Api(self.api._file)
        self.assertEqual(len(again._paths), len(SONGS))
        self.assertTrue(all(p.startswith("incluida:") for p in again._paths))
        self.assertTrue(all("error" not in again.open_song(p) for p in again._paths))

    def test_ratings(self):
        ratings = self.api.ratings(stored_path(SONGS[0]), suggest_roles(load_song(SONGS[0])))
        self.assertEqual((ratings["piano"], ratings["cajon"]), (100, 100))


if __name__ == "__main__":
    unittest.main()

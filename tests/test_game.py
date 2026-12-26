# Melotopia. © 2026 bee-17. Todos los derechos reservados.
import time
import unittest

from melotopia.game import IDLE, WAITING, GamePlayer
from melotopia.instruments_loader import load_instruments
from melotopia.keysender import SCANCODES

EVENTS = [{"t": i * .1, "d": .08, "key": k} for i, k in enumerate("asdf")]


class GameTest(unittest.TestCase):
    def setUp(self):
        self.sent, self.active = [], True
        self.player = GamePlayer(lambda k, d: self.sent.append((k, d, time.perf_counter())), lambda: self.active, 0)
        self.addCleanup(self.player.pause)

    def held(self):
        return {k for k, _, _ in self.sent if sum(1 if d else -1 for x, d, _ in self.sent if x == k)}

    def test_plays_in_time_and_releases(self):
        self.player.load(EVENTS, .4)
        self.player.play()
        time.sleep(.7)
        downs = [(k, t) for k, d, t in self.sent if d]
        self.assertEqual("".join(k for k, _ in downs), "asdf")
        self.assertAlmostEqual(downs[-1][1] - downs[0][1], .3, delta=.04)
        self.assertEqual((self.held(), self.player.status, self.player.position), (set(), IDLE, 0))

    def test_silent_outside_the_game(self):
        self.active = False
        self.player.load(EVENTS, .4)
        self.player.play()
        time.sleep(.3)
        self.assertEqual((self.sent, self.player.status), ([], WAITING))

    def test_losing_focus_or_pausing_releases_keys(self):
        self.player.load([{"t": 0, "d": 5, "key": "a"}], 5)
        self.player.play()
        time.sleep(.15)
        self.assertEqual(self.held(), {"a"})
        self.active = False
        time.sleep(.2)
        self.assertEqual(self.held(), set())
        self.assertGreater(self.player.position, 0)
        self.player.pause()
        self.assertEqual(self.player.status, IDLE)

    def test_band_enters_on_the_clock(self):
        self.player.together = True
        self.player.load([{**e, "t": e["t"] * 3} for e in EVENTS], 1.2)
        self.player.play()
        at = self.player._at
        self.assertEqual(at % 30, 0)
        self.assertGreaterEqual(at - time.time(), 5)
        self.assertEqual(self.sent, [])
        self.player._at = time.time() - .4  # la banda ya pasó las dos primeras notas
        time.sleep(.75)
        self.assertEqual("".join(k for k, d, _ in self.sent if d), "df")

    def test_every_key_can_be_sent(self):
        for instrument in load_instruments().values():
            for layout in instrument["layouts"]:
                for row in layout["rows"]:
                    for key, _ in row:
                        self.assertIn(key, SCANCODES)


if __name__ == "__main__":
    unittest.main()

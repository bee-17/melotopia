# Melotopia. © 2026 bee-17. Todos los derechos reservados.
import re
import tempfile
import unittest
from pathlib import Path

from melotopia.api import Api
from melotopia.instruments_loader import load_instruments

WEB = Path(__file__).parents[1] / "web"


class Language(unittest.TestCase):
    def test_every_text_has_translation(self):
        known = set(re.findall(r'^  "([^"]+)": "', (WEB / "i18n.js").read_text(encoding="utf-8"), re.M))
        code = (WEB / "app.js").read_text(encoding="utf-8") + (WEB / "card.js").read_text(encoding="utf-8")
        used = set(re.findall(r'\bt\("([^"]+)"', code))
        self.assertGreater(len(used), 50)
        self.assertEqual(used - known, set())
        page = (WEB / "index.html").read_text(encoding="utf-8")
        labels = set(re.findall(r'aria-label="([^"]+)"', page))
        self.assertEqual(labels - known, set())

    def test_names_have_translation(self):
        for instrument in load_instruments().values():
            self.assertTrue(instrument["name_en"])
            self.assertTrue(all(layout["name_en"] for layout in instrument["layouts"]))

    def test_choice_is_remembered(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "lib.json"
            api = Api(file)
            self.assertIsNone(api.state()["language"])
            self.assertIn("Silent Night", [s["title"] for s in api.set_language("en")])
            again = Api(file)
            self.assertEqual(again.state()["language"], "en")
            self.assertIn("Noche de paz", [s["title"] for s in again.set_language("es")])


if __name__ == "__main__":
    unittest.main()

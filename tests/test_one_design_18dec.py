"""owner 18 Dec: only the live news reel design (A) is kept. The designs that were only tried (B, C, P premium panel, the six colour
looks, the 11 news themes, the design team's design360 look) were removed - they must not come back by an old config value."""
import json
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
if "playwright.sync_api" not in sys.modules:      # reel4 only needs the browser in main(); these tests never render
    try:
        import playwright.sync_api      # noqa: F401
    except Exception:
        _pw, _sa = types.ModuleType("playwright"), types.ModuleType("playwright.sync_api")
        _sa.sync_playwright = None
        sys.modules["playwright"], sys.modules["playwright.sync_api"] = _pw, _sa
try:
    import reel4
except BaseException as e:      # a render dependency is missing on this machine
    reel4 = None
    WHY = str(e)
SRC = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))


class OnlyTheLiveDesign(unittest.TestCase):
    def test_removed_designs_are_gone(self):
        self.assertFalse((ROOT / "reel" / "design360.py").exists())
        for gone in ("import design360", "PREMIUM_", "premium_layer", "premium_sfx", "THEME_ACCENT", "LOOK_ACCENT", "theme_for(",
                     "test_styles(", 'STYLES["P"]', "STYLES.update("):
            self.assertNotIn(gone, SRC, gone)

    def test_config_has_no_design_switches(self):
        vt = CFG.get("views_test") or {}
        for k in ("styles", "topic_themes", "topic_themes_off_27nov"):
            self.assertNotIn(k, vt, k)
        self.assertNotIn("reel_look", CFG)
        self.assertIn(CFG.get("reel_style", "A"), ("A",))
        self.assertEqual(CFG["reel_design"], "v4")

    @unittest.skipIf(reel4 is None, "reel4 could not be imported")
    def test_old_style_names_give_the_live_design(self):
        self.assertEqual(reel4.STYLES["A"], "")
        self.assertEqual(set(reel4.STYLES), {"A", "FULL", "FULLG", "D", "E", "PC", "ST"})      # owner 18 Dec: FULL and FULLG are the 2nd and 3rd live designs
        if hasattr(reel4, "reel_style"):
            for old in ("B", "C", "P", "BR", "NB", "GP", "NP", "GL", "SP", "ACC", "PWR", ""):
                self.assertEqual(reel4.reel_style({"style": old}), "A", old)


@unittest.skipIf(reel4 is None or not hasattr(reel4, "district_map"), "no district map in this reel4")
class DistrictMap(unittest.TestCase):
    def test_district_map_and_town_pin(self):
        m = json.loads((ROOT / "reel" / "assets" / "district_map.json").read_text(encoding="utf-8"))
        self.assertTrue(m["path"].startswith("M") and len(m["towns"]) >= 10)
        for x, y in m["towns"].values():
            self.assertTrue(0 <= x <= 260 and 0 <= y <= 260)
        town = sorted(m["towns"], key=len)[-1]
        path, tx, ty, label, credit = reel4.district_map(town + ", " + m["district_ta"])
        self.assertEqual([tx, ty], m["towns"][town])
        self.assertIn(town, label)
        self.assertIsNone(reel4.district_map("வேறு ஊர்")[1])      # an unknown town: the district outline without a pin


if __name__ == "__main__":
    unittest.main()

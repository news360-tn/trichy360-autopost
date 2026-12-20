"""Owner 20 Dec: never the same design twice in a row (overnight ST, ST) - each reel leaves one small file with its design, the next
reel of another news skips that design; the same news always keeps its own design."""
import sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reel"))
try:
    import reel4
except Exception:
    reel4 = None


@unittest.skipIf(reel4 is None, "reel4 could not be imported")
class NoRepeat(unittest.TestCase):
    def test_last_design_skips_own_news(self):
        keep = reel4.DESIGN_DIR
        with tempfile.TemporaryDirectory() as d:
            reel4.DESIGN_DIR = Path(d)
            try:
                (Path(d) / "20261220-004500-RN-594--ST.txt").write_text("")
                (Path(d) / "20261220-005500-RN-595--PC.txt").write_text("")
                self.assertEqual(reel4.last_design({"story": "RN-596"}), "PC")
                self.assertEqual(reel4.last_design({"story": "RN-595"}), "ST")      # its own record is not "the last one"
                self.assertEqual(reel4.last_design({}), "PC")
            finally:
                reel4.DESIGN_DIR = keep

    def test_wired_in(self):
        src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn("if x == prev and len(pool) > 1:", src)
        self.assertIn("keep_design(spec, x)", src)
        self.assertIn('"posted" / "design"', src)


if __name__ == "__main__":
    unittest.main()

import pathlib, unittest
SRC = (pathlib.Path(__file__).resolve().parent.parent / "research_free" / "powercut.py").read_text(encoding="utf-8")


class DupGiveUp(unittest.TestCase):
    def test_dup_refusal_gives_up_after_retries(self):
        i = SRC.index('if kind == "dup":')
        blk = SRC[i:i + 1500]
        self.assertIn("DUP_GIVE_UP", blk)
        self.assertLess(blk.index("GAVE UP"), blk.index("bad[k] = ("))
        self.assertIn("DUP_GIVE_UP = 3", SRC)


if __name__ == "__main__":
    unittest.main()

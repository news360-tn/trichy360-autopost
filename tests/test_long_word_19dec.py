"""Owner 19 Dec: one very long caption word must not run past the caption's
right edge into the like/share icons; the line font shrinks instead."""
import os, re, unittest

SRC = open(os.path.join(os.path.dirname(__file__), '..', 'reel', 'reel4.py'), encoding='utf-8').read()


class LongWordFit(unittest.TestCase):
    def test_word_width_fit_present(self):
        self.assertIn('one very long word shrinks the line', SRC)
        line = [l for l in SRC.splitlines() if 'one very long word shrinks the line' in l][0]
        self.assertIn("querySelectorAll('.ph')", line)
        self.assertIn('offsetLeft+s.offsetWidth', line)
        self.assertIn('paddingRight', line)
        self.assertIn('fs>40', line)

    def test_runs_after_height_fit(self):
        a = SRC.index("document.querySelectorAll('.ph').forEach(e=>fitEl(e,200,58))")
        b = SRC.index('one very long word shrinks the line')
        self.assertLess(a, b)


if __name__ == '__main__':
    unittest.main()

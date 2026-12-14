"""owner 14 Dec: the rasipalan must come from newspapers that are online BEFORE 5 AM (Daily Thanthi 00:59, Maalaimalar one-rasi pages ~02:10),
never from our own calculation. 14 Dec 05:08-07:02 the run found only Boldsky (Maalaimalar's combined page was a 404, TV9 / ETV Bharat came after 07:00)."""
import datetime as d
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "rasipalan")); sys.path.insert(0, str(ROOT / "poster")); sys.path.insert(0, str(ROOT / "research_free"))
import rasi_sources as S      # noqa: E402

DAY = d.date(2026, 12, 14)
LINE = "இன்று முயற்சிகள் வெற்றி தரும் நாள். வேலையில் முன்னேற்றம் உண்டு."


def pages_menu_first():
    menu = " ".join(S.RASI)      # a site menu that lists the 12 rasis before the article
    body = "\n".join(f"{r}\n{LINE} {r} ராசிக்கு நல்ல நாள்." for r in S.RASI)
    return "இன்றைய ராசிபலன்\n" + menu + "\nஇன்றைய பஞ்சாங்கம்\n" + body


class Split(unittest.TestCase):
    def test_menu_before_article(self):
        rs = S.split_rasis(pages_menu_first())
        self.assertEqual(len(rs), 12)
        for r in S.RASI:
            self.assertGreaterEqual(len(rs[r]), 25, r)

    def test_plain_article_still_split(self):
        text = "\n".join(f"{r}\n{LINE}" for r in S.RASI)
        rs = S.split_rasis(text)
        self.assertTrue(all(len(rs[r]) >= 25 for r in S.RASI))


class MaalaimalarSigns(unittest.TestCase):
    def fake_get(self, url, timeout=30):
        for k, sign in enumerate(S.SIGNS):
            if url.rstrip("/").endswith(f"/astrology/{sign}/daily"):
                return (f'<a href="/astrology/{sign}/daily/mesham-today-rasipalan-13-december-2026">x</a>'
                        f'<a href="/astrology/{sign}/daily/today-rasipalan-14-december-2026-{12 - k}?utm_source=website">today</a>')
            if f"/astrology/{sign}/daily/today-rasipalan-14-december-2026-{12 - k}" in url:
                return f'<meta property="og:description" content="{S.RASI[k]} {LINE} &amp; நல்ல நாள்."/>'
        raise RuntimeError("404 " + url)

    def test_twelve_one_rasi_pages(self):
        with mock.patch.object(S, "get", self.fake_get):
            one = S.maalaimalar_signs(DAY, lambda *a: None)
        self.assertEqual(one["name"], "Maalaimalar")
        self.assertEqual(list(one["rasis"]), S.RASI)
        self.assertTrue(all(len(v) >= 25 for v in one["rasis"].values()))

    def test_collect_falls_back_to_one_rasi_pages_when_combined_page_is_404(self):
        def get(url, timeout=30):
            if "maalaimalar.com" in url and "/astrology/" not in url:
                raise RuntimeError("404 Client Error")      # combined page: not online yet (14 Dec 05:08-07:02)
            if "dailythanthi.com" in url or "tv9" in url or "etvbharat" in url or "boldsky" in url:
                raise RuntimeError("down")
            return self.fake_get(url, timeout)
        with mock.patch.object(S, "get", get):
            got = S.collect(DAY, lambda *a: None)
        self.assertEqual([g["name"] for g in got], ["Maalaimalar"])

    def test_missing_page_means_no_maalaimalar_source(self):
        def get(url, timeout=30):
            if "/aquarius" in url:
                return "<html></html>"
            return self.fake_get(url, timeout)
        with mock.patch.object(S, "get", get):
            self.assertIsNone(S.maalaimalar_signs(DAY, lambda *a: None))


class DailyThanthi(unittest.TestCase):
    def test_listed_in_sources_first(self):
        names = [s[0] for s in S.SOURCES]
        self.assertEqual(names[0], "Daily Thanthi")
        self.assertIn("Maalaimalar", names)

    def test_article_found_from_listing_and_read(self):
        listing = ('<a href="/astrology/today-rasi-palan/todays-horoscope-december-13-2026">y</a>'
                   '<a href="/astrology/today-rasi-palan/todays-horoscope-december-14-2026">today</a>'
                   '<a href="/astrology/today-rasi-palan/weekly-horoscope-december-14-2026">w</a>')
        art = "<html><body>" + "".join(f"<p>{x}</p>" for x in pages_menu_first().split("\n")) + "</body></html>"

        def get(url, timeout=30):
            if url.endswith("/astrology/today-rasi-palan"):
                return listing
            if url.endswith("todays-horoscope-december-14-2026"):
                return art
            raise RuntimeError("404")
        with mock.patch.object(S, "get", get):
            one = S.collect_one(S.SOURCES[0], DAY, lambda *a: None)
        self.assertEqual(one["name"], "Daily Thanthi")
        self.assertTrue(one["url"].endswith("todays-horoscope-december-14-2026"))
        self.assertEqual(len(one["rasis"]), 12)


class NoOwnCalculation(unittest.TestCase):
    """owner 14 Dec: our own calculation is NOT rasipalan content - neither as a second source nor alone"""

    def test_no_own_source(self):
        self.assertFalse(hasattr(S, "own_source"))
        self.assertFalse(hasattr(S, "OWN_NAME"))
        src = (ROOT / "rasipalan" / "rasi_daily.py").read_text(encoding="utf-8")
        self.assertNotIn("own_source", src)
        self.assertNotIn("OWN_ONLY_AT", src)
        self.assertIn('ONE_SOURCE_AT = os.environ.get("ONE_SOURCE_AT", "04:30")', src)      # owner 14 Dec night: two outlets until 04:30 (5 AM post)

    def test_second_early_timer(self):
        wf = (ROOT / ".github" / "workflows" / "rasipalan.yml").read_text(encoding="utf-8")
        for c in ('"30 23 * * *"', '"40 23 * * *"', '"0 0 * * *"'):
            self.assertIn(c, wf)


if __name__ == "__main__":
    unittest.main()

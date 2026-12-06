"""owner 6 Dec: a Dinamalar article page also carries the NEXT stories in its page data ("newsdescription"). Stories were written from
those (Namakkal RN-1061 from a Kolar story, RN-1052 from a Pakistan story) while the first comment linked the page's own news.
The reader must take only the page's own text blocks."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "research_free"))
import sources as S  # noqa: E402

TITLE = "வீட்டு தோட்டம் அமைக்க விண்ணப்பிக்க அழைப்பு"
P1 = "சேந்தமங்கலம்:சேந்தமங்கலம் வட்டாரத்தில், பொதுமக்கள் தங்கள் வீடுகளிலேயே காய்கறிகள் வளர்க்க வீட்டு தோட்டம் திட்டம் செயல்படுத்தப்படுகிறது."
P2 = "இத்திட்டத்தின் கீழ் வீட்டு தோட்டம் மற்றும் மாடித்தோட்டம் அமைப்பதற்கு தேவையான இடுபொருட்கள் வழங்கப்படும்."
P3 = "சேந்தமங்கலம் வட்டாரத்தில் உள்ள பொதுமக்கள், இத்திட்டத்தில் பயன்பெற விண்ணப்பிக்கலாம் என, தெரிவிக்கப்பட்டுள்ளது."
NEXT = "பாகிஸ்தான் தங்க சுரங்கத்தில் பயங்கரவாத தாக்குதல் 50 பேர் பலி; 900 பேர் சிறை பிடிப்பு என தகவல் வெளியாகி உள்ளது. " * 4


def page(blocks, data_desc=NEXT):
    body = "".join(f'<div id="detleft"><div class="MuiTypography-root MuiTypography-body1 allow-copy css-gyles8">{b}<span class="dmr-pg"></span></div></div>'
                   for b in blocks)
    return ('<html><head><title>' + TITLE + '</title><meta property="og:title" content="' + TITLE + '"/>'
            '<meta property="og:description" content="சேந்தமங்கலம்:சேந்தமங்கலம் வட்டாரத்தில், பொதுமக்கள் வீட்டு தோட்டம்…"/></head><body>'
            + body + '<h2>தொடர்புடைய செய்திகள்</h2><div class="MuiTypography-root allow-copy">' + NEXT + '</div>'
            '<script>{"newsid":"4395880","newstitle":"' + TITLE + '","publisheddate":"2026-12-06T05:49:00+05:30"}'
            '{"newsid":"4395787","newstitle":"பாகிஸ்தான்","publisheddate":"2026-12-05T10:00:00+05:30","newsdescription":"' + data_desc + '"}'
            '</script></body></html>')


URL = "https://www.dinamalar.com/news/tamil-nadu-district-news-namakkal/call-to-apply-for-a-home-garden/4395880"


class DinamalarOwnArticle6Dec(unittest.TestCase):
    def read(self, h):
        old = S._get
        S._get = lambda u: h
        try:
            return S.article(URL)
        finally:
            S._get = old

    def test_all_own_blocks_never_the_next_story(self):
        a = self.read(page([P1, P2, P3]))
        self.assertEqual(a["title"], TITLE)
        self.assertEqual(a["published"], "2026-12-06T05:49:00+05:30")
        self.assertEqual(a["text"].split("\n"), [P1, P2, P3])
        self.assertNotIn("பாகிஸ்தான்", a["text"])

    def test_no_own_text_gives_only_the_summary(self):
        a = self.read(page([]))
        self.assertNotIn("பாகிஸ்தான்", a["text"])
        self.assertLess(len(a["text"]), 200)      # the writer drops it as 'no text beyond its headline'

    def test_news_id(self):
        self.assertEqual(S.news_id(URL), "4395880")
        self.assertEqual(S.news_id("https://www.dinamalar.com/amp/news/x/y/4395885"), "4395885")


if __name__ == "__main__":
    unittest.main()

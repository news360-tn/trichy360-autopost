"""5 Dec: a news filed more than 24 hours ago is never posted - not to Instagram, not to Facebook."""
import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))

import facebook  # noqa: E402
import post  # noqa: E402

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def filed_text(hours_ago):
    t = dt.datetime.now(IST) - dt.timedelta(hours=hours_ago)
    return t.strftime("%d %b %Y, %H:%M")


class OldNews24h(unittest.TestCase):
    def test_facebook_too_old(self):
        self.assertTrue(facebook.too_old((dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=25)).isoformat()))
        self.assertFalse(facebook.too_old((dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=2)).isoformat()))
        self.assertFalse(facebook.too_old(""))

    def test_instagram_stale_24h(self):
        self.assertTrue(post.stale_24h({"researched": filed_text(26), "headline_ta": "செய்தி", "headline_en": "news"}))
        self.assertFalse(post.stale_24h({"researched": filed_text(3), "headline_ta": "செய்தி", "headline_en": "news"}))
        self.assertFalse(post.stale_24h({"researched": "", "headline_ta": "செய்தி"}))

    def test_old_waiting_news_is_expired_not_skipped(self):
        import tempfile
        from unittest import mock
        tmp = Path(tempfile.mkdtemp())
        now = dt.datetime.now(dt.timezone.utc)
        with mock.patch.object(facebook, "STATE", tmp):
            facebook._save("x", "RN-9", "reel", {"status": "waiting", "ig_media": "M9", "waiting_since": now.isoformat(),
                                                  "filed": (now - dt.timedelta(hours=30)).isoformat(timespec="seconds")})
            self.assertIsNone(facebook.next_waiting("x"))
            import json
            d = json.loads((tmp / "x-RN-9-reel.json").read_text(encoding="utf-8"))
            self.assertEqual(d["status"], "expired")

    def test_expired_marker_is_written_once(self):
        import json
        import tempfile
        from unittest import mock
        import expired
        tmp = Path(tempfile.mkdtemp())
        with mock.patch.object(expired, "DIR", tmp / "expired"):
            expired.mark("instagram", "karur", "RN-7", "old")
            expired.mark("instagram", "karur", "RN-7", "old")
            f = tmp / "expired" / "instagram-karur-RN-7.json"
            self.assertEqual(json.loads(f.read_text(encoding="utf-8"))["status"], "expired")

    def test_power_cut_and_cancellation_are_never_dropped_by_age(self):
        import expired
        self.assertTrue(expired.power_cut("நாளை மின்தடை: காலை 9 முதல் மதியம் 3 மணி வரை"))
        self.assertTrue(expired.power_cut("மின்தடை ரத்து செய்யப்பட்டது"))
        self.assertTrue(expired.power_cut("power cut postponed to Monday"))
        self.assertFalse(expired.power_cut("உள்ளாட்சி தேர்தல் பணி தொடக்கம்"))
        old = filed_text(30)
        self.assertFalse(post.stale_24h({"researched": old, "headline_ta": "நாளை மின்தடை", "headline_en": ""}))
        self.assertTrue(post.stale_24h({"researched": old, "headline_ta": "உள்ளாட்சி தேர்தல் பணி", "headline_en": ""}))


if __name__ == "__main__":
    unittest.main()

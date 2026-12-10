"""owner 10 Dec ("top 5 fix it all pages"): since the reels go to Instagram as files (no Cloudinary) no cover is saved in
poster/prebuilt, so the daily top 5 found "0 news" on every page but Trichy. The cover now comes from Instagram (thumbnail_url)."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
import top5 as T      # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))


class CoverTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "poster" / "posted").mkdir(parents=True)
        (self.tmp / "poster" / "prebuilt").mkdir(parents=True)
        (self.tmp / "poster" / "insights").mkdir(parents=True)
        (self.tmp / "poster" / "insights" / "history.json").write_text("{}", encoding="utf-8")
        self.day = datetime(2026, 12, 10, tzinfo=IST).date()
        for i in range(6):
            at = datetime(2026, 12, 10, 8 + i, 0, tzinfo=IST).astimezone(timezone.utc).isoformat()
            rec = {"page": T.PAGE, "story": f"RN-{900 + i}", "headline": f"🔥 செய்தி {i}", "at": at, "media_id": str(1000 + i)}
            (self.tmp / "poster" / "posted" / f"20261210-0{i}0000-{T.PAGE}-RN-{900 + i}.json").write_text(json.dumps(rec), encoding="utf-8")
        (self.tmp / "poster" / "prebuilt" / "RN-900.json").write_text(json.dumps({"cover": "https://saved/cover.jpg"}), encoding="utf-8")
        self.old_root, self.old_ig = T.ROOT, T.D.ig
        T.ROOT = self.tmp
        self.calls = []

        def ig(method, path, token, **kw):
            self.calls.append((path, kw))
            if kw.get("fields") == "thumbnail_url":
                return {"thumbnail_url": f"https://ig/{path}.jpg"}
            return {"data": [{"values": [{"value": int(path.split("/")[0])}]}]}
        T.D.ig = ig

    def tearDown(self):
        T.ROOT, T.D.ig = self.old_root, self.old_ig

    def test_all_news_found_without_saved_covers(self):
        posts = T.todays_posts("tok", self.day)
        self.assertEqual(len(posts), 6)
        by = {p["story"]: p for p in posts}
        self.assertEqual(by["RN-900"]["cover"], "https://saved/cover.jpg")      # a saved cover is still used first
        self.assertEqual(by["RN-901"]["cover"], "https://ig/1001.jpg")      # the others: Instagram's own cover
        self.assertFalse(any(p == "1000" and kw.get("fields") for p, kw in self.calls))

    def test_no_cover_skips_that_news_only(self):
        T.D.ig = lambda method, path, token, **kw: (_ for _ in ()).throw(RuntimeError("refused"))
        posts = T.todays_posts("tok", self.day)
        self.assertEqual([p["story"] for p in posts], ["RN-900"])      # never raises

    def test_page_named_cache(self):
        (self.tmp / "poster" / "prebuilt" / f"RN-901_{T.PAGE}.json").write_text(json.dumps({"cover": "https://c/901"}), encoding="utf-8")
        self.assertEqual(T.prebuilt_cover("RN-901"), "https://c/901")
        self.assertEqual(T.prebuilt_cover("RN-999"), "")


if __name__ == "__main__":
    unittest.main()

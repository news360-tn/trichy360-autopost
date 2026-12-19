"""owner 19 Dec: Trichy's reel files were refused by Instagram (ProcessingFailedError) every 6 hours for days - each time one reel
waited 10 minutes and Instagram saw one more refused call. Now the page waits 6 hours after the 1st refusal, 24 after the 2nd in a
row and 72 after the 3rd and later; one file that reaches Instagram starts the count again."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "poster"))
import igdirect      # noqa: E402

WHY = 'upload refused (HTTP 400): {"debug_info":{"retriable":false,"type":"ProcessingFailedError"}}'


class Backoff(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self._p = [mock.patch.object(igdirect, "CACHE", self.d),
                   mock.patch.object(igdirect.facebook, "creds", return_value=("P", "TOKEN")),
                   mock.patch.object(igdirect, "log")]
        for x in self._p:
            x.start()
        igdirect._MEM.clear()

    def tearDown(self):
        for x in self._p:
            x.stop()

    def hours(self, page="x"):
        d = json.loads((self.d / f"_direct_{page}.json").read_text(encoding="utf-8"))
        self.assertFalse(d["ok"])
        return round((datetime.fromisoformat(d["until"]) - datetime.now(timezone.utc)).total_seconds() / 3600)

    def age_last(self, hours, page="x"):      # pretend the last refusal was this many hours ago
        f = self.d / f"_directoff_{page}.json"
        s = json.loads(f.read_text())
        s["last"] = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
        f.write_text(json.dumps(s))

    def test_refusals_in_a_row_wait_longer(self):
        igdirect.off("x", WHY)
        self.assertEqual(6, self.hours())
        self.age_last(6.2)      # refused again right after the 6 hours
        igdirect.off("x", WHY)
        self.assertEqual(24, self.hours())
        self.age_last(24.5)
        igdirect.off("x", WHY)
        self.assertEqual(72, self.hours())
        self.age_last(72.3)
        igdirect.off("x", WHY)
        self.assertEqual(72, self.hours())      # never longer than 3 days

    def test_a_refusal_long_after_starts_again(self):
        igdirect.off("x", WHY)
        self.age_last(6 + 13)      # a day of files in between
        igdirect.off("x", WHY)
        self.assertEqual(6, self.hours())

    def test_a_file_that_worked_starts_the_count_again(self):
        igdirect.off("x", WHY)
        self.age_last(6.1)
        igdirect.worked("x")
        igdirect.off("x", WHY)
        self.assertEqual(6, self.hours())

    def test_pages_are_counted_apart(self):
        igdirect.off("x", WHY)
        self.age_last(6.1)
        igdirect.off("x", WHY)
        igdirect.off("y", WHY)
        self.assertEqual((24, 6), (self.hours("x"), self.hours("y")))

    def test_the_wait_is_kept_by_ready(self):
        igdirect.off("x", WHY)
        self.age_last(6.1)
        igdirect.off("x", WHY)
        igdirect._MEM.clear()
        with mock.patch.object(igdirect.localmedia, "enabled", return_value=True), \
                mock.patch.object(igdirect.facebook, "_call") as call:
            self.assertIsNone(igdirect.ready("x", "U"))
        call.assert_not_called()      # no new check (and no new refused file) for 24 hours


if __name__ == "__main__":
    unittest.main()

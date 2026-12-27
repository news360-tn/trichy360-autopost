"""owner 9 Dec: one rasipalan reel per group on Instagram - the owner page + 3 collaborators; a collaborator page accepts the invite
instead of posting, and posts its own as before when no invite comes (a day is never missed)."""
import os, sys, unittest
from datetime import date, datetime
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "rasipalan"))
sys.path.insert(0, str(ROOT / "poster"))
try:
    import rasi_daily as R
except Exception as e:      # pragma: no cover - the rasipalan extras are not installed
    R = None
P = {"date_ta": "10 டிசம்பர் 2026"}
MARK = "🔆 இன்றைய ராசி பலன் | 10 டிசம்பர் 2026, வியாழக்கிழமை (கார்த்திகை 24)"


@unittest.skipIf(R is None, "rasipalan modules not importable here")
class RasiCollab(unittest.TestCase):
    def setUp(self):
        R._JOINED[0] = False

    def test_groups(self):
        self.assertEqual(R.COLLAB_GROUPS, {"namakkal": ["salem", "karur"], "coimbatore": ["erode", "tirupur", "trichy"]})
        for page in ("rasipuram", "madurai", "ranipet", "kallakurichi"):      # owner 27 Dec: only news on these pages
            self.assertNotIn(page, R.COLLAB_OWNER)
        self.assertEqual(R.COLLAB_OWNER["trichy"], "coimbatore")
        self.assertEqual(R.COLLAB_OWNER["salem"], "namakkal")

    def test_owner_invites_its_pages(self):
        with mock.patch.object(R, "PAGE", "coimbatore"):
            self.assertEqual(R.collab_for({"collab": ""}), ["erode360.official", "tiruppur360.official", "trichy360.official"])
        with mock.patch.object(R, "PAGE", "namakkal"):
            self.assertEqual(R.collab_for({"collab": ""}), ["salem360.official", "karur360.official"])
        with mock.patch.object(R, "PAGE", "namakkal"), mock.patch.object(R, "COLLAB_ON", False):
            self.assertEqual(R.collab_for({"collab": ""}), "")

    def test_only_todays_invite_from_the_owner(self):
        inv = [{"media_id": "1", "media_owner_username": "someone", "caption": MARK},
               {"media_id": "2", "media_owner_username": "coimbatore360.official", "caption": "news"},
               {"media_id": "3", "media_owner_username": "coimbatore360.official", "caption": MARK}]
        self.assertEqual(R._todays_invite(inv, P, "coimbatore360.official")[0], "3")
        self.assertIsNone(R._todays_invite(inv[:2], P, "coimbatore360.official"))

    def test_collaborator_accepts_instead_of_posting(self):
        calls = []
        def inv(page, method, **kw):
            calls.append((page, method, kw))
            return {"data": [{"media_id": "77", "media_owner_username": "coimbatore360.official", "caption": MARK}]} if method == "GET" else {"success": True}
        with mock.patch.object(R, "PAGE", "trichy"), mock.patch.object(R, "DRY", False), mock.patch.object(R, "_invites", inv):
            self.assertEqual(R.join_collab(date(2026, 12, 10), P, sleep=lambda s: None)[0], "77")
        self.assertEqual(calls[-1], ("trichy", "POST", {"media_id": "77", "accept": "true"}))

    def test_no_invite_by_the_deadline_posts_its_own(self):
        t = iter([datetime(2026, 12, 10, 7, 0, tzinfo=R.P.IST), datetime(2026, 12, 10, 8, 31, tzinfo=R.P.IST)])
        waits = []
        with mock.patch.object(R, "PAGE", "salem"), mock.patch.object(R, "DRY", False), \
                mock.patch.object(R, "_invites", lambda page, method, **kw: {"data": []}):
            self.assertIsNone(R.join_collab(date(2026, 12, 10), P, sleep=waits.append, now=lambda: next(t)))
        self.assertEqual(waits, [120])

    def test_unreadable_invites_post_its_own_at_once(self):
        waits = []
        with mock.patch.object(R, "PAGE", "karur"), mock.patch.object(R, "DRY", False), \
                mock.patch.object(R, "_invites", side_effect=RuntimeError("no permission")):
            self.assertIsNone(R.join_collab(date(2026, 12, 10), P, sleep=waits.append))
        self.assertEqual(waits, [])

    def test_owner_and_dry_runs_never_wait(self):
        for page, dry in (("coimbatore", False), ("namakkal", False), ("erode", True)):
            R._JOINED[0] = False
            with mock.patch.object(R, "PAGE", page), mock.patch.object(R, "DRY", dry), \
                    mock.patch.object(R, "_invites", side_effect=AssertionError("must not be called")):
                self.assertIsNone(R.join_collab(date(2026, 12, 10), P))

    def test_trichy_accepts_for_the_three_new_pages(self):
        calls = []
        def inv(page, method, **kw):
            calls.append((page, method, kw.get("media_id")))
            if page == "ranipet":
                raise RuntimeError("no Facebook login")      # never raises, the next page is still tried
            who = R.HANDLES[R.COLLAB_OWNER[page]]
            return {"data": [{"media_id": page, "media_owner_username": who, "caption": MARK}]} if method == "GET" else {"success": True}
        with mock.patch.object(R, "PAGE", "trichy"), mock.patch.object(R, "DRY", False), mock.patch.object(R, "_invites", inv):
            R.accept_others(P)
            self.assertEqual(calls, [])      # not in a group: nothing is asked for them
            with mock.patch.dict(R.COLLAB_OWNER, {"madurai": "coimbatore", "ranipet": "namakkal", "kallakurichi": "namakkal"}):      # once the owner adds them
                R.accept_others(P)
        self.assertEqual([c for c in calls if c[1] == "POST"], [("madurai", "POST", "madurai"), ("kallakurichi", "POST", "kallakurichi")])
        with mock.patch.object(R, "PAGE", "namakkal"), mock.patch.object(R, "_invites", side_effect=AssertionError("not this job's pages")):
            R.accept_others(P)

    def test_no_rasipalan_on_rasipuram(self):
        with mock.patch.object(R, "PAGE", "rasipuram"), mock.patch.object(R, "bridge_get", side_effect=AssertionError("must not start")):
            self.assertEqual(R.main(), 0)


if __name__ == "__main__":
    unittest.main()

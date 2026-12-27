"""owner 14 Dec night: the rasipalan is built from 02:20 and published at 5:00 AM IST; a late run posts at once"""
import datetime as d
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "rasipalan"), str(ROOT / "poster"), str(ROOT / "research_free")]
import rasi_daily as R  # noqa: E402


class _Clock:
    def __init__(self, t):
        self.t = t

    def now(self, tz=None):
        return self.t


def _run(h, m, dry=False):
    t = d.datetime(2026, 12, 15, h, m, tzinfo=R.P.IST)
    slept = []
    fake = mock.MagicMock(wraps=d.datetime)
    fake.now = lambda tz=None: t
    with mock.patch.object(R, "datetime", fake), mock.patch.object(R.time, "sleep", lambda s: slept.append(s)), \
            mock.patch.object(R, "DRY", dry), mock.patch.object(R, "FORCE_DATE", ""), mock.patch.object(R, "clock", lambda hm, day: d.datetime(
                day.year, day.month, day.day, *map(int, hm.split(":")), tzinfo=R.P.IST)):
        R.hold_until_publish()
    return slept


def test_built_early_waits_until_5():
    assert _run(3, 0) == [2 * 3600]


def test_late_run_posts_at_once():
    assert _run(5, 20) == []


def test_dry_run_never_waits():
    assert _run(3, 0, dry=True) == []


def test_every_publish_waits_for_5am():
    src = (ROOT / "rasipalan" / "rasi_daily.py").read_text(encoding="utf-8")
    assert src.count("mid, invited = send(uid, token, collab, ") == 2 and "{uid}/media_publish" not in src      # the reel and the carousel (owner 27 Dec: one way out)
    body = src.split("def send(", 1)[1].split("\ndef ", 1)[0]
    assert body.index("wait_ready(cid, token, minutes)") < body.index("hold_until_publish()") < body.index("groups.publish(")

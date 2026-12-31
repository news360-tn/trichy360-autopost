"""owner 31 Dec: news360.tn posts its poster pages as a reel - each page 5 seconds, background music only; no other page changes (poster/slidereel.py)"""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free"), str(ROOT / "reel")]
import newsmusic      # noqa: E402
import pcpages      # noqa: E402
import slidereel as R      # noqa: E402
import statewide as S      # noqa: E402

C = S.cfg()
COLOURS = [(220, 20, 20), (20, 200, 20), (20, 20, 220)]


def pages(tmp_path, n):
    out = []
    for k in range(n):
        out.append(tmp_path / f"poster{k + 1}.jpg")
        Image.new("RGB", (1080, 1440), COLOURS[k]).save(out[-1], quality=95)
    return out


def info(f):
    return subprocess.run([newsmusic.FF(), "-hide_banner", "-i", str(f)], capture_output=True, text=True).stderr


def at(f, t, tmp_path):
    """the colour in the middle of the picture at second t"""
    p = tmp_path / f"at{t}.png"
    subprocess.run([newsmusic.FF(), "-y", "-v", "error", "-ss", str(t), "-i", str(f), "-frames:v", "1", str(p)], check=True)
    return max(range(3), key=lambda k: Image.open(p).convert("RGB").getpixel((540, 900))[k])


def test_the_settings_of_the_page():
    assert C["as_reel"] is True and C["slide_seconds"] == 5


@pytest.mark.parametrize("n,clock", [(1, "00:00:05.00"), (2, "00:00:10.00"), (3, "00:00:15.00")])
def test_every_page_is_shown_five_seconds(tmp_path, n, clock):
    mp4, track = R.make(pages(tmp_path, n), tmp_path / "w" / "reel.mp4", 5, "govt")
    said = info(mp4)
    assert f"Duration: {clock}" in said and "1080x1920" in said and "yuv420p" in said and "30 fps" in said
    assert said.count("Audio: aac") == 1 and track.endswith(".mp3")
    for k in range(n):      # page k stands from 5k to 5k + 5
        assert at(mp4, 5 * k + 0.4, tmp_path) == k and at(mp4, 5 * k + 4.6, tmp_path) == k
    lufs, peak = newsmusic.loudness(mp4)
    assert -16.5 < lufs < -12.5 and peak < 0
    assert sorted(x.name for x in (tmp_path / "w").iterdir()) == ["reel.mp4"]


def test_the_page_stands_in_the_safe_zone_and_whole_in_the_profile_grid(tmp_path):
    im = Image.open(R.frame(pages(tmp_path, 1)[0], tmp_path / "f.png"))
    red = [y for y in range(im.height) if im.getpixel((540, y))[0] > 200]
    wide = [x for x in range(im.width) if im.getpixel((x, 900))[0] > 200]
    assert im.size == (1080, 1920) and red[0] >= 240 and red[-1] <= 1650 and wide[0] >= 48 and wide[-1] <= 1032
    assert (red[-1] - red[0] + 1) / (wide[-1] - wide[0] + 1) == pytest.approx(4 / 3, abs=0.01)      # nothing cut off


def test_music_only_and_not_the_same_track_again():
    names = [f.name for f in R.tracks("job")]
    assert len(names) > 5 and not any(n.startswith(("alert", "serious", "gentle")) for n in names)
    assert all(f.name.startswith("calm") for f in R.tracks("weather"))
    last = []
    for k in range(len(names)):
        last.insert(0, newsmusic.pick_track(R.tracks("job"), 7, last).name)
    assert sorted(last) == sorted(names)
    source = (ROOT / "poster" / "slidereel.py").read_text(encoding="utf-8")
    assert not re.search(r"import (?:voice|tts|newsvoice|edge_tts)|reel_script", source)


class Calls:
    def __init__(self, monkeypatch, bad=(), user="news360.tn"):
        self.got, self.files, self.bad, self.user = [], [], bad, user
        monkeypatch.setenv("IG_TOKEN_NEWS360TN", "t")
        monkeypatch.setattr(pcpages, "_ig", self)
        monkeypatch.setattr(pcpages, "ig_token_days", lambda *a: 60)
        import r2host
        monkeypatch.setattr(r2host, "put_file", lambda p, kind, key: self.files.append((Path(p).name, kind)) or "https://r2/" + Path(p).name)

    def __call__(self, method, path, tok, **k):
        if path == "me":
            return {"user_id": "7", "username": self.user}
        if method == "GET":
            return {"status_code": "ERROR" if path in self.bad else "FINISHED", "permalink": "https://www.instagram.com/reel/x"}
        self.got.append((path, k))
        return {"id": str(len(self.got))}


def test_the_reel_is_posted_as_one_reel(monkeypatch):
    c = Calls(monkeypatch)
    assert S.post_reel("news360tn", "reel.mp4", ["a.jpg", "b.jpg"], "cap") == ("2", "https://www.instagram.com/reel/x", "reel")
    assert c.files == [("reel.mp4", "video")] and [p for p, _ in c.got] == ["7/media", "7/media_publish"]
    assert c.got[0][1]["media_type"] == "REELS" and c.got[0][1]["caption"] == "cap" and c.got[0][1]["share_to_feed"] == "true"


def test_a_refused_reel_goes_out_once_as_pictures(monkeypatch):
    c = Calls(monkeypatch, bad=("1",))
    assert S.post_reel("news360tn", "reel.mp4", ["a.jpg", "b.jpg"], "cap")[2] == "pictures"
    assert [p for p, _ in c.got].count("7/media_publish") == 1 and c.got[-1][1] == {"creation_id": "4"}


def test_the_token_of_another_page_never_posts_a_reel(monkeypatch):
    c = Calls(monkeypatch, user="trichy360.official")
    with pytest.raises(RuntimeError):
        S.post_reel("news360tn", "reel.mp4", ["a.jpg"], "cap")
    assert not c.got and not c.files


def test_a_video_that_cannot_be_made_never_stops_the_news(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "make", lambda *a, **k: 1 / 0)
    assert S.slides(C, ["a.jpg"], tmp_path) == ("", "")
    assert S.slides(dict(C, as_reel=False), ["a.jpg"], tmp_path) == ("", "")


def test_only_this_page_posts_slides():
    for f in (ROOT / "poster").glob("*.py"):
        if f.name not in ("statewide.py", "slidereel.py"):
            assert not re.search(r"slidereel|post_reel\(|as_reel", f.read_text(encoding="utf-8")), f.name
    for f in ("pcpages.json", "config.json"):
        assert "as_reel" not in json.loads((ROOT / "poster" / f).read_text(encoding="utf-8"))
    assert "statewide.post_pictures(" in (ROOT / "poster" / "pcnews.py").read_text(encoding="utf-8")      # Madurai, Ranipet, Kallakurichi: posters as before


def test_the_job_has_ffmpeg_and_keeps_the_video_of_a_test_run():
    y = (ROOT / ".github" / "workflows" / "statewide.yml").read_text(encoding="utf-8")
    assert "ffmpeg_github" in y and "out/statewide/**/reel.mp4" in y


@pytest.mark.parametrize("video,want", [("reel.mp4", ("reel", "calm.mp3")), ("", ("pictures", None))])
def test_a_run_posts_the_slides_and_writes_down_how(tmp_path, monkeypatch, video, want):
    c, st = Calls(monkeypatch), {"news": []}
    now = pcpages.now_ist().replace(hour=10, minute=0)
    it = {"key": "k", "kind": "govt", "useful": 8, "title": "தமிழக அரசு அறிவிப்பு", "url": "https://www.dinamani.com/a"}
    row = {"story_id": "NEWS360TN-NW-1", "headline_ta": "தமிழக அரசு அறிவிப்பு", "reel_script": "x", "design": "lead"}
    for mod, name, put in ((pcpages, "load_state", lambda key: st), (pcpages, "save_state", lambda *a: None), (pcpages, "first_comment", lambda *a: None), (S, "choose", lambda *a: [it]),
                           (S, "article", lambda i: {"url": i["url"], "title": i["title"], "text": "அ" * 400}), (S.pcnews, "room", lambda *a: (True, "")), (S.pcnews, "fresh_enough", lambda *a: True),
                           (S.pcnews, "is_posted", lambda *a: False), (S, "district_notice", lambda *a: ""), (S, "write", lambda *a: ({"x": 1}, "")), (S.pcnews, "news_row", lambda *a: dict(row)),
                           (S, "poster", lambda *a, **k: ["a.jpg", "b.jpg"]), (S, "caption", lambda *a: "cap"), (S, "slides", lambda *a: (video, "calm.mp3" if video else ""))):
        monkeypatch.setattr(mod, name, put)
    assert S.run(C, dry=False, now=now) == 1
    rec = st["news"][0]
    assert (rec["format"], rec.get("track")) == want and rec["pages"] == 2 and rec["ig"].startswith("https://www.instagram.com/")
    assert [p for p, _ in c.got].count("7/media_publish") == 1

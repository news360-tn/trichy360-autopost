"""owner 30 Dec: news360.tn posts its poster as a reel - 5 seconds a page, then the next page, with news music"""
import re
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / d) for d in ("poster", "research_free", "reel")]
import newsmusic  # noqa: E402
import pcpages  # noqa: E402
import posterreel as R  # noqa: E402
import statewide as S  # noqa: E402

COLORS = [(220, 20, 20), (20, 200, 20), (20, 20, 220)]


def pages(d, n):
    out = []
    for i in range(n):
        Image.new("RGB", (1080, 1440), COLORS[i]).save(d / f"p{i}.jpg", quality=95)
        out.append(d / f"p{i}.jpg")
    return out


def colour(mp4, at, tmp):
    subprocess.run([newsmusic.FF(), "-y", "-v", "error", "-ss", str(at), "-i", str(mp4), "-frames:v", "1", str(tmp / "f.png")], check=True)
    im = Image.open(tmp / "f.png").convert("RGB")
    assert im.size == (1080, 1920)
    p = im.getpixel((540, 960))
    return p.index(max(p))


@pytest.mark.parametrize("n", [1, 2, 3])
def test_each_page_stands_five_seconds(tmp_path, n):
    mp4, track = R.make(pages(tmp_path, n), tmp_path / "r.mp4", [], "TN-1")
    info = subprocess.run([newsmusic.FF(), "-hide_banner", "-i", str(mp4)], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info).groups()
    assert abs(int(h) * 3600 + int(m) * 60 + float(s) - 5 * n) < 0.1 and "Audio: aac" in info and track
    for i in range(n):
        assert colour(mp4, 5 * i + 0.6, tmp_path) == i and colour(mp4, 5 * i + 4.8, tmp_path) == i
    assert newsmusic.loudness(mp4)[0] > -20      # the music is really heard


def test_the_music_takes_turns():
    names = [f.name for f in R.tracks()]
    assert len(names) >= 5
    used = []
    for i in range(3 * len(names)):
        used.append(R.pick(R.tracks(), used, i).name)
    assert all(len(set(used[i:i + len(names)])) == len(names) for i in range(len(used) - len(names) + 1))


def test_the_reel_goes_to_the_reels_tab_of_the_right_account(monkeypatch):
    got, user = [], ["news360.tn"]

    def ig(method, path, tok, **k):
        if path == "me":
            return {"user_id": "7", "username": user[0]}
        if method == "GET":
            return {"status_code": "FINISHED", "permalink": "https://www.instagram.com/reel/x"}
        got.append((path, k))
        return {"id": str(len(got))}
    import r2host
    monkeypatch.setattr(pcpages, "_ig", ig)
    monkeypatch.setattr(pcpages, "ig_token_days", lambda *a: 60)
    monkeypatch.setattr(r2host, "put_file", lambda p, k, key: f"https://r2/{k}/{Path(p).name}")
    assert S.post_reel("news360tn", "r.mp4", "cap") == ("2", "https://www.instagram.com/reel/x")
    assert got[0][1]["media_type"] == "REELS" and got[0][1]["video_url"] == "https://r2/video/r.mp4" and got[0][1]["share_to_feed"] == "true"
    got.clear()
    user[0] = "trichy360.official"
    with pytest.raises(RuntimeError):
        S.post_reel("news360tn", "r.mp4", "cap")
    assert not got


def test_only_news360tn_is_switched_and_the_job_has_ffmpeg():
    assert S.cfg()["reel"] is True
    assert "imageio-ffmpeg" in (ROOT / ".github" / "workflows" / "statewide.yml").read_text(encoding="utf-8")
    assert "post_pictures" in (ROOT / "poster" / "pcnews.py").read_text(encoding="utf-8")      # the other pages keep their pictures

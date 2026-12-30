"""owner 28 Dec: Instagram takes 50 posts of a page in 24 hours - with 30 news a day the last ones are kept for power cuts, the rasipalan and
the gold rate. The sticker of a poster keeps its text inside the round line and a date stays on one headline line."""
import glob
import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import newsposter      # noqa: E402
import post      # noqa: E402
import posterdesign      # noqa: E402

NEWS = {"headline_ta": "கோவில் விழா நிறைவு", "importance": "Normal"}
CUT = {"headline_ta": "நாளை மின்தடை பகுதிகள்", "category": "மின் தடை"}


def test_the_last_posts_of_the_day_are_for_power_cuts(monkeypatch):
    monkeypatch.setitem(post.CONFIG, "quota_keep", 6)
    assert post.quota_keep(NEWS) == 6 and post.quota_keep(dict(NEWS, importance="High")) == 3 and post.quota_keep(CUT) == 0
    assert post.quota_keep(dict(NEWS, notes="manual link")) == 0      # a news the owner started by hand never waits
    monkeypatch.setitem(post.CONFIG, "quota_keep", 0)
    assert post.quota_keep(NEWS) == 0      # 0 = as before


def test_the_posting_check_uses_it():
    src = (ROOT / "poster" / "post.py").read_text(encoding="utf-8")
    assert "need = ps + quota_keep(r)" in src and "left.get(p, need) >= need" in src


def test_a_date_stays_on_one_line():
    for h in ("பொள்ளாச்சியில் ஜனவரி 1-ல் சத்ய சாய்பாபா நூற்றாண்டு வைபவம்", "சேலத்தில் டிசம்பர் 30 அன்று மாபெரும் வேலைவாய்ப்பு முகாம்"):
        ls = newsposter.split_head(h)
        assert " ".join(ls) == h and not any(re.search(rf"{newsposter.MONTH}$", x) for x in ls[:-1]), ls


def test_the_numbers_stay_inside_their_boxes():
    """2 or 3 numbers side by side, or THE number alone: never cut, never wider than the box, still big"""
    pw = pytest.importorskip("playwright.sync_api")
    exe = os.environ.get("CHROME_PATH") or next(iter(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell"))), None)
    cases = [[("ரூ.23.5 கோடி", "புதிய பாலம்")], [("ரூ.2,545", "சன்ன ரகம்"), ("ரூ.2,500", "பொது ரகம்")], [("1,25,000 கன அடி", "மேட்டூர் அணை"), ("12.3 அடி", "சோலையாறு அணை"), ("7.25 அடி", "ஆழியாறு அணை")]]
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch(**({"executable_path": exe} if exe else {}))
        except Exception:
            pytest.skip("no browser here")
        pg = b.new_page()
        for figs in cases:
            c = {"head": "செய்தி", "figures": figs if len(figs) > 1 else [], "badge": figs[0]}
            pg.set_content(f"<style>{posterdesign.CSS % 'data:,'}</style><div class='p paper' data-k='1' data-need='1' style='{posterdesign._style('farm-paper')}'>{posterdesign._figures(c)}<div class='rows'></div></div>")
            assert pg.evaluate(posterdesign.FIT) == []
            out = pg.evaluate("()=>[...document.querySelectorAll('.fg')].map(f=>[f.querySelector('b').textContent,f.scrollWidth<=f.clientWidth+1,parseFloat(getComputedStyle(f.querySelector('b')).fontSize)])")
            assert [x[0] for x in out] == [v for v, _ in figs] and all(ok and size >= 34 for _, ok, size in out), out
        b.close()


def test_a_closed_picture_model_is_left_and_the_new_one_is_asked(monkeypatch):
    """28 Dec: NVIDIA's FLUX.1 answered 410 Gone since 6 Dec and was still asked 4 times for every picture; FLUX.2 klein took its place"""
    import base64
    import imagegen
    assert [m for m, _ in imagegen.MODELS] == ["black-forest-labs/flux.2-klein-4b"]
    asked = []

    class R:
        def __init__(self, code, text="", art=None):
            self.status_code, self.text, self._a = code, text, art

        def json(self):
            return {"artifacts": [self._a]}

    def post(url, json=None, **k):
        asked.append((json["width"], json["height"], json["steps"], "seed" in json))
        return R(422, "width: Input should be 1024") if json["width"] != 1024 else R(200, art={"base64": base64.b64encode(b"jpg").decode(), "finishReason": "SUCCESS"})
    monkeypatch.setattr(imagegen, "DEAD", set())
    monkeypatch.setattr(imagegen.time, "sleep", lambda s: None)
    monkeypatch.setattr(imagegen.requests, "post", post)
    assert imagegen.generate_nvidia("a tree", 1, "k") == b"jpg" and asked == [(768, 1344, 4, False), (1024, 1024, 4, False)]
    asked.clear()
    monkeypatch.setattr(imagegen.requests, "post", lambda url, json=None, **k: asked.append(1) or R(410, "Gone"))
    for _ in range(3):
        with pytest.raises(RuntimeError):
            imagegen.generate_nvidia("a tree", 1, "k")
    assert len(asked) == 1

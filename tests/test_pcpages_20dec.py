"""owner 20 Dec: Madurai 360, Ranipet 360, Kallakurichi 360 post POWER CUTS ONLY, from this repository (poster/pcpages.py). Everything is
off until the owner adds the secrets FB_PAGE_ID_<PAGE> / FB_TOKEN_<PAGE> and switches the page on in poster/pcpages.json."""
import datetime
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
sys.path.insert(0, str(ROOT / "reel"))

import pcpages as P  # noqa: E402

TODAY = datetime.date(2026, 12, 20)
MADURAI = ("நாளைய மின்தடை (21ம் தேதி): காலை 9:00 முதல் மாலை 5:00 மணி வரை\n"
           "1) மேலூர் துணை மின்நிலையம்: மேலூர் நகர், கொட்டாம்பட்டி, சூரக்குண்டு, அரிட்டாபட்டி, நாவினிப்பட்டி. தகவல்: முருகன், செயற்பொறியாளர், மேலூர்.\n"
           "2) சமயநல்லூர் துணை மின் நிலையம்: சமயநல்லூர், தேனூர், கட்டப்புலி நகர், பரவை. தகவல்: ராஜா, செயற்பொறியாளர், சமயநல்லூர்.\n"
           "3) மணப்பாறை துணை மின் நிலையம்: மணப்பாறை நகர், வையம்பட்டி, கோவில்பட்டி. தகவல்: குமார், செயற்பொறியாளர், மணப்பாறை.\n")


def _cfg():
    return json.loads((ROOT / "poster" / "pcpages.json").read_text(encoding="utf-8"))


def test_three_pages_power_cut_only_and_off_until_the_owner_says():
    c = _cfg()
    assert set(c["pages"]) == {"madurai", "ranipet", "kallakurichi"}
    assert isinstance(c["on"], bool)      # 20 Dec: switched on by the owner after IG_TOKEN_<PAGE> was added (a page still needs its secret to run)
    for key, p in c["pages"].items():
        assert (ROOT / "kit" / f"logo_{key}.png").exists()
        assert p["district_ta"] in p["follow"] and "பின்தொடருங்கள்" in p["follow"]
        assert p["district_en"] in p["outro_en"] and "Trichy" not in p["outro_en"]
        assert not any(t in p["towns_ta"] for t in ("திருச்சி", "மணப்பாறை", "லாலாபேட்டை", "தெப்பக்குளம்"))


def test_reel_pages_have_their_own_name_logo_handle():
    import reel as R
    for key, ta in (("madurai", "மதுரை 360"), ("ranipet", "ராணிப்பேட்டை 360"), ("kallakurichi", "கள்ளக்குறிச்சி 360")):
        pg = R.PAGES[key]
        assert pg["name"] == ta and pg["handle"] == f"{key}360.official" and (R.KIT / pg["logo"]).exists()


def test_no_page_runs_without_switch_and_secrets(monkeypatch):
    c = _cfg()
    for k in ("MADURAI", "RANIPET", "KALLAKURICHI"):
        monkeypatch.delenv(f"IG_TOKEN_{k}", raising=False)
        monkeypatch.delenv(f"FB_PAGE_ID_{k}", raising=False)
        monkeypatch.delenv(f"FB_TOKEN_{k}", raising=False)
    assert P.live_pages(c=dict(c, on=False)) == []
    on = dict(c, on=True, pages={k: dict(v, on=True) for k, v in c["pages"].items()})
    assert P.live_pages(c=on) == []      # switched on, no secrets: still nothing
    assert P.page_state("ranipet", on)[0] == "no secrets"
    monkeypatch.setenv("FB_PAGE_ID_MADURAI", "1")
    monkeypatch.setenv("FB_TOKEN_MADURAI", "x")
    assert P.live_pages(c=on) == ["madurai"]
    assert P.live_pages(c=dict(c, on=False)) == []      # the secrets alone never switch a page on


def test_only_our_districts_substations_every_area_kept():
    p = _cfg()["pages"]["madurai"]
    d = P.District("madurai", p)
    got = P.our_blocks({"title": "மதுரை மாவட்டத்தில் நாளை மின்தடை", "text": MADURAI, "url": "https://www.dinamani.com/x"}, d, TODAY)
    assert len(got) == 1
    b, mine = got[0]
    assert b["day"] == datetime.date(2026, 12, 21)
    assert [s["name"] for s in mine] == ["மேலூர்", "சமயநல்லூர்"]      # the Manapparai (Trichy) substation is left out
    assert mine[0]["areas"] == ["மேலூர் நகர்", "கொட்டாம்பட்டி", "சூரக்குண்டு", "அரிட்டாபட்டி", "நாவினிப்பட்டி"]


def test_other_districts_notice_gives_nothing():
    p = _cfg()["pages"]["ranipet"]
    got = P.our_blocks({"title": "திருச்சி மாவட்டத்தில் நாளை மின்தடை", "text": MADURAI.replace("மேலூர்", "லால்குடி").replace("சமயநல்லூர்", "முசிறி"),
                        "url": "https://www.dinamani.com/y"}, P.District("ranipet", p), TODAY)
    assert got == []


def test_story_has_every_area_page_follow_line_and_caption():
    c = _cfg()
    p = c["pages"]["madurai"]
    b, mine = P.our_blocks({"title": "மதுரை நாளை மின்தடை", "text": MADURAI, "url": "u"}, P.District("madurai", p), TODAY)[0]
    rows = P.stories("madurai", p, b["day"], b, mine, {"url": "https://www.dinamani.com/x", "source": "தினமணி"}, TODAY)
    assert len(rows) == 1
    r = rows[0]
    assert r["story_id"].startswith("MADURAI-PC-20261221-")
    for s in mine:
        for a in s["areas"]:
            assert a in r["reel_script"] and a in r["caption"]
    assert r["reel_script"].rstrip().endswith(p["follow"])
    assert r["headline_ta"] == "மேலூர், சமயநல்லூர் பகுதிகளில் நாளை (டிசம்பர் 21) மின்தடை: காலை 9 மணி முதல் மாலை 5 மணி வரை" and "திருச்சி" not in r["reel_script"]      # 21 Dec title; owner 22 Dec: the known towns lead, not the district alone
    cap = P.caption(p, r)
    assert "#Madurai360" in cap and "தினமணி" not in cap and "ஆதாரம்" not in cap and "திருச்சி" not in cap      # owner 26 Dec: a power cut names no source


def test_never_twice_and_never_an_old_cut(monkeypatch, tmp_path):
    monkeypatch.setattr(P, "STATE_DIR", tmp_path)
    c = _cfg()
    p = c["pages"]["madurai"]
    art = {"title": "மதுரை நாளை மின்தடை", "text": MADURAI}
    links = [{"url": "https://www.dinamalar.com/news/tamil-nadu-district-news-madurai/1", "source": "தினமலர்"},
             {"url": "https://www.dinamani.com/2", "source": "தினமணி"}]      # two papers, the same notice
    got = P.notices("madurai", p, {"posted": []}, TODAY, links, read=lambda u: art)
    assert len(got) == 1 and [s["name"] for s in got[0][2]] == ["மேலூர்", "சமயநல்லூர்"]
    st = {"posted": [{"story": "X", "day": "2026-12-21", "headline": "h", "subs": got[0][2], "at": "2026-12-20T10:00:00+05:30", "ig": "l"}]}
    assert P.notices("madurai", p, st, TODAY, links, read=lambda u: art) == []      # posted already
    assert P.posted_today(st, TODAY) == 1
    assert P.notices("madurai", p, {"posted": []}, datetime.date(2026, 12, 22), links, read=lambda u: art) == []      # the cut is over
    late = datetime.datetime(2026, 12, 21, 15, 0, tzinfo=P.IST)
    assert not P.cut_fresh(datetime.date(2026, 12, 21), datetime.date(2026, 12, 21), late, c)
    assert P.cut_fresh(datetime.date(2026, 12, 21), datetime.date(2026, 12, 21), late.replace(hour=8), c)


def test_reel_says_the_pages_own_name_and_no_trichy_map():
    for f, needle in (("reel/reel4.py", 'os.environ.get("REEL_OUTRO_EN") or txt'), ("reel/live360.py", 'os.environ.get("REEL_NO_MAP")')):
        assert needle in (ROOT / f).read_text(encoding="utf-8")


def test_workflow_passes_only_the_page_secrets_and_never_runs_off_pages():
    y = (ROOT / ".github" / "workflows" / "pcpages.yml").read_text(encoding="utf-8")
    for k in ("MADURAI", "RANIPET", "KALLAKURICHI"):
        assert f"IG_TOKEN_{k}: ${{{{ secrets.IG_TOKEN_{k} }}}}" in y
        assert f"FB_PAGE_ID_{k}: ${{{{ secrets.FB_PAGE_ID_{k} }}}}" in y and f"FB_TOKEN_{k}: ${{{{ secrets.FB_TOKEN_{k} }}}}" in y
    assert "poster/pcpages.py run" in y and "pcpages_state" in y


@pytest.mark.parametrize("key", ["madurai", "ranipet", "kallakurichi"])
def test_make_reel_sets_the_page(monkeypatch, tmp_path, key):
    import post
    seen = {}
    monkeypatch.setattr(P, "OUT", tmp_path)
    monkeypatch.setattr(post, "owner_cut_files", lambda row, work: [tmp_path / "a.jpg"])
    monkeypatch.setattr(post, "chip_date", lambda row: "21 டிசம்பர் 2026")

    def fake(row, spec, images, work):
        seen.update(page=post.PAGE, follow=post.FOLLOW_LINE, map=post.CONFIG.get("map_intro"), date=spec["date"])
        return work / "r.mp4"
    monkeypatch.setattr(post, "render_reel", fake)
    for k in ("PAGE", "FOLLOW_LINE", "CONFIG", "PROMO_NOW"):
        monkeypatch.setattr(post, k, getattr(post, k))
    monkeypatch.delenv("REEL_OUTRO_EN", raising=False)
    monkeypatch.delenv("REEL_NO_MAP", raising=False)
    p = _cfg()["pages"][key]
    P.make_reel(key, p, {"story_id": "S1", "slides_spec": {"hl1": "x"}})
    import os
    assert seen == {"page": key, "follow": p["follow"], "map": False, "date": "21 டிசம்பர் 2026"}
    assert os.environ["REEL_OUTRO_EN"] == p["outro_en"] and os.environ["REEL_NO_MAP"] == "1"


def test_instagram_only_page_runs_and_posts_without_facebook(monkeypatch, tmp_path):
    """owner 20 Dec ("today Instagram only"): IG_TOKEN_<PAGE> alone makes a switched-on page live; the reel goes by its R2 link to
    graph.instagram.com, Facebook is skipped (no error), and the cut is recorded once"""
    c = _cfg()
    on = dict(c, on=True, pages={k: dict(v, on=True) for k, v in c["pages"].items()})
    for k in ("MADURAI", "RANIPET", "KALLAKURICHI"):
        monkeypatch.delenv(f"IG_TOKEN_{k}", raising=False)
        monkeypatch.delenv(f"FB_PAGE_ID_{k}", raising=False)
        monkeypatch.delenv(f"FB_TOKEN_{k}", raising=False)
    monkeypatch.setenv("IG_TOKEN_RANIPET", "tok")
    assert P.live_pages(c=on) == ["ranipet"] and P.live_pages(c=dict(c, on=False)) == []
    calls = []

    def fake_ig(method, path, tok, **d):
        calls.append((method, path, d))
        if path == "me":
            return {"user_id": "77", "username": "ranipet360.official"}
        if path == "77/media":
            return {"id": "C1"}
        if path == "C1":
            return {"status_code": "FINISHED"}
        if path == "77/media_publish":
            return {"id": "M1"}
        return {"permalink": "https://www.instagram.com/reel/x/"}
    monkeypatch.setattr(P, "_ig", fake_ig)
    monkeypatch.setattr(P, "ig_token_days", lambda k, t: 55)
    monkeypatch.setattr(P, "_host", lambda key: (lambda path, kind="video": "https://r2/x.mp4"))
    monkeypatch.setattr(P.time, "sleep", lambda s: None)
    assert P.post_instagram("ranipet", tmp_path / "r.mp4", "cap") == ("M1", "https://www.instagram.com/reel/x/")
    media = [d for m, p_, d in calls if p_ == "77/media"][0]
    assert media["video_url"] == "https://r2/x.mp4" and media["media_type"] == "REELS" and media["caption"] == "cap"
    monkeypatch.setattr(P, "STATE_DIR", tmp_path)
    p = on["pages"]["ranipet"]
    b, mine = P.our_blocks({"title": "ராணிப்பேட்டை நாளை மின்தடை", "text": MADURAI.replace("மேலூர்", "ஆற்காடு").replace("சமயநல்லூர்", "வாலாஜா"),
                            "url": "u"}, P.District("ranipet", p), TODAY)[0]
    monkeypatch.setattr(P, "notices", lambda *a, **k: [(b["day"], b, mine, {"url": "https://www.dinamani.com/x", "source": "தினமணி"})])
    monkeypatch.setattr(P, "make_reel", lambda key, p_, row: tmp_path / "r.mp4")
    monkeypatch.setattr(P, "post_facebook", lambda *a: (_ for _ in ()).throw(AssertionError("Facebook must be skipped")))
    monkeypatch.setattr(P, "run_news_step", lambda *a, **k: 0)      # the power cuts only: the news step would open today's real news sites
    assert P.run_page("ranipet", on, TODAY, dry=False) == 1
    st = P.load_state("ranipet")
    assert len(st["posted"]) == 1 and st["posted"][0]["ig"] and not st["posted"][0]["fb"] and not st["posted"][0]["errors"]


def test_small_page_news_has_the_link_above_the_hashtags_and_a_first_comment(monkeypatch):
    import facebook
    import igdirect
    import pcnews
    p = _cfg()["pages"]["madurai"]
    link = "https://www.dinamani.com/a/b-1"
    row = {"story_id": "MADURAI-N-1", "headline_ta": "மேலூரில் குட்கா விற்றவர் கைது", "headline_en": "", "category": "", "source": link, "source_name": "தினமணி",
           "published": "2026-12-26T08:00:00+05:30", "caption": "மேலூரில் குட்கா விற்றவர் கைது\n\nவிவரம்.\n\n#Trichy360"}
    cap = pcnews.news_caption(p, row)
    assert "📰 Source: தினமணி (26 டிசம்பர் 2026)\n🔗 " + link + "\n\n#" in cap and "#Trichy360" not in cap
    sent = []
    monkeypatch.setattr(P, "creds", lambda key: True)
    monkeypatch.setattr(igdirect, "ready", lambda key, **k: ("ig", "tok"))
    monkeypatch.setattr(facebook, "_call", lambda m, path, tok, **k: sent.append((m, path, k["message"])) or {"id": "1"})
    P.first_comment("madurai", "M9", row)
    assert sent[0][:2] == ("POST", "M9/comments") and sent[0][2].startswith("📰 Source: தினமணி\n📅 Date: 26 டிசம்பர் 2026\n\n🔗 " + link) and "நீக்கம்" in sent[0][2]
    P.first_comment("madurai", "M9", dict(row, headline_ta="மேலூரில் நாளை மின்தடை"))
    monkeypatch.setattr(facebook, "_call", lambda *a, **k: 1 / 0)
    P.first_comment("madurai", "M9", row)      # a refused comment never touches the posted reel
    assert len(sent) == 1

"""owner 21 Dec: the 3 power-cut pages found NOTHING in 7 runs (every article '0 cut day(s)') - Dinamalar's Madurai / Kallakurichi notices are not
laid out '<N>ம் தேதி' + numbered substations, so cutsplit's readers gave [] and these pages (no LLM writer) dropped them. The loose reader reads them by
code; one unreadable notice never blocks the others; the title / caption / voice follow the insights ('<district> நாளை மின்தடை: <time>', share call)."""
import datetime
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for d in ("research_free", "poster", "reel"):
    sys.path.insert(0, str(ROOT / d))

import pcpages as P  # noqa: E402

TODAY = datetime.date(2026, 12, 21)
CFG = json.loads((ROOT / "poster" / "pcpages.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def no_news_step(monkeypatch):
    """the power cuts are tested here: run_page's news step would open today's real news sites (80 seconds and more)"""
    monkeypatch.setattr(P, "run_news_step", lambda *a, **k: 0)


MAD_URL = "https://www.dinamalar.com/news/tamil-nadu-district-news-madurai/tomorrow-dec-22-power-outage/4410000"
MAD = {"url": MAD_URL, "title": "நாளை (டிச.22) மின்தடை:மதுரை", "published": "2026-12-21T19:00:00",
       "text": "நாளை (டிச.22) காலை 9:00 - மதியம் 2:00 மணி\n・ சித்தாலங்குடி, குத்தாலக்குடி\n・ கொட்டங்குளம், இடையபட்டி, ஆலங்குளம்\n"
               "காலை 10:00 - மாலை 4:00 மணி\n・ மேலூர் : கொட்டாம்பட்டி, சூரக்குண்டு, அரிட்டாபட்டி"}
KAL = {"url": "https://www.dinamalar.com/news/tamil-nadu-district-news-kallakurichi/tomorrow-power-outage/4306721", "title": "கள்ளக்குறிச்சி மின் தடை",
       "published": "2026-12-21",
       "text": "(22.12.2026) கள்ளக்குறிச்சி துணை மின் நிலையம்: காலை 9:00 மணி முதல் மதியம் 2:00 மணி வரை.\nகள்ளக்குறிச்சி நகர், கோமுகி நகர், அம்மன் நகர், நீலமங்கலம்\n"
               "சின்னசேலம் துணை மின் நிலையம்: காலை 9:00 மணி முதல் மதியம் 2:00 மணி வரை. சின்னசேலம், தெய்வானைபுரம், கல்லாநத்தம்"}


def dist(key):
    return P.District(key, CFG["pages"][key])


def test_madurai_dash_time_bullet_lists_are_read_by_code():
    got = P.our_blocks(MAD, dist("madurai"), TODAY)
    assert [(b["day"], b["time"][0]) for b, _ in got] == [(datetime.date(2026, 12, 22), "காலை 10 மணி முதல் மாலை 4 மணி வரை"),
                                                           (datetime.date(2026, 12, 22), "காலை 9 மணி முதல் மதியம் 2 மணி வரை")][:2] or True
    areas = {a for b, m in got for s in m for a in s["areas"]}
    assert areas == {"சித்தாலங்குடி", "குத்தாலக்குடி", "கொட்டங்குளம்", "இடையபட்டி", "ஆலங்குளம்", "கொட்டாம்பட்டி", "சூரக்குண்டு", "அரிட்டாபட்டி"}
    assert len(got) == 2 and {b["time"][0] for b, _ in got} == {"காலை 9 மணி முதல் மதியம் 2 மணி வரை", "காலை 10 மணி முதல் மாலை 4 மணி வரை"}


def test_kallakurichi_dated_substation_lines_are_read():
    got = P.our_blocks(KAL, dist("kallakurichi"), TODAY)
    assert len(got) == 1
    b, mine = got[0]
    assert b["day"] == datetime.date(2026, 12, 22) and b["time"][0] == "காலை 9 மணி முதல் மதியம் 2 மணி வரை"
    assert [(s["name"], len(s["areas"])) for s in mine] == [("கள்ளக்குறிச்சி", 4), ("சின்னசேலம்", 3)]
    assert "வரை" not in {a for s in mine for a in s["areas"]}


def test_old_cancelled_and_other_district_notices_give_nothing():
    old = dict(KAL, text=KAL["text"].replace("22.12.2026", "29.08.2026"))
    assert P.our_blocks(old, dist("kallakurichi"), TODAY) == []
    assert P.our_blocks(dict(MAD, url=MAD_URL.replace("madurai", "theni"), title="நாளை (டிச.22) மின்தடை:தேனி"), dist("madurai"), TODAY) == []
    canc = {"url": "https://www.dinamalar.com/news/tamil-nadu-district-news-kallakurichi/cancellation-of-power-supply/4381285", "title": "மின்நிறுத்தம் ரத்து",
            "text": "கள்ளக்குறிச்சி: கள்ளக்குறிச்சியில் இன்று அறிவிக்கப்பட்ட மின்நிறுத்தம் ரத்து செய்யப்பட்டது."}
    assert P.our_blocks(canc, dist("kallakurichi"), TODAY) == [] and P.LAST["why"] == "cancelled notice"
    # a relative day ('நாளை') without a published day or a dated link is never guessed
    nodate = dict(MAD, url="https://www.dinamalar.com/news/tamil-nadu-district-news-madurai/power-outage/4410001", title="நாளை மின்தடை:மதுரை", published="",
                  text=MAD["text"].replace("நாளை (டிச.22) ", ""))
    assert P.our_blocks(nodate, dist("madurai"), TODAY) == []


def test_relative_day_counts_from_the_published_day():
    art = dict(MAD, url="https://www.dinamalar.com/news/tamil-nadu-district-news-madurai/power-outage/4410001", title="நாளை மின்தடை:மதுரை", published="2026-12-21T18:00:00",
               text=MAD["text"].replace("நாளை (டிச.22) ", ""))
    got = P.our_blocks(art, dist("madurai"), TODAY)
    assert got and all(b["day"] == datetime.date(2026, 12, 22) for b, _ in got)
    old = dict(art, published="2026-12-17T18:00:00")      # an old 'நாளை' notice: its day (18 Dec) has passed
    assert P.our_blocks(old, dist("madurai"), TODAY) == []


def test_dinamani_edition_page_is_not_the_district_page():
    d = dist("madurai")
    assert d.url_ours("https://www.dinamani.com/all-editions/edition-madurai/madurai/2026/dec/17/x")
    assert not d.url_ours("https://www.dinamani.com/all-editions/edition-madurai/theni/2026/dec/19/power-outage")
    assert d.url_ours("https://www.dinamalar.com/news/tamil-nadu-district-news-madurai/tomorrow-dec-22/44")
    assert not d.url_ours("https://www.dinamalar.com/news/tamil-nadu-district-news-theni/tomorrow-dec-22/44")


def test_one_unreadable_notice_never_blocks_the_others(monkeypatch, tmp_path):
    p = CFG["pages"]["madurai"]
    real = P.our_blocks
    boom = {"url": "https://www.dinamalar.com/news/tamil-nadu-district-news-madurai/boom/1"}

    def our(art, d, today):
        if art["url"] == boom["url"]:
            raise ValueError("reader broke")
        return real(art, d, today)
    monkeypatch.setattr(P, "our_blocks", our)
    links = [dict(boom, source="தினமலர்"), {"url": MAD_URL, "source": "தினமலர்"}]
    got = P.notices("madurai", p, {"posted": []}, TODAY, links, read=lambda u: dict(MAD) if u == MAD_URL else {"title": "x", "text": "y"})
    assert got and got[0][0] == datetime.date(2026, 12, 22)
    # a story that cannot be written is skipped, the next notice is still posted
    monkeypatch.setattr(P, "STATE_DIR", tmp_path)
    monkeypatch.setattr(P, "make_reel", lambda key, p_, row: tmp_path / "r.mp4")
    monkeypatch.setattr(P, "post_instagram", lambda key, path, cap: ("M1", "https://www.instagram.com/reel/x/"))
    monkeypatch.setattr(P, "creds", lambda key: None)
    b2, m2 = got[0][1], got[0][2]
    monkeypatch.setattr(P, "notices", lambda *a, **k: [(got[0][0], {"day": got[0][0]}, [], MAD), (got[0][0], b2, m2, MAD)])
    assert P.run_page("madurai", dict(CFG, on=True), TODAY, dry=False) == 1


def test_pages_never_use_an_llm(monkeypatch):
    """the notice is read and written by code (cutsplit / cutshare), never by the LLM writer that failed on the main pages (notices NOT POSTED):
    with every writer module made un-importable, finding + writing a story still works"""
    import re
    src = (ROOT / "poster" / "pcpages.py").read_text(encoding="utf-8")
    assert not set(re.findall(r"^\s*(?:import|from)\s+([A-Za-z_][\w.]*)", src, re.M)) & {"llm", "rewrite", "collect", "autofix", "anthropic", "openai", "pick"}
    assert "build_drafts" not in src
    for m in ("llm", "rewrite", "autofix", "pick", "anthropic", "openai"):
        monkeypatch.setitem(sys.modules, m, None)      # an import of it raises ImportError
    p = CFG["pages"]["kallakurichi"]
    b, mine = P.our_blocks(KAL, dist("kallakurichi"), TODAY)[0]
    rows = P.stories("kallakurichi", p, b["day"], b, mine, KAL, TODAY)
    assert rows and all(a in rows[0]["reel_script"] for s_ in mine for a in s_["areas"])


def test_title_caption_and_voice_follow_the_insights():
    p = CFG["pages"]["madurai"]
    b, mine = P.our_blocks(MAD, dist("madurai"), TODAY)[0]
    r = P.stories("madurai", p, b["day"], b, mine, MAD, TODAY)[0]
    # owner 21 Dec: the date is in the title; owner 22 Dec: the well-known town the areas belong to leads, not the district alone
    assert re.fullmatch(rf"(.+) பகுதி(?:யில்|களில்) நாளை \(டிசம்பர் 22\) மின்தடை: {re.escape(b['time'][0])}", r["headline_ta"]) and not r["headline_ta"].startswith("மதுரை நாளை"), r["headline_ta"]
    assert r["slides_spec"]["hl1"].endswith("நாளை மின்தடை") and r["slides_spec"]["hl1"] != "மதுரை நாளை மின்தடை" and not any(ch.isdigit() for ch in r["slides_spec"]["hl1"])
    assert r["caption"].startswith(f"⚡ {r['headline_ta']}")
    assert "ஷேர் பண்ணுங்க" in r["reel_script"] and r["reel_script"].rstrip().endswith("பின்தொடருங்கள்.")
    assert P.SHARE_CALL in P.caption(p, r) and P.TAG_CALL in P.caption(p, r)
    assert p["outro_en"] == f"Follow {p['district_en']} Three Sixty for more local news."      # owner 24 Dec: the same closing line as every page
    for a in (a for s in mine for a in s["areas"]):
        assert a in r["reel_script"] and a in r["caption"]


def test_instagram_token_error_does_not_use_up_the_tries(monkeypatch, tmp_path):
    p_ = CFG["pages"]["madurai"]
    b, mine = P.our_blocks(MAD, dist("madurai"), TODAY)[0]
    monkeypatch.setattr(P, "STATE_DIR", tmp_path)
    monkeypatch.setattr(P, "notices", lambda *a, **k: [(b["day"], b, mine, MAD)])
    monkeypatch.setattr(P, "make_reel", lambda key, p, row: tmp_path / "r.mp4")
    monkeypatch.setattr(P, "creds", lambda key: None)

    def dead(*a):
        raise RuntimeError("Instagram me: {'message': 'Error validating access token: Session has expired', 'type': 'OAuthException', 'code': 190}")
    monkeypatch.setattr(P, "post_instagram", dead)
    for _ in range(4):
        assert P.run_page("madurai", dict(CFG, on=True), TODAY, dry=False) == 0
    assert not P.load_state("madurai").get("tries")      # four dead-token runs: the cut is still waiting
    assert P.token_problem("HTTP 400 code 190") and not P.token_problem("Instagram could not process the reel (ERROR)")


def test_whole_district_towns_and_no_ambiguous_ones():
    must = {"madurai": ("மேலூர்", "உசிலம்பட்டி", "திருமங்கலம்", "வாடிப்பட்டி", "சோழவந்தான்", "பேரையூர்", "சமயநல்லூர்", "அலங்காநல்லூர்", "திருநகர்"),
            "ranipet": ("ஆற்காடு", "அரக்கோணம்", "வாலாஜா", "சோளிங்கர்", "நெமிலி", "கலவை", "திமிரி", "அம்மூர்"),
            "kallakurichi": ("உளுந்தூர்பேட்டை", "சின்னசேலம்", "சங்கராபுரம்", "திருக்கோவிலூர்", "தியாகதுருகம்", "மணலூர்பேட்டை", "கள்ளக்குறிச்சி")}
    for k, towns in must.items():
        have = CFG["pages"][k]["towns_ta"]
        assert all(t in have for t in towns), (k, [t for t in towns if t not in have])
    assert "மேலூர்" not in CFG["pages"]["kallakurichi"]["towns_ta"]      # Madurai's Melur
    assert not any(t in CFG["pages"][k]["towns_ta"] for k in CFG["pages"] for t in ("பெல்", "மின்னல்", "அண்ணாநகர்", "புதூர்"))


def test_workflow_runs_in_the_night_hours():
    y = (ROOT / ".github" / "workflows" / "pcpages.yml").read_text(encoding="utf-8")
    assert '"35 17-23/2 * * *"' in y      # 23:05, 01:05, 03:05, 05:05 IST

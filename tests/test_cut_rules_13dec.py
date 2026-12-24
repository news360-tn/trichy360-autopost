"""owner 13 Dec 22:32 - the power-cut standard locked on all 7 pages (same file on every page; the page's own place lists decide what is
'ours'):
  1. VOICE LIST RULE: after '<substation> துணை மின் நிலையம் – N இடங்கள்.' ALL its areas are read one after another; nothing sits inside a
     list; a day too long for one reel is split BY SUBSTATION (never inside a list) into stories of the same date (the 47-area case)
  2. SPLIT RULES: several days -> one story per day; several districts -> each page writes only its own district's part; districts that
     are not our pages (Madurai, Villupuram, Pudukkottai ...) are ignored - no story
  3. DUPLICATES are judged per AREA + cut DAY (any paper, any source, any page), never per source
  4. CROSS-PAGE ROUTING without a token: every page reads the neighbouring listings / multi-district articles and takes its own part"""
import datetime
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))

import allnews  # noqa: E402
import cutshare  # noqa: E402
import cutsplit as S  # noqa: E402

TODAY = datetime.date(2026, 12, 13)
IST = S.IST
NOW = datetime.datetime(2026, 12, 13, 22, 40, tzinfo=IST)
D = cutshare._district()
NOTICE = (ROOT / "tests" / "data" / "cut_4402517.txt").read_text(encoding="utf-8")
NOTICE_PAGE = (ROOT / "tests" / "data" / "cut_4402517_page.txt").read_text(encoding="utf-8")
NOTICE_TITLE = "நாளைய மின்தடை (14ம் தேதி)"
RAW = (ROOT / "tests" / "data" / "samayam_136694710.txt").read_text(encoding="utf-8")
SAM_TITLE = RAW.split("\n")[0].replace("TITLE: ", "")
SAM_TEXT = RAW.split("=====TEXT START=====")[1].split("=====TEXT END=====")[0]
COIMBATORE_PAGE = bool(allnews.has_place("நெகமம்") and allnews.has_place("பொள்ளாச்சி"))
TIRUPUR_PAGE = bool(allnews.has_place("உடுமலை"))


def _notice(recent=None, text=NOTICE_PAGE):
    return S.build_drafts({"title": NOTICE_TITLE, "text": text}, allnews, D, TODAY, recent)


def _sub(name, areas):
    return {"name": name, "areas": areas, "office": ""}


# ---------------------------------------------------------------- 1. voice list rule
def test_every_built_script_reads_each_list_in_one_piece():
    for out in (_notice(), S.build_drafts({"title": SAM_TITLE, "text": SAM_TEXT}, allnews, D, TODAY)):
        for day, d in out or []:
            assert S.voice_ok(d["reel_script"], d["_cut_subs"]), S.list_gaps(d["reel_script"], d["_cut_subs"])
            for sub in d["_cut_subs"]:
                if sub["name"]:
                    head = f"{sub['name']} துணை மின் நிலையம். {', '.join(sub['areas'])}."
                    assert head in d["reel_script"], head      # header, then ALL its areas one after another


def test_extra_sentences_only_after_the_whole_list():
    for day, d in _notice() or []:
        script = d["reel_script"]
        last = d["_cut_subs"][-1]["areas"][-1]
        tail = script[script.rindex(last) + len(last):]
        assert "பின்தொடருங்கள்" not in script[:script.rindex(last)], "the follow line sits inside the lists"
        assert tail.strip(" .") == "" or "பின்தொடரு" in tail
    # the share line is added behind the lists too
    if _notice():
        d = _notice()[0][1]
        shared = cutshare._script_share(d["reel_script"])
        assert S.voice_ok(shared, d["_cut_subs"])


def test_validator_flags_a_list_cut_in_two_and_the_fix_moves_the_extra_sentence_behind_it():
    groups = [{"name": "அ", "areas": ["ஆலந்துறை", "பூலுவபட்டி", "தாளியூர்", "கரடிமடை", "சொக்கனூர்"]}]
    bad = "கோவை ஆலந்துறை பகுதியில் நாளை மின்தடை. மொத்தம் 5 பகுதிகளில் மின்தடை. அ துணை மின் நிலையம் – 5 இடங்கள். ஆலந்துறை, பூலுவபட்டி, தாளியூர். இந்த செய்தியை ஷேர் செய்யுங்கள். கரடிமடை, சொக்கனூர்."
    assert S.list_gaps(bad, groups)
    fixed = S.move_gaps_after(bad, groups)
    assert S.voice_ok(fixed, groups) and fixed.index("ஷேர்") > fixed.index("சொக்கனூர்")
    ok = "கோவை ஆலந்துறை பகுதியில் நாளை மின்தடை. அ துணை மின் நிலையம் – 5 இடங்கள். ஆலந்துறை, பூலுவபட்டி, தாளியூர், கரடிமடை, சொக்கனூர். ஷேர் செய்யுங்கள்."
    assert S.voice_ok(ok, groups) and S.move_gaps_after(ok, groups) == ok


def test_long_47_area_day_is_split_by_substation_never_inside_a_list(monkeypatch):
    monkeypatch.setattr(S, "script_word_limit", lambda: 222)      # owner 22 Dec: the live limit is 400 words (one notice = one reel); the split rule itself is checked at the old 230
    mk = lambda tag, n: [f"{tag}{i} மேல் பாளையம் நகர்" for i in range(n)]      # three-word areas: 47 of them do not fit one reel
    subs = [_sub("முதல்", mk("அ", 22)), _sub("இரண்டாம்", mk("ஆ", 22)), _sub("மூன்றாம்", mk("இ", 25))]      # owner 20 Dec: 230-word reels - 69 areas still split
    block = {"day": datetime.date(2026, 12, 14), "time": ("காலை 10 மணி முதல் மாலை 3 மணி வரை", "காலை 10 – மாலை 3"), "subs": subs}
    groups = S.pack_subs(block, subs, TODAY)
    assert len(groups) >= 2
    assert [s["name"] for g in groups for s in g] == ["முதல்", "இரண்டாம்", "மூன்றாம்"]      # order kept, none lost, none doubled
    assert all(s["areas"] == next(o for o in subs if o["name"] == s["name"])["areas"] for g in groups for s in g)      # never cut inside a list
    for g in groups:
        head, script, caption, n = S.story_text(block, g, D, "", TODAY, "அ0 மேல் பாளையம் நகர்")
        assert n == sum(len(s["areas"]) for s in g) and "டிசம்பர் 14" in head      # the same date on every part
        assert S.voice_ok(script, [{"name": s["name"], "areas": s["areas"]} for s in g])
        assert len(script.split()) <= S.script_word_limit() or len(g) == 1
        for s in g:
            assert ", ".join(s["areas"]) in script
    # one substation alone that is longer than the limit stays whole (the reel runs at the power-cut maximum, nothing is cut)
    big = [_sub("ஒன்று", mk("ஈ", 60))]
    assert S.pack_subs(block, big, TODAY) == [big]


def test_real_notice_stays_one_story_per_day_when_it_fits():
    out = _notice() or []
    days = [d for d, _ in out]
    assert len(days) == len(set(days))      # 14 + 15 Dec, one story each - no needless split


# ---------------------------------------------------------------- 2. split rules
def test_one_source_several_days_gives_one_story_per_day():
    out = _notice()
    if COIMBATORE_PAGE:
        assert [d for d, _ in out] == [datetime.date(2026, 12, 14), datetime.date(2026, 12, 15)]
    elif TIRUPUR_PAGE:
        assert [d for d, _ in out] == [datetime.date(2026, 12, 14)]
    else:
        assert out == []


def test_districts_that_are_not_our_pages_are_ignored():
    swap = {"சேலம்": "மதுரை", "கோவை": "விழுப்புரம்", "திருப்பூர்": "தேனி"}
    text = SAM_TEXT
    for old, new in swap.items():
        text = re.sub(old + r"(\s*(?:/[^\s]+)?\s*மின்\s*தடை\s*பகுதிகள்)", new + r"\1", text)
    secs = S.parse_districts(text, SAM_TITLE, TODAY)
    assert {b["district"] for b in secs} >= {"மதுரை", "விழுப்புரம்", "தேனி", "புதுக்கோட்டை"}
    # none of those is one of the 7 pages: every page gets NOTHING from them (no story, no reel)
    out = S.build_drafts({"title": SAM_TITLE, "text": text}, allnews, D, TODAY)
    assert out == []
    assert S.LAST["why"] == "other district"


def test_each_page_writes_only_its_own_district_section():
    out = S.build_drafts({"title": SAM_TITLE, "text": SAM_TEXT}, allnews, D, TODAY)
    sizes = {"சேலம்": 22, "கோவை": 22, "திருப்பூர்": 13, "புதுக்கோட்டை": 1}
    mine = [k for k in sizes if S.own_district(k, allnews)]
    if not mine:
        assert out == []
    else:
        assert len(out) == 1


# ---------------------------------------------------------------- 3. duplicate rule: per area + day
def _row(head, subs, day_word="நாளை (டிசம்பர் 14)"):
    return {"headline_ta": head.replace("DAY", day_word), "reel_script": " ".join(", ".join(s["areas"]) + "." for s in subs),
            "researched": "13 Dec 2026, 10:00", "source": "https://www.dinamani.com/x/1"}


def test_same_area_same_day_is_not_posted_again_from_any_paper():
    blocks = S.parse_notice(f"{NOTICE_TITLE}\n{NOTICE_PAGE}", TODAY)
    if not (COIMBATORE_PAGE or TIRUPUR_PAGE):
        pytest.skip("a page without a substation of this notice")
    d14 = blocks[0]["subs"]
    name = "சாலைப்புதூர்" if COIMBATORE_PAGE else "இந்திரா நகர்"
    filed = next(s for s in d14 if s["name"] == name)
    # another paper's story of the SAME substation (different headline, different time) - e.g. Tirupur RN-756 (9-5 vs 10-3)
    recent = [_row(f"{'உடுமலை இந்திரா நகர்' if TIRUPUR_PAGE else 'நெகமம் சாலைப்புதூர்'} பகுதியில் DAY மின்தடை காலை 9 முதல் மாலை 5 வரை", [filed])]
    out = _notice(recent)
    days_left = [d for d, _ in out or []]
    if TIRUPUR_PAGE:
        assert out == [] and S.LAST["why"] == "already filed"      # no repost for the time conflict
    else:
        assert datetime.date(2026, 12, 14) not in days_left and datetime.date(2026, 12, 15) in days_left      # 14 Dec filed, 15 Dec still written
    # the same area on ANOTHER day is not covered
    recent = [_row("DAY மின்தடை", [filed], "நாளை மறுநாள் (டிசம்பர் 15)")]
    assert datetime.date(2026, 12, 14) in [d for d, _ in _notice(recent) or []]


def test_a_different_substation_of_the_same_day_is_posted():
    if not COIMBATORE_PAGE:
        pytest.skip("needs two own substations of one day (the Coimbatore pages)")
    blocks = S.parse_notice(f"{NOTICE_TITLE}\n{NOTICE_PAGE}", TODAY)
    a = next(s for s in blocks[0]["subs"] if s["name"] == "சாலைப்புதூர்")
    sam = S.parse_districts(SAM_TEXT, SAM_TITLE, TODAY)
    other = next(b for b in sam if b["district"] == "கோவை")["subs"][0]
    recent = [_row("கோவை DAY மின்தடை", [other])]      # the Samayam list of the same day (another paper) is filed
    out = _notice(recent)
    assert datetime.date(2026, 12, 14) in [d for d, _ in out], "சாலைப்புதூர் areas partly overlap the Samayam list but are not 'filed' by it"
    # a story that names every substation of its day is a duplicate; one with a fresh substation is not
    d = out[0][1]
    assert not S.all_filed(d, recent)
    assert S.all_filed(d, recent + [_row("கோவை DAY மின்தடை", d["_cut_subs"])])


def test_substation_filter_keeps_the_rest_of_a_notice():
    subs = [_sub("முதல்", ["அலம்", "பாளை", "செம்மேடு", "கீழ்வலசு"]), _sub("இரண்டாம்", ["நாகர்", "காரை", "வடமலை"])]
    day = datetime.date(2026, 12, 14)
    recent = [{"headline_ta": "கோவை நாளை (டிசம்பர் 14) மின்தடை", "reel_script": "அலம், பாளை, செம்மேடு, கீழ்வலசு.", "researched": "13 Dec 2026, 09:00"}]
    left = S.fresh_subs(day, subs, recent, TODAY)
    assert [s["name"] for s in left] == ["இரண்டாம்"]
    assert S.fresh_subs(datetime.date(2026, 12, 15), subs, recent, TODAY) == subs      # another day: nothing is covered


# ---------------------------------------------------------------- 4. cross-page routing (no token)
def test_neighbour_pages_exclude_own_and_include_the_other_pages():
    import sources
    slug = getattr(sources, "DISTRICT", None) or sources.LIST_URL.rsplit("/", 1)[-1]
    own = [(n, u) for n, u in S.neighbour_pages(slug)]
    urls = [u for _, u in own]
    assert not any(u.endswith(slug) for u in urls)
    assert len(urls) >= 6 and all(u.startswith("https://www.dinamalar.com/news/tamil-nadu-district-news-") for u in urls)
    assert {"coimbatore", "salem", "erode", "karur", "tiruppur", "trichy", "namakkal"} - {n for n, _ in own} == {next(
        k for k, v in S.DINAMALAR_PAGES.items() if v == slug)}
    assert S.power_slug("https://www.dinamalar.com/news/tamil-nadu-district-news-coimbatore/4402517/power-shutdown-in-coimbatore-tomorrow")
    assert not S.power_slug("https://www.dinamalar.com/news/tamil-nadu-district-news-coimbatore/4402518/temple-festival-begins")


def _powercut():
    import powercut
    return powercut


def test_dinamalar_notice_each_page_takes_its_own_part(monkeypatch):
    P = _powercut()
    it = {"url": "https://www.dinamalar.com/news/tamil-nadu-district-news-coimbatore/4402517/power-cut-tomorrow", "published": ""}
    n, why = P._own_part(it, NOTICE_TITLE, NOTICE_PAGE, TODAY, NOW) or (None, "none")
    subs = {(s["day"], s["name"]) for s in (n or {}).get("subs", [])}
    if COIMBATORE_PAGE:
        assert subs == {("2026-12-14", "சாலைப்புதூர்"), ("2026-12-15", "கோமங்கலம்புதூர்")}
        assert n["days"] == ["2026-12-14", "2026-12-15"] and n["multi"]
    elif TIRUPUR_PAGE:      # the Udumalai / Indira Nagar part of a COIMBATORE-filed article is picked up by Tirupur by itself
        assert subs == {("2026-12-14", "இந்திரா நகர்")} and n["days"] == ["2026-12-14"]
        assert len(n["areas"]) == 14
    else:
        assert n is None and why == "other district"


def test_check_opens_a_neighbour_filed_article_and_keeps_our_part(monkeypatch):
    P = _powercut()
    art = {"title": NOTICE_TITLE, "text": NOTICE_PAGE, "published": "", "url": "u"}
    monkeypatch.setattr(allnews, "article_any", lambda u: art)
    it = {"url": "https://www.dinamalar.com/news/tamil-nadu-district-news-coimbatore/4402517/power-cut-tomorrow", "title": "", "via": "neighbour-list"}
    n, why = P.check(it, TODAY, NOW)
    if COIMBATORE_PAGE or TIRUPUR_PAGE:
        assert n and n["multi"] and why == "", why
    else:
        assert n is None and why == "other district"


def test_samayam_state_article_gives_each_page_its_district(monkeypatch):
    P = _powercut()
    it = {"url": "https://tamil.samayam.com/x/136694710.cms", "published": ""}
    n, why = P._own_part(it, SAM_TITLE, SAM_TEXT, TODAY, NOW) or (None, "")
    mine = [k for k in ("சேலம்", "கோவை", "திருப்பூர்") if S.own_district(k, allnews)]
    if mine:
        assert n and n["days"] == ["2026-12-14"] and len(n["areas"]) == {"சேலம்": 22, "கோவை": 22, "திருப்பூர்": 13}[mine[0]]
    else:
        assert n is None      # Erode / Karur / Trichy / Namakkal: no section, nothing written
    # the 4th section (Pudukkottai) is nobody's page
    assert not any(S.own_district("புதுக்கோட்டை", allnews) for _ in [0])


def test_find_judges_a_neighbour_notice_per_area_and_day():
    P = _powercut()
    it = {"url": "https://www.dinamalar.com/news/x/4402517", "published": ""}
    n, _ = P._own_part(it, NOTICE_TITLE, NOTICE_PAGE, TODAY, NOW) or (None, "")
    if not n:
        pytest.skip("no part of this notice is on this page")
    assert S.notice_fresh(n, [])
    done = {"title": "x", "areas": n["areas"], "days": n["days"], "cut_day": n["cut_day"]}
    assert not S.notice_fresh(n, [done])      # every area of every day is written already
    half = {"title": "x", "areas": n["subs"][0]["areas"], "days": [n["subs"][0]["day"]], "cut_day": n["subs"][0]["day"]}
    assert S.notice_fresh(n, [half]) == (len({s["day"] + s["name"] for s in n["subs"]}) > 1)      # another substation / day is still news


def test_merge_never_joins_a_multi_notice():
    P = _powercut()
    a = {"id": "1", "url": "u1", "title": "a", "cut_day": "2026-12-14", "multi": True}
    b = {"id": "2", "url": "u2", "title": "b", "cut_day": "2026-12-14"}
    assert P.merge_lines([a, b]) == ["u1", "u2"]


def test_apply_moves_an_interrupting_sentence_behind_the_list():
    areas = ["ஆலந்துறை", "பூலுவபட்டி", "தாளியூர்", "கரடிமடை", "சொக்கனூர்"]
    d = {"tamil_headline": f"{D} ஆலந்துறை பகுதியில் நாளை மின்தடை", "category": "மின் தடை", "english_headline": "Power cut",
         "reel_script": f"{D} ஆலந்துறை பகுதியில் நாளை மின்தடை. {D}யில் காலை 10 மணி முதல் மாலை 3 மணி வரை மின்தடை. அ துணை மின் நிலையம் – 5 இடங்கள். "
                        "ஆலந்துறை, பூலுவபட்டி, தாளியூர். இந்த செய்தியை உங்கள் நண்பர்களுக்கு ஷேர் செய்யுங்கள். கரடிமடை, சொக்கனூர். மேலும் செய்திகளுக்கு எங்கள் பக்கத்தை பின்தொடருங்கள்.",
         "caption": f"⚡ {D} நாளை மின்தடை\n\n🏘️ அ துணை மின் நிலையம்: {', '.join(areas)}.\n\n#A", "slides_spec": {"v": 3, "slides": []}}
    cutshare.apply(d, recent=[], now=NOW.replace(hour=20), source="https://x/1")
    assert S.voice_ok(d["reel_script"], S.caption_groups(d["caption"]))
    assert "இந்த செய்தியை" not in d["reel_script"]      # the writer's own share line is gone; owner 21 Dec: the short share call comes after the last area
    assert d["reel_script"].index(cutshare.CTA_VOICE) > d["reel_script"].index("சொக்கனூர்")
    assert d["reel_script"][d["reel_script"].index("பராமரிப்பு"):].startswith(f"பராமரிப்பு பணி காரணமாக இந்த மின்தடை. அ துணை மின் நிலையம். ஆலந்துறை, ")


def test_a_filed_headline_that_names_the_substation_covers_it_even_without_a_script():
    """Tirupur RN-756 'உடுமலை இந்திரா நகர் பகுதியில் நாளை (டிசம்பர் 14) மின் தடை காலை 9 முதல் மாலை 5 வரை': the Sheet row may carry no script"""
    day = datetime.date(2026, 12, 14)
    sub = _sub("இந்திரா நகர்", ["உடுமலை மின் நகர்", "இந்திரா நகர்", "சின்னப்பன்புதூர்", "ராஜாவூர்"])
    row = {"headline_ta": "உடுமலை இந்திரா நகர் பகுதியில் நாளை (டிசம்பர் 14) மின் தடை காலை 9 முதல் மாலை 5 வரை", "researched": "13 Dec 2026, 09:00"}
    assert S.fresh_subs(day, [sub], [row], TODAY) == []
    assert S.fresh_subs(datetime.date(2026, 12, 15), [sub], [row], TODAY) == [sub]      # another day is not covered
    other = _sub("சாலைப்புதூர்", ["செஞ்சேரிபுதூர்", "சின்னபுதூர்", "ஜல்லிபட்டி"])
    assert S.fresh_subs(day, [other], [row], TODAY) == [other]      # another substation of the same day is still written

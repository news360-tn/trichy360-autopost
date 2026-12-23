"""owner 22 Dec (power-cut hook): a power cut's hook must NOT say only the district or the substation - people do not recognise those. It names
the big, popular place the affected areas belong to (the municipality / town: 'ராசிபுரம் பகுதியில் நாளை மின்தடை') so that people of that town
know the cut is theirs and share it. The full area list stays in the reel body / panel / caption.

research_free/towns.json (one shared file, the same on every page) is the gazetteer of the 10 power-cut districts: per district its
corporation / municipalities / town panchayats / well-known towns with Tamil + English name, spellings and the villages / areas that belong
to each. resolve() picks the place for one cut story:
  (a) a town literally in the area list or in the substation name,
  (b) else the town most of the areas / substations belong to,
  (c) else the best-known area of the list (as the page's own place lists rank it),
  (d) else the district name - and then the biggest area name is still added.
Two towns are named when the second owns a real part of the list ('ராசிபுரம், வெண்ணந்தூர் பகுதிகளில்').

Pure text functions (no network, never raises into a caller): norm, resolve, leads, retitle, reword_voice. The same file on all pages."""
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOWNS_FILE = HERE / "towns.json"
WEIGHT = {"city": 6, "corp": 5, "mun": 4, "town": 3, "tp": 2}
# a word after a town name that still means the town itself ('நாமக்கல் நகரம்', 'சங்ககிரி ரயில் நிலையம்', 'பள்ளிபாளையம் அக்ரஹாரம்'); a road / bypass / junction
# word is never in this list ('சத்தியமங்கலம் சாலை' is a road to another town)
SUFFIX = {"நகரம்", "நகர்", "நகா", "டவுன்", "பகுதி", "அக்ரஹாரம்", "அக்ரகாரம்", "கிழக்கு", "மேற்கு", "வடக்கு", "தெற்கு", "பேருந்துநிலையம்", "ரயில்நிலையம்",
          "ரயில்வேஸ்டேஷன்", "சந்தை", "மார்க்கெட்", "புறநகர்", "நகரப்பகுதி", "பஜார்", "டவுன்ஷிப்"}
JUNK = re.compile(r"[A-Za-z]|அகற்று|சரிசெய்|மக்கள்|கவனத்|காலை|மாலை|மதியம்|பிற்பகல்|துணை\s*மின்|மணி|பராமரிப்பு|குடிநீர்|பணி|பழுது|மின்|பகுதிகள்|பகுதிகளும்|கிராமங்கள்|அனைத்து|சுற்றி|பல்வேறு|குறிப்பிட்ட|மற்றும்|மேலும்|இதர|முக்கிய|\d{4}")
COLONY = re.compile(r"(?:நகர்|நகா|காலனி|தெரு|சாலை|ரோடு|காம்ப்ளக்ஸ்|ஸ்டாண்ட்|குடியிருப்பு|கார்டன்|அவென்யூ|பூங்கா|கல்லூரி|பள்ளி|கோயில்|கோவில்)\s*$|^(?:இந்திரா|காந்தி|அண்ணா|நேரு|பாரதி|அம்பேத்கர்|காமராஜர?|ராஜீவ்|எம்ஜிஆர்|வள்ளுவர்|பெரியார்)")
_DATA = {}


def norm(s):
    """a place name without spaces, dots, brackets and spelling variants: 'இராசிபுரம்' == 'ராசிபுரம்', 'பரமத்தி வேலூர்' == 'பரமத்திவேலூர்'"""
    t = unicodedata.normalize("NFC", str(s or ""))
    t = re.sub(r"\([^)]*\)?", " ", t)
    t = re.sub(r"[^஀-௿0-9]", "", t)
    t = t.replace("ஶ்ரீ", "ஸ்ரீ")
    t = re.sub(r"^இரா", "ரா", t)
    t = re.sub(r"([கசடதப])\u0bcd\1", r"\1", t)      # 'பள்ளிப்பாளையம்' == 'பள்ளிபாளையம்', 'சத்திபாளையம்' == 'சத்திப்பாளையம்'
    return t


def data():
    if "d" not in _DATA:
        try:
            _DATA["d"] = _index(json.loads(TOWNS_FILE.read_text(encoding="utf-8")))
        except Exception as e:
            print("towns.json not read:", str(e)[:100])
            _DATA["d"] = {"districts": {}, "names": {}}
    return _DATA["d"]


def _index(raw):
    out = {"districts": {}, "names": {}}
    for key, dist in (raw.get("districts") or {}).items():
        towns = dist.get("towns") or []
        by_name, by_near = {}, {}
        for i, t in enumerate(towns):
            if norm(t["ta"]) == norm(dist["ta"]):
                t["hq"] = True
            for nm in [t["ta"]] + list(t.get("alias") or []):
                by_name.setdefault(norm(nm), i)
            for j, nr in enumerate(t.get("near") or []):
                by_near.setdefault(norm(nr), (i, j))
        full = dict(by_name)      # the names another district's page may match: never a short form ('வேலூர்' for 'பரமத்தி வேலூர்')
        for t in towns:
            whole, own = norm(t["ta"]), norm(t.get("short") or t["ta"])
            names = [norm(a) for a in t.get("alias") or []]
            cut = [a for a in names if a != own and len(a) < len(whole) and a in whole]
            for a in names:
                if a != own and len(a) < len(whole) and any(a.startswith(c) for c in cut):      # also its case forms ('கோபியில்')
                    full.pop(a, None)
        out["districts"][key] = dict(dist, by_name=by_name, by_near=by_near, full=full)
        for nm in [dist["ta"]] + list(dist.get("names") or []):
            out["names"][norm(nm)] = key
    return out


def district_key(name):
    """'கோவை' / 'கோயம்புத்தூர்' / 'coimbatore' -> 'coimbatore'; '' when not one of the districts"""
    d = data()
    n = norm(name)
    if n in d["names"]:
        return d["names"][n]
    low = str(name or "").strip().lower()
    for k, v in d["districts"].items():
        if low == k or low == str(v.get("en") or "").lower():
            return k
    return ""


def _town_of_text(dist, text):
    """(town index, how) for one area / substation text: 'lit' (the town's own name, spelling or 'name + நகரம்'), 'near' (a village that belongs to it)"""
    n = re.sub(r"ஒருபகுதி$", "", norm(text))      # 'போத்தனூர் ஒரு பகுதி' is போத்தனூர்
    if not n:
        return None
    i = dist["by_name"].get(n)
    if i is not None:
        return i, "lit"
    nr = dist["by_near"].get(n)
    if nr is not None:
        return nr[0], "near"
    for nm, i in dist["by_name"].items():      # 'நாமக்கல் நகரம்', 'பள்ளிபாளையம் அக்ரஹாரம்' - the town's name + a word that still means the town
        if len(nm) >= 4 and n.startswith(nm) and n[len(nm):] in SUFFIX:
            return i, "lit"
    return None


def usable_area(a):
    a = str(a or "").strip()
    return bool(a) and not JUNK.search(a) and 3 <= len(re.sub(r"[\s.]", "", a)) <= 40 and len(a.split()) <= 5


TIER = {"city": 3, "corp": 3, "mun": 2, "town": 1, "tp": 1}      # owner 22 Dec: corporation / city 3, municipality 2, town panchayat / big town 1, a village 0
VOWEL = "ிுூைாீெேொோ"
_TOK = re.compile(r"[\s,;:()/\-–.]+")


def tier(t):
    if (t or {}).get("hq"):      # the district HQ city always counts as the highest tier
        return 3
    return TIER.get((t or {}).get("type"), 1)


AFTER = ("நாளை", "இன்று", "மின்", "பகுதி", "மாநகர", "நகர", "அருகே", "மற்றும்", "டிசம்பர்", "மறுநாள்")      # what may follow a town name that is the town itself
CASE = ("ில்", "ின்", "ை", "க்கு", "ும்", "ோடு", "ுடன்", "ிலும்", "ிலிருந்து")


def _case_end(rest):
    """what follows a town's name in a spoken headline is only a case ending ('அவிநாசியில்', 'சேலத்தில்', 'நாமக்கல்லில்') - never more of another name
    ('பவானிசாகர்' is not 'பவானி')"""
    return rest == "" or (len(rest) <= 9 and rest.endswith(CASE))


def _text_towns(dist, text, dkey_town=None):
    """{town index} of the gazetteer towns a headline / substation text names, also in the spoken forms ('அவிநாசியில்', 'சேலத்தில்', 'உடுமலை அருகே').
    The district's own name followed by 'மாவட்டத்தில்' is only the district, not the town (dkey_town = index of the town that has the district's name)."""
    toks = [t for t in _TOK.split(unicodedata.normalize("NFC", str(text or ""))) if t]
    if not toks:
        return set()
    cands = []
    for k, tk in enumerate(toks):
        nt = norm(tk)
        nxt = toks[k + 1] if k + 1 < len(toks) else ""
        cands.append((nt, nxt, False))
        if nxt:
            cands.append((norm(tk + nxt), toks[k + 2] if k + 2 < len(toks) else "", True))      # 'பரமத்தி வேலூர்' (two words): the whole name only
    out = set()
    for name, i in dist["by_name"].items():
        if len(name) < 3:
            continue
        forms = [name]
        if name.endswith("ம்"):
            forms.append(name[:-2] + "த்")
        elif name.endswith("்"):
            forms.append(name[:-1])
        for c, nxt, pair in cands:
            hit = False
            for f in forms:
                if c == f or (not pair and len(f) >= 5 and c.startswith(f) and _case_end(c[len(f):])):
                    hit = True
            if hit:
                if i == dkey_town and (str(nxt).startswith("மாவட்ட") or (c == name and nxt and not str(nxt).startswith(AFTER))):
                    continue      # the district's name followed by a place ('நாமக்கல் அய்யம்பாளையம்') is only the district
                out.add(i)
    return out


def resolve(district, areas, subs=(), pick=None, known=None, district_ta="", text=""):
    """the place of a power cut. district = key or Tamil / English name; areas = the story's area names; subs = substation names;
    text = the story's own headline (a town named there counts like a town named in the list); pick(areas) -> areas best-known first (optional,
    the page's own ranking); known(area) -> True when that area is itself a well-known town of the page's place lists. Returns a dict:
      kind 'town' | 'area' | 'district', names [display names, best first], literal [bool each], n (areas), why (text for logs), towns [gazetteer 'ta']
    owner 22 Dec rule: a town of the gazetteer that the headline / substation / area list literally names is NEVER swapped for another one - the
    highest tier present wins (corporation 3 > municipality 2 > town panchayat 1; ties: the most areas). Only without a literal town the towns
    the areas belong to are counted, and a bigger town wins when its count is within 30 % of the biggest one."""
    allk = data()["districts"]
    text = re.split(r":\s", str(text or ""), 1)[0]      # the place part of the headline; what follows the colon is the area list (a road to another town is no town)
    key = district if district in allk else district_key(district)
    dist = allk.get(key)
    areas = [a for a in dict.fromkeys(re.sub(r"\s*\([^)]*\)?", "", str(x or "")).strip() for x in (areas or [])) if a]      # 'சத்யா நகர் (Sathya Nagar)' -> 'சத்யா நகர்'
    subs = [s for s in dict.fromkeys(str(x or "").strip() for x in (subs or [])) if s]
    dname = district_ta or (dist or {}).get("ta") or str(district or "")
    n = len(areas)
    page = key

    def view(k):      # short aliases are read only for the page's own district
        return allk[k] if k == page else dict(allk[k], by_name=allk[k]["full"])

    if dist:
        # a list of another district (an Udumalai list on the Coimbatore page) is read with that district's towns when they own most of it
        own = sum(1 for a in areas if _town_of_text(dist, a))
        for k2, d2 in allk.items():
            if k2 != key:
                c2 = sum(1 for a in areas if _town_of_text(view(k2), a))
                if c2 >= 3 and c2 * 2 >= n and c2 > own * 2:
                    dist, key, own = view(k2), k2, c2
        dtown = dist["by_name"].get(norm(dist["ta"]))
        score, lit, first, hood = {}, {}, {}, {}      # keyed by (district key, town index)
        intext, inarea = set(), set()      # towns the headline names / the area list names
        D = {key: dist}

        def add(dk, i, pts, isl, pos=-1):
            k = (dk, i)
            score[k] = score.get(k, 0) + pts
            first.setdefault(k, pos)
            if isl:
                lit[k] = True

        for pos, a in enumerate(areas):
            r = _town_of_text(dist, a)
            if not r:
                continue
            i, how = r
            add(key, i, 4 if how == "lit" else 1, how == "lit", pos)
            if how == "lit":
                inarea.add((key, i))      # a town named in the list counts more than a village that only belongs to it
            if dist["towns"][i].get("type") == "city":      # a named neighbourhood of the corporation ('கோவை சரவணம்பட்டி')
                nr = dist["by_near"].get(norm(a))
                if nr and nr[0] == i:
                    hood.setdefault((key, i), []).append((nr[1], a))
        for s in subs:
            r = _town_of_text(dist, s)
            if r:
                i, how = r
                add(key, i, 6 if how == "lit" else 3, how == "lit")
                if dist["towns"][i].get("type") == "city" and how == "near":
                    nr = dist["by_near"].get(norm(s))
                    if nr:
                        hood.setdefault((key, i), []).append((nr[1], s))
        for dk in allk:      # the headline / substations name a town (also one of the next district: 'உடுமலை, பொள்ளாச்சியில்')
            d2 = view(dk)
            dt = dtown if dk == key else None
            th_ = _text_towns(d2, str(text or ""), dt)
            if dt is not None and len(th_) > 1:      # 'திருப்பூர் அவிநாசி பகுதியில்': the district's name in front is only the district
                th_.discard(dt)
            sh_ = _text_towns(d2, " ".join(subs), dt) if dk == key else set()      # another district's town only when the headline itself names it
            for i in th_ | sh_:
                D[dk] = d2
                add(dk, i, 6, True)
            intext.update((dk, i) for i in th_)
        if score:
            lits = [k for k in score if lit.get(k)]
            if lits:
                topt = max(tier(D[k[0]]["towns"][k[1]]) for k in lits)
                pool = sorted([k for k in lits if tier(D[k[0]]["towns"][k[1]]) == topt], key=lambda k: (-score[k], first[k]))
                top = pool[0]
                # only a substation names the town while most areas belong to a bigger town (a Coimbatore-city list under a 'கிணத்துக்கடவு' substation): the bigger town
                strong = [k for k in score if not lit.get(k) and tier(D[k[0]]["towns"][k[1]]) > topt and score[k] >= 4 and score[k] >= score[top]]
                if strong and top not in intext and top not in inarea:
                    pool = sorted(strong, key=lambda k: (-score[k], first[k]))
                    top = pool[0]
                order = sorted(score, key=lambda k: -score[k])
                picked = [top]
                for k2 in sorted([k for k in score if k != top], key=lambda k: (-score[k], first[k])):      # a second town the story names itself (any tier) or that owns a real part of the list
                    if score[k2] >= 4 and (score[k2] * 2 >= score[top] or k2 in intext):
                        picked.append(k2)
                        break
            else:
                best = max(score.values())
                near = [k for k in score if score[k] * 10 >= best * 7]      # within 30 % of the biggest count: the bigger town wins
                near.sort(key=lambda k: (-tier(D[k[0]]["towns"][k[1]]), -score[k], first[k]))
                top = near[0]
                rest = sorted([k for k in score if k != top and score[k] >= 4 and score[k] * 2 >= score[top]], key=lambda k: (-score[k], first[k]))
                picked = [top] + rest[:1]
                order = sorted(score, key=lambda k: -score[k])
            # owner 22 Dec: the district HQ city is not dropped because it has the district's name - when 30 % or more of the areas (or a
            # the substation; several substations: most of them) belong to it, it is in the hook: first when it has the most areas, else second. Two towns at most; two towns the
            # headline itself names both stay.
            def _areas_of_town(k):
                return sum(1 for a in areas if (_town_of_text(D[k[0]], a) or (None,))[0] == k[1])

            if dtown is not None:
                hq = (key, dtown)
                mine = _areas_of_town(hq)
                if (mine and mine * 10 >= n * 3) or sum((_town_of_text(dist, x) or (None,))[0] == dtown for x in subs) * 2 > len(subs):
                    if hq not in picked and not (len(picked) > 1 and all(k in intext for k in picked)):
                        keep = picked[1] if len(picked) > 1 and picked[1] in intext and picked[0] not in intext else picked[0]
                        picked = [keep, hq]
                        score.setdefault(hq, mine)
                    if hq in picked and len(picked) > 1:
                        other = next(k for k in picked if k != hq)
                        picked = [hq, other] if mine > _areas_of_town(other) else [other, hq]
            if len(picked) > 1 and all(k in intext for k in picked):      # the headline already names both: its own order stays (a second run changes nothing)
                nt_ = norm(text)

                def _pos(k):
                    t_ = D[k[0]]["towns"][k[1]]
                    ps = [nt_.find(x) for x in {norm(t_.get("short") or t_["ta"]), norm(t_["ta"])} if nt_.find(x) >= 0]
                    return min(ps) if ps else 9999
                picked.sort(key=_pos)
            names, litv = [], []
            for k in picked:
                t = D[k[0]]["towns"][k[1]]
                nm = t.get("short") or t["ta"]
                if t.get("type") == "city" and len(picked) == 1:
                    good = [h for h in sorted(hood.get(k) or []) if h[0] < 6 and not COLONY.search(h[1])]      # only a really well-known neighbourhood (the first of the city's list); a colony / street name tells nobody the place
                    nm = f"{nm} {good[0][1]}" if good else f"{nm} மாநகரம்"
                names.append(nm)
                litv.append(bool(lit.get(k)) or bool(hood.get(k)))
            return {"kind": "town", "names": names, "literal": litv, "n": n, "towns": [D[k[0]]["towns"][k[1]]["ta"] for k in picked],
                    "why": ", ".join(f"{D[k[0]]['towns'][k[1]]['ta']}={score[k]}" for k in order[:3])}
    cand = [a for a in areas if usable_area(a)]
    cand = [a for a in cand if not COLONY.search(a)] or cand      # a place name before a colony / street / road name
    best = ""
    if cand:
        try:
            best = (pick(cand) or [""])[0] if pick else ""
        except Exception:
            best = ""
        best = best or cand[0]
    if best:
        if known:
            try:
                if known(best):
                    return {"kind": "area", "names": [best], "literal": [True], "n": n, "towns": [], "why": "best-known area (a known town)"}
            except Exception:
                pass
        return {"kind": "district", "names": [f"{dname} {best}".strip()], "literal": [True], "n": n, "towns": [], "why": "district + biggest area"}
    subs = [x for x in subs if usable_area(x)]
    if subs:
        sub = subs[0]
        return {"kind": "district", "names": [f"{dname} {sub}".strip()], "literal": [True], "n": n, "towns": [], "why": "district + substation"}
    return {"kind": "district", "names": [dname], "literal": [True], "n": n, "towns": [], "why": "district only"}


def leads(res, n=None):
    """{'hook': 'ராசிபுரம் பகுதியில்', 'voice': 'ராசிபுரம் உட்பட 49 பகுதிகளில்'} - the words that replace '<district> மாவட்டத்தில்' in the hook / in the
    first spoken sentence. n = number of areas (3+ gives the count form). A town named in the list is 'உட்பட', a town the areas only
    belong to is 'அருகே' in the voice."""
    names = list((res or {}).get("names") or [])
    if not names:
        return {"hook": "", "voice": ""}
    n = res.get("n") if n is None else n
    lit = all(res.get("literal") or [True])
    nm = ", ".join(names)
    many = len(names) > 1
    hook = f"{nm} பகுதிகளில்" if many else (f"{nm.split(' ')[0]} மாநகரப் பகுதிகளில்" if nm.endswith(" மாநகரம்") else f"{nm} பகுதியில்")
    if n and n >= 3:
        if nm.endswith(" மாநகரம்") and not many:
            voice = f"{nm} உட்பட {n} பகுதிகளில்"
        else:
            voice = f"{nm} {'உட்பட' if lit else 'அருகே'} {n} பகுதிகளில்"
    else:
        voice = hook
    return {"hook": hook, "voice": voice}


DAYW = re.compile(r"(?:நாளை\s*மறுநாள்|நாளைய|இன்றைய|நாளை|இன்று)(?![஀-௿])")      # owner 23 Dec: also 'நாளைய மின்தடை'
DATEP = re.compile(r"\((?:[^()]*\d[^()]*)\)")
MD = re.compile(r"(?:ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|மே|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்)\s*\d{1,2}(?:\s*,\s*\d{1,2})*")
CUTW = re.compile(r"மின்\s*தடை|மின்தடை")
SHORTMON = [("ஜனவரி", "ஜன."), ("பிப்ரவரி", "பிப்."), ("மார்ச்", "மார்ச் "), ("ஏப்ரல்", "ஏப்."), ("ஜூலை", "ஜூலை "), ("ஆகஸ்ட்", "ஆக."), ("செப்டம்பர்", "செப்."),
            ("அக்டோபர்", "அக்."), ("நவம்பர்", "நவ."), ("டிசம்பர்", "டிச.")]


def _short_date(s):
    for lo, sh in SHORTMON:
        s = s.replace(lo + " ", sh).replace(lo, sh)
    return s.replace("  ", " ")


def fit_hook(lead, when, limit=46):
    """'<lead> <when> மின்தடை' - the date gets shorter ('டிசம்பர் 22' -> 'டிச.22'), then goes, when the line would not fit"""
    nodate = MD.sub("", DATEP.sub("", when)).strip()
    for w in (when, _short_date(when), nodate):
        t = re.sub(r"\s+", " ", f"{lead} {w} மின்தடை").strip()
        if len(t) <= limit:
            return t
    return re.sub(r"\s+", " ", f"{lead} {nodate} மின்தடை").strip()


def retitle(head, hook_lead, limit=0):
    """the headline / cover line with its place part (the district, a substation or a small village) replaced by the town lead:
    'நாமக்கல் மாவட்டத்தில் நாளை (டிசம்பர் 19) மின்தடை: காலை 10 ...' -> 'பரமத்தி வேலூர் பகுதியில் நாளை (டிசம்பர் 19) மின்தடை: காலை 10 ...'.
    The day word, the date and everything after the colon are kept; limit > 0 shortens the date of the part before the colon until it fits.
    '' when the line is not a power-cut headline."""
    h = re.sub(r"\s+", " ", str(head or "")).strip()
    if not h or not hook_lead or not CUTW.search(h):
        return ""
    pre, sep, post = h.partition(": ")
    if "நீடிக்கும்" in pre:      # 'X மாவட்டத்தில் இன்று 3 மணி வரை மின்தடை நீடிக்கும்' - only the place changes
        m = DAYW.search(pre)
        return f"{hook_lead} {pre[m.start():]}".strip() if m else ""
    if not CUTW.search(pre):      # 'அதவத்தூர் துணை மின் நிலையம்: நாளை காலை 9 மணி முதல் மின் தடை' - the day is behind the colon
        m = DAYW.search(post)
        if not m:
            return ""
        t = re.sub(r"\s*மின்\s*தடை\s*$", "", post[m.end():]).strip()
        return f"{hook_lead} {m.group(0)} மின்தடை: {t}".strip(": ")
    dm, dp = DAYW.search(pre), (DATEP.search(pre) or MD.search(pre))
    when = " ".join(t for _, t in sorted((m.start(), m.group(0).strip()) for m in (dm, dp) if m))
    when = re.sub(r"(நாளை|இன்று|இன்ற)(?:ைய|ய)(?![஀-௿])", lambda m: "இன்று" if m.group(1) == "இன்ற" else m.group(1), when)
    new = fit_hook(hook_lead, when, limit) if limit else re.sub(r"\s+", " ", f"{hook_lead} {when} மின்தடை").strip()
    return f"{new}: {post}" if sep and post else new


def reword_voice(script, district_names, voice_lead):
    """the first spoken sentence of a power cut with its district-led opening replaced by the town lead:
    'நாமக்கல் மாவட்டத்தில் 49 பகுதிகளில் நாளை ... மின்தடை.' -> 'ராசிபுரம் உட்பட 49 பகுதிகளில் நாளை ... மின்தடை.'
    Unchanged when the sentence does not start with the district (it is already town-led) or the count / place cannot be read."""
    s = str(script or "")
    if not voice_lead or not s.strip():
        return s
    for dn in sorted([x for x in district_names if x], key=len, reverse=True):
        m = re.match(r"^\s*" + re.escape(dn) + r"(?=\s)(.{0,60}?)(?:(?:மாவட்டத்தில்\s+)?(?:உட்பட\s+)?\d+\s+பகுதிகளில்|மாநகரப்\s+பகுதிகளில்|பகுதியில்|பகுதிகளில்|மாவட்டத்தில்)(?=\s)", s)
        if m:
            return voice_lead + s[m.end():]
    return s


def district_lead(head):
    """the district key when a headline / hook line starts with a bare district ('கோவை மாவட்டத்தில் நாளை ...', 'கோவையில் நாளை ...',
    'மதுரை நாளை (டிசம்பர் 22) ...'), else ''. A line that already starts with a town or a village is left alone."""
    h = re.sub(r"<[^>]+>", "", str(head or "")).strip()
    best = ""
    for key, dist in data()["districts"].items():
        for nm in [dist["ta"]] + list(dist.get("names") or []):
            if re.match(r"^" + re.escape(nm) + r"(?:\s+மாவட்டத்தில்|\s+மாவட்டம்|த்தில்|யில்|ில்)?\s+(?:மாவட்டத்தில்\s+)?"
                        r"(?:(?:பல|பல்வேறு|சில)\s+(?:பகுதிகளில்|இடங்களில்)\s+)?(?:நாளை|இன்று|இன்றைய|\(|மின்\s*தடை|மின்தடை)", h):      # owner 23 Dec: '<district> மாவட்டம் பல பகுதிகளில் நாளைய'

                best = key
    return best

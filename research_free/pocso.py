"""owner 29 Nov ("pocso news related do not mention name, mention the area city ... only safe to use"): news about a sexual offence
against a child names NOBODY and tells the place only as its town / city.

The law (POCSO Act, section 23) forbids anything that can show who the child is: the name, the address, the family, the school, the
neighbourhood. So in such a news: no name of the child, the family, the accused (often a relative or a neighbour - the name points
at the child) or a witness; people by their role only (சிறுமி, மாணவி, உறவினர், ஆசிரியர், இளைஞர்); the place only as the town / city or
the police station's town - never the village, street, colony, school, hostel or home.

  is_pocso(*texts)       is this such a news
  kind_of(text, ...)     POCSO / adult sexual-offence (BNS s.72) / child in a crime news (JJ Act s.74) - owner 16 Dec
  problems(d, article)   what the written story still gives away ([] = safe); research_free/validate.py adds these to its own list, so
                         the writer models rewrite the story, and a story that still has them is held, not posted
The writer's own rule is in research_free/rules.md (POCSO)."""
import re

_TA = "஀-௿"
SEXUAL = re.compile(r"பாலியல்|பலாத்கார|கற்பழி|வன்கொடுமை|வன்புணர்|\b(?:sexual(?:ly)?|rape[ds]?|molest\w*|abus\w+)\b", re.I)
CHILD = re.compile(rf"சிறுமி|சிறுவன்|சிறுவர்|மாணவி|மாணவன்(?![{_TA}])|மாணவர்|குழந்தை|மைனர்|பள்ளி\s*மாணவ|"
                   r"\b(?:minor|girl|boy|child(?:ren)?|student|schoolgirl|schoolboy)\b", re.I)
LAW = re.compile(r"போக்சோ|போக்ஸோ|\bpocso\b", re.I)
# "ராஜா (35)", "(வயது 35)" and the naming words "என்பவர் / என்பவரை / என்ற சிறுமி"
AGE_TAG = re.compile(rf"([{_TA}][{_TA}.]*(?:\s[{_TA}][{_TA}.]*)?)(?:\s*\(\s*(?:வயது\s*)?\d{{1,2}}\s*\)|\s*,\s*(?:வயது\s*)?\d{{2}}(?=\s*[,.]))")      # owner 14 Dec: Dinamalar's "பெயர், 32," too (Salem RN-740/762/765, Erode RN-726)
NAMING = re.compile(r"என்பவ(?:ர்|ரை|ரின்|ரது|ருக்கு|ன்|ள்)|என்ற\s+(?:சிறுமி|சிறுவன்|மாணவி|மாணவன்|பெண்|இளைஞர்|வாலிபர்|நபர்|ஆசிரியர்|தொழிலாளி)")
DETAIL = re.compile(rf"கிராம|தெரு(?![{_TA}])|தெருவ|வீதி|காலனி|குடியிருப்பு|அங்கன்வாடி|விடுதி|காப்பக|"
                    r"\b(?:village|street|colony|hostel|school|anganwadi|home)\b", re.I)
# owner 14 Dec: a NAMED school ("X பள்ளியில்") is told nowhere - the role words "பள்ளி மாணவி / அரசுப் பள்ளி" stay
SCHOOL = re.compile(rf"(?<![{_TA}])(?!(?:அரசு|அரசுப்|தனியார்|அரசினர்|ஒரு|அந்த|இந்த|உள்ள|உயர்நிலை|மேல்நிலை|நடுநிலை|தொடக்க|ஆரம்ப)(?![{_TA}]))[{_TA}]{{3,}}\s+(?:(?:அரசு|அரசுப்|தனியார்)\s+)?(?:(?:உயர்நிலை|மேல்நிலை|நடுநிலை|தொடக்க|ஆரம்ப)(?:ப்)?\s*)?பள்ளி(?!\s*(?:மாணவ|ஆசிரிய))(?:யில்|யின்|யை|க்கு)?(?![{_TA}])")
MONTHS = ("ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்")
ROLES = ("சிறுமி", "சிறுவன்", "மாணவி", "மாணவன்", "பெண்", "இளைஞர்", "வாலிபர்", "நபர்", "ஆசிரியர்", "உறவினர்", "தந்தை", "தாய்", "முதியவர்",
         "தொழிலாளி", "ஓட்டுநர்", "போலீசார்", "காவலர்", "நீதிபதி", "ஒருவர்", "அவர்", "குழந்தை")


# owner 16 Dec (legal audit): the same protection for an ADULT victim of a sexual offence (BNS s.72 forbids printing anything that can
# show who she is) and for any CHILD in a crime news - victim, witness or accused (JJ Act 2015 s.74: no name, address, school or other
# particular that can identify the child). Only the written story's own words decide these two (not the article's side columns).
ADULT_SEXUAL = re.compile(r"பாலியல்\s*(?:வன்கொடுமை|வன்முறை|பலாத்கார|அத்துமீற)|பலாத்கார|கற்பழி|வன்புணர்|\b(?:rape[ds]?|sexual(?:ly)?\s+assault\w*)\b", re.I)
JJ_CHILD = re.compile(rf"சிறுமி|சிறுவன்|சிறுவர்|சிறார்|மைனர்|பள்ளி\s*மாணவ|(?<!\d)(?:[1-9]|1[0-7])\s*வயது\s*(?:சிறு|மாணவ|பெண்\s*குழந்தை|ஆண்\s*குழந்தை)|"
                      r"\b(?:minor|juvenile|schoolgirl|schoolboy)\b", re.I)
JJ_CRIME = re.compile(r"கைது|கொலை|கடத்த|தாக்கி|தாக்குதல்|சீர்திருத்த|கூர்நோக்கு|பாலியல்|போக்சோ|\b(?:arrest\w*|murder\w*|kidnap\w*|assault\w*)\b", re.I)


def kind_of(text, category="", article=""):
    """'POCSO news' / 'Sexual-offence news' / 'Child-in-crime news' / '' - which identity protection this story needs"""
    if is_pocso(text, category, str(article or "")[:4000]):
        return "POCSO news"
    if ADULT_SEXUAL.search(text):
        return "Sexual-offence news"
    if JJ_CHILD.search(text) and JJ_CRIME.search(text):
        return "Child-in-crime news"
    return ""


def is_pocso(*texts):
    """a sexual offence against a child: the law is named, or a sexual offence and a child are both in the words"""
    t = " ".join(str(x or "") for x in texts)
    return bool(LAW.search(t) or (SEXUAL.search(t) and CHILD.search(t)))


def _text(d):
    spec = d.get("slides_spec")
    spec_text = " ".join(_strings(spec)) if isinstance(spec, (dict, list)) else str(spec or "")
    return " ".join(str(d.get(k) or "") for k in ("tamil_headline", "english_headline", "reel_script", "caption")) + " " + spec_text


def _strings(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from _strings(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _strings(v)
    elif isinstance(x, str):
        yield x


def article_names(article):
    """the names the article gives with an age - 'ராஜா (35)' -> ராஜா. A role word before the age is not a name."""
    out = []
    for m in AGE_TAG.finditer(str(article or "")):
        name = m.group(1).strip(" .")
        last = name.split()[-1]
        if len(last) >= 3 and not last.startswith(MONTHS) and not any(last.startswith(r_) or r_.startswith(last) for r_ in ROLES) and last not in out:
            out.append(last)
    return out


def problems(d, article=""):
    """what a written POCSO story still gives away ([] when it is not such a news, or it is safe)"""
    if not isinstance(d, dict):
        return []
    text = _text(d)
    kind = kind_of(text, d.get("category"), article)
    if not kind:
        return []
    p = []
    named = [n for n in article_names(article) if re.search(rf"(?<![{_TA}]){re.escape(n)}", text)]
    if named:
        p.append(f"{kind}: a person is named (" + ", ".join(named[:4]) + ") - name NOBODY (not the child, the family, the accused or a "
                 "witness); say only the role: சிறுமி, மாணவி, உறவினர், இளைஞர், ஆசிரியர்")
    elif AGE_TAG.search(text) or NAMING.search(text):
        p.append(f"{kind}: a person is named or given with an age in brackets - name NOBODY; say only the role (சிறுமி, மாணவி, உறவினர், இளைஞர்)")
    loc = str(d.get("location") or "")
    where = " ".join([loc] + [s for s in _strings(d.get("slides_spec")) if s == loc])
    if DETAIL.search(text) or DETAIL.search(where) or SCHOOL.search(text) or loc.count(",") >= 2:
        p.append(f"{kind}: the place is told in detail (village / street / colony / school / hostel) - tell ONLY the town or city "
                 "(or the police station's town), also in \"location\"")
    return p

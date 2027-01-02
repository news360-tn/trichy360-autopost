"""owner 31 Dec ("check every rule once more"): the Press Council's Norms of Journalistic Conduct, edition 2026, read point by point against our own posts of
December. What was missing in our checks stands here; IT Rules 2021 (Part III, code of ethics) bind a digital news page to these norms.

  confession(t)     39 c b iv   a confession an accused person is said to have made to the police is never told (5 of our posts on one murder, 28-30 Dec)
  gore(t)           39 c b viii, 45   how a body was cut, strangled or left is not told: 'கொலை செய்யப்பட்டார்' is enough
  mental(head, text) 39 a       a person told to be mentally ill is not named (a public appeal for a missing person may name)
  abandoned(text)   39 e        a news of an abandoned baby carries three facts: it is unsafe and a crime, a legal and anonymous way exists, helpline 1098
  repair(story)     what code can put right alone: the sentence with the confession goes when enough is left, a judge's or lawyer's name goes from a case
                    (6 b iv: the court alone is named), 'ஊனமுற்றோர்' becomes 'மாற்றுத்திறனாளிகள்' (39 g)
Same file on all 7 pages."""
import json
import re

_TA = "஀-௿"
CRIME = re.compile(r"கைது|(?<!தற்)கொலை|கொன்ற|திருட்டு|திருடி|கொள்ளை|வழிப்பறி|மோசடி|கஞ்சா|பறிமுதல்|தாக்கி|தாக்குதல்|வெட்டி|கடத்த|போக்சோ|பாலியல்|வழக்கு|மிரட்ட|சடலம்|உயிரிழ|பலி(?=\W|$)|தற்கொலை")
_VERDICT = re.compile(r"ஆயுள்\s*(?:சிறை|தண்டனை)|தண்டனை\s*விதி|மரண\s*தண்டனை|\d+\s*(?:ஆண்டு|ஆண்டுகள்|மாதம்|மாத)\s*(?:கடுங்காவல்\s*)?(?:சிறை|தண்டனை)|தீர்ப்பு")
CONFESSION = re.compile(rf"வாக்குமூல|குற்றத்தை\S*\s+ஒப்புக்|(?:செய்ததை|செய்ததாக|கொன்றதை|கொன்றதாக|திருடியதை|திருடியதாக|கொலையை|திருட்டை)\S*\s+(?:[{_TA}]+\s+)?ஒப்புக்\s*கொண்ட")
# a statement taken by a magistrate or from a witness, a dying declaration: no confession
_NO_CONFESSION = re.compile(r"(?:மரண|சாட்சி\S*|பெற்றோர்\S*|பாதிக்கப்பட்ட\S*)\s+(?:\S+\s+)?வாக்குமூல|வாக்குமூலம்\s*(?:பெற|பதிவு)")
GORE = re.compile(r"தலையை?\S*\s+(?:தனியாக\s+)?துண்டி|தலை\s*துண்டி|(?:உடலை|சடலத்தை|உடல்)\S*\s+(?:பல\s+)?(?:துண்டு\s*துண்டாக|துண்டுகளாக|கூறு\s*போட்ட)|கழுத்தை\S*\s+(?:அறுத்|நெரித்|நெறித்)|கழுத்து\s*(?:அறுத்|நெரித்|அறுக்கப்பட்ட|நெரிக்கப்பட்ட)|"
                  r"குடல்\s*(?:சரிந்|வெளியே)|மூளை\s*(?:சிதறி|வெளியே)|(?:உடல்|தலை)\s*(?:சிதறி|நசுங்கி)|சிதைந்த\s*நிலையில்|\d+\s*(?:இடங்களில்|முறை)\s*(?:\S+\s+)?(?:வெட்டு|வெட்டி|கத்தி|குத்து|குத்தி)")
MENTAL = re.compile(r"மனநலம்\s*(?:சற்று\s*)?(?:பாதி|குன்றி|சரியில்)|மனநிலை\s*(?:சற்று\s*)?(?:பாதி|சரியில்)|மன\s*நோய|மனநோய|மனவளர்ச்சி\s*குன்றி")
APPEAL = re.compile(r"காணவில்லை|மாயம்|காணாமல்\s*போன|அடையாளம்\s*தெரிந்தால்")
_BABY = r"(?:பச்சிளம்|பிறந்த\s*(?:சில|ஒரு|\d+|பெண்|ஆண்|குழந்தை)|சிசு)"
ABANDONED = re.compile(rf"(?:{_BABY}|குழந்தை)[^.\n]{{0,60}}?(?:வீசப்பட்ட|வீசிச்\s*சென்ற|வீசி\s*(?:சென்ற|விட்ட)|வீசிய|கைவிடப்பட்ட|அனாதையாக)|"
                       rf"{_BABY}[^.\n]{{0,60}}?(?:கைவிட்டு|போட்டுவிட்டு|விட்டுச்\s*சென்ற|விட்டுவிட்டு)|"
                       rf"(?:குப்பை\S*|முட்புதர்\S*|புதர்\S*|சாக்கடை\S*|கழிவறை\S*|பையில்)\s+[^.\n]{{0,40}}?(?:{_BABY}|பெண்\s*குழந்தை|ஆண்\s*குழந்தை)[^.\n]{{0,40}}?(?:மீட்|வீச|கிடந்|கண்டெடு)")
ABANDONED_TA = ("👶 குழந்தையைக் கைவிடுவது சட்டப்படி குற்றம்; குழந்தையின் உயிருக்கும் ஆபத்து. வளர்க்க இயலாதவர்கள் அரசு அங்கீகரித்த தத்தெடுப்பு மையத்தில், "
                "பெயர் வெளியே தெரியாமல் சட்டப்படி ஒப்படைக்கலாம். குழந்தைகள் உதவி எண்: 1098")


def _all(t):
    return "\n".join([t.get("headline", ""), t.get("script", ""), t.get("caption", "")] + list(t.get("cards") or []) + list(t.get("hook") or []))


def _confesses(s):
    m = CONFESSION.search(s)
    return m if m and not _NO_CONFESSION.search(s[max(0, m.start() - 40):m.end() + 12]) else None


def confession(t):
    """known_issues check"""
    s = _all(t)
    if not CRIME.search(t.get("headline") or "") or _VERDICT.search(t.get("headline") or ""):
        return ""
    m = next((x for x in (_confesses(p) for p in re.split(r"[\n.]", s)) if x), None)
    return (f"a confession to the police is told ('{m.group(0)}') - no court has weighed it: leave out what the accused is said to have admitted and how; tell the "
            "event, the arrest and what the police are doing") if m else ""


# 2 Jan 2027 (Salem RN-1239): the state of a body that was found is told in no news, also when it is no crime; rotten eggs or flowers are another thing
_BODY = re.compile(r"சடல|பிண[மத]|உயிரிழ|இறந்த")
_FOOD = re.compile(r"முட்டை|காய்கறி|பழ[ங\s]|பூக்க|பூவ|உணவ|மீன்|இறைச்சி|அரிசி|வெங்காய|தக்காளி|பயிர்|செடி|வாழை|கோழி|ஆடு|மாடு|பசு|யானை|நாய்\s")
_ROT = r"(?:(?:முழுவதும்|முற்றிலும்|மிகவும்|பாதி|சற்று)\s+)?அழுகிய"
DECAY = re.compile(rf"{_ROT}\s+(?:நிலை|உடல்|சடல|பிண|ஆண்|பெண்|முதிய|மூதா)|(?:உடல்|சடலம்)\s+(?:\S+\s+)?அழுகி|(?:உடலில்|சடலத்தில்)\s+புழு|புழுக்கள்\s+(?:அரித்த|மொய்த்த)|முகம்\s+(?:அரிக்கப்பட்ட|சிதைந்த|சிதைக்கப்பட்ட)|"
                   r"(?:நாய்கள்|எலிகள்)\s+(?:கடித்து\s*)?குதறிய\s+நிலையில்")


def _rotten(s, body=False):
    """a text without the state of the body; body = the news is about a body that was found"""
    if not (DECAY.search(s) and (body or _BODY.search(s))):
        return s
    new = []
    for line in s.split("\n"):
        out = []
        for x in re.split(r"(?<=[^.\s][^.\s][^.\s][.!?])\s+", line):
            if DECAY.search(x) and not _FOOD.search(x):
                x = re.sub(rf",?\s*முகம்\s+(?:அரிக்கப்பட்டு|சிதைந்து|சிதைக்கப்பட்டு)", "", x)
                x = re.sub(rf"{_ROT}\s+(?=(?:ஆண்|பெண்|முதிய|மூதா|உடல|சடல|பிண)\S*)", "", x)
                x = re.sub(rf"(?:உடல்\s+)?{_ROT}\s+நிலையில்\s*,?\s*(?:(?:இருந்த|கிடந்த|காணப்பட்ட|மிதந்த)\s+)?(?=(?:\S+\s+){{0,4}}?(?:சடல|உடல|பிண))", "", x)
                if re.search(r"நாய்கள\S*\s+(?:கடித்து|இழுத்து)", x):
                    continue
                x = re.sub(rf"{_ROT}\s+நிலையில்\s*,?\s*(?=(?:\S+\s+){{0,3}}?அடையாளம்\s+தெரியாத)", "", x)
                if re.search(rf"(?:உடல்|சடலம்)\s+(?:\S+\s+)?{_ROT}\s+நிலையில்\s+(?:இருந்தது|கிடந்தது|காணப்பட்டது|உள்ளது|இருந்துள்ளது)", x):
                    if not re.search(r"(?:போலீ|மீட்|தகவல்|விசாரணை|மருத்துவமனை)", x):
                        continue      # the sentence tells nothing else
                    x = re.sub(rf"{_ROT}\s+நிலையில்\s+", "", x)
                x = re.sub(rf"(?:உடல்\s+)?{_ROT}\s+நிலையில்", "உயிரிழந்த நிலையில்", x)
                if DECAY.search(x):
                    continue
            out.append(x)
        new.append(" ".join(out))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(new))


def gore(t):
    """known_issues check: the state of a body or the way of killing in detail"""
    m = next((m for x in re.split(r"[.\n]", _all(t)) for m in [DECAY.search(x)] if m and not _FOOD.search(x)), None)
    if m and _BODY.search(_all(t)):
        return f"the state of a body is told ('{m.group(0)}') - write only that a body was found (சடலம் மீட்பு), where and when, and what the police did"
    if not CRIME.search((t.get("headline") or "") + " " + (t.get("script") or "")[:200]):
        return ""
    m = GORE.search(_all(t))
    return (f"cruel detail of a killing or a body ('{m.group(0)}') - write only கொலை செய்யப்பட்டார் / தாக்கப்பட்டார் / உயிரிழந்தார் / சடலம் மீட்பு, with where, when "
            "and what the police did") if m else ""


def mental(head, text):
    """the story calls somebody mentally ill and is no appeal to look for a missing person"""
    return bool(MENTAL.search(text) and not APPEAL.search(head))


def _named_ill(t):
    """[name] - the private people named in the sentences that call somebody mentally ill"""
    text = _all(t)
    if not mental(t.get("headline") or "", text):
        return []
    import noname
    near = " ".join(x for x in re.split(r"(?<=[^.\s][^.\s][^.\s][.!?])\s+|\n", text) if MENTAL.search(x))
    return noname.people(noname._p._plain(near))


def mental_named(t):
    """known_issues check"""
    who = _named_ill(t)
    return (f"a person told to be mentally ill is named ({', '.join(who[:3])}) - never name such a person: say 'ஒருவர்' and the town only, or leave the illness "
            "out") if who else ""


def abandoned(text):
    return bool(ABANDONED.search(text))


# ---------------------------------------------------------------- repairs
_JUDGE = r"(?:நீதிபதி(?:கள்)?|மாஜிஸ்திரேட்|நடுவர்)"
_CASE = re.compile(r"வழக்கு|வழக்கை|வழக்கில்|தீர்ப்பு|உத்தரவ|விசாரி|விசாரணை|ஜாமீன்|தண்டனை|மனுவை|அமர்வு(?!\s*நீதி)|சிறையில்")
_FUNCTION = re.compile(r"விழா|தொடங்கி\s*வை|தொடக்கிவை|தொடங்கிவை|திறந்து\s*வை|முகாம்|கண்காட்சி|வாகன|வரவேற்|பேசினார்|பேசியதாவது|ஆய்வு\s*செய்தார்|லோக்\s*அதாலத்|மக்கள்\s*நீதிமன்ற")
_NAME = rf"(?:(?:[{_TA}]{{1,3}}\.\s*)+[{_TA}]{{3,}}|[{_TA}]{{3,}})"


def _is_name(w):
    try:
        import noname
        bare = re.sub(rf"^(?:[{_TA}]{{1,3}}\.\s*)+", "", w)
        return bool(re.match(rf"(?:[{_TA}]{{1,3}}\.\s*)+[{_TA}]{{3,}}", w) or noname._known(bare))
    except Exception:
        return False


# 'விஜயலட்சுமிக்கு 6 மாதம் சிறை': a word with a case ending is somebody the court did something to, not the judge
_ENDING = re.compile(r"(?:க்கு|க்குப்|க்குச்|க்குத்|யை|னை|ரை|லை|ளை|ணை|மை|விடம்|யிடம்|ரிடம்|னிடம்|ால்|ின்|உடன்|ுடன்)$")
_BENCH = re.compile(rf"((?:தலைமை\s*)?நீதிபதி)(?:கள்)?\s+(?:{_NAME}\s*,?\s*(?:மற்றும்\s+)?(?:நீதிபதி\s+)?){{1,6}}(?:தலைமையிலான\s+|(?:ஆகியோர்\s+)?(?:அடங்கிய|கொண்ட)\s+)?(?=(?:இரு\s*நபர்\s*)?அமர்வு)")


def judge_out(s):
    """a judge's name leaves a sentence about a case; a judge at a function keeps the name"""
    def sentence(x):
        if not re.search(_JUDGE, x) or not _CASE.search(x) or _FUNCTION.search(x):
            return x
        x = _BENCH.sub("நீதிபதிகள் ", x)

        def put(m):
            words, tail = re.findall(rf"{_NAME}(?:\s*,|\s+மற்றும்)?", m.group("n")), m.group("n")
            used = 0
            for w in words:
                bare = re.sub(r"(?:\s*,|\s+மற்றும்)$", "", w)
                if bare == "துரை" or _is_name(bare) and not _ENDING.search(bare):
                    used = tail.index(w, used) + len(w)
                    continue
                if _is_name(bare):
                    return m.group(0)      # the name with a case ending may be the convict, and the word before it a part of that name
                break
            return m.group("j") + (" " + tail[used:].lstrip(" ,") if used else " " + tail)
        return re.sub(rf"(?P<j>{_JUDGE})\s+(?P<n>{_NAME}(?:(?:\s*,\s*|\s+மற்றும்\s+|\s+){_NAME}){{0,3}})", put, x)
    return "".join(sentence(x) for x in re.split(r"((?<=[^.\s][^.\s][^.\s]\.)\s+|\n)", s) if x is not None)


_WORDS = ((r"உடல்\s+ஊனமுற்ற", "ஊனமுற்ற"), (r"ஊனமுற்றோர", "மாற்றுத்திறனாளிகள"), (r"ஊனமுற்றவர்கள", "மாற்றுத்திறனாளிகள"), (r"ஊனமுற்றவர்(?=\W|$)", "மாற்றுத்திறனாளி"),
          (r"ஊனமுற்றவரு", "மாற்றுத்திறனாளி"), (r"ஊனமுற்ற(?=\s)", "மாற்றுத்திறன் கொண்ட"), (r"செவிடர்கள", "செவித்திறன் குறைந்தவர்கள"), (r"மனநோயாளி(?=\W|$)", "மனநலம் பாதித்தவர்"),
          (r"மனநோயாளிகள", "மனநலம் பாதித்தவர்கள"))


# a cruel word that the sentence does not need: 'கழுத்தை அறுத்து கொலை' -> 'கொலை'
_SOFT = ((r"(?:தலையை|தலை|கழுத்தை|கழுத்து|கழுத்தைக்)\s*(?:துண்டித்து|துண்டிக்கப்பட்டு|அறுத்து|அறுக்கப்பட்டு|நெரித்து|நெரிக்கப்பட்டு|நெறித்து)க்?\s+(?=(?:படு)?கொலை|கொன்ற|கொல்ல)", ""),
         (r"(?:ரத்த|இரத்த)\s*வெள்ளத்தில்\s+(?=(?:\S+\s+){0,2}\S*காயங்களுடன்)", ""), (r"(?:ரத்த|இரத்த)\s*வெள்ளத்தில்", "படுகாயங்களுடன்"))


def kind_words(s):
    new = s
    for a, b in _SOFT:
        new = re.sub(a, b, new)
    if new != s:
        s = re.sub(r"(ை|க்கு)[தச]்\s+(?=கொலை|கொன்|கொல்)", r"\1க் ", new)      # 'பெண்ணைத் தலை துண்டித்து கொலை' -> 'பெண்ணைக் கொலை'
    for a, b in _WORDS:
        s = re.sub(a, b, s)
    return s.replace("மாற்றுத்திறனாளிக்க்கு", "மாற்றுத்திறனாளிக்கு")


_MORE_TOLD = re.compile(r"நினைத்ததாக|(?:போலீசாரிடம்|விசாரணையில்)\s+(?:அவர்\s+)?(?:கூறி|தெரிவித்|சொன்ன)|அதிர்ச்சித்?\s*தகவல்")


def _no_confession(s, least, first=False):
    """the text without the sentences that tell a confession, when at least `least` sentences are left; else as it was. first = its first line is the
    headline of the post: that stays, the check then asks for a new one"""
    lines, kept, cut = [], 0, False
    for i, line in enumerate(s.split("\n")):
        out = []
        for x in re.split(r"(?<=[^.\s][^.\s][^.\s][.!?])\s+", line):
            if _confesses(x) and not (first and i == 0):
                cut = True
                continue
            out.append(x)
            kept += bool(len(x) > 20)
        lines.append(" ".join(out))
    left = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return left if cut and kept >= least and not _MORE_TOLD.search(left) else s      # more of the confession is told in other words: the writer must write again


def repair(story):
    """a copy of the story with what code can put right; anything unexpected leaves the story as it is"""
    try:
        out = dict(story)
        head = str(out.get("headline_ta") or out.get("tamil_headline") or "")
        crime = CRIME.search(head) and not _VERDICT.search(head)

        body = bool(_BODY.search(head + " " + str(out.get("reel_script") or "") + " " + str(out.get("caption") or "")))

        def fix(s):
            return judge_out(kind_words(_rotten(s, body)))
        for k in ("headline_ta", "tamil_headline", "reel_script", "caption"):
            if isinstance(out.get(k), str):
                out[k] = fix(out[k])
        if crime:
            for k, least in (("reel_script", 3), ("caption", 3)):
                if isinstance(out.get(k), str):
                    out[k] = _no_confession(out[k], least, first=k == "caption")
        sp = out.get("slides_spec")
        as_text = isinstance(sp, str)
        sp = json.loads(sp if as_text else json.dumps(sp, ensure_ascii=False)) if sp else None
        if isinstance(sp, dict):
            for d in [sp, *(sp.get("slides") or [])]:
                for k, v in list(d.items()):
                    if isinstance(v, str):
                        d[k] = fix(v)
                    elif k == "lines" and isinstance(v, list):
                        v = [fix(x) if isinstance(x, str) else x for x in v]
                        keep = [x for x in v if not (isinstance(x, str) and (crime and _confesses(x) or not x.strip()))]
                        d[k] = keep or v
            out["slides_spec"] = json.dumps(sp, ensure_ascii=False) if as_text else sp
    except Exception:
        return story
    try:
        import known_issues
        import noname
        who = _named_ill(known_issues.texts(out))
        return noname.general(out, who[0]) if len(who) == 1 else out
    except Exception:
        return out

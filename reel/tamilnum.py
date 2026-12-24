"""Numbers -> Tamil words for the voice. The old voice code read every digit separately ("56" -> "ஐந்து ஆறு", "1,200" -> digit by digit)."""
import re

ONES = ["", "ஒன்று", "இரண்டு", "மூன்று", "நான்கு", "ஐந்து", "ஆறு", "ஏழு", "எட்டு", "ஒன்பது"]
TEENS = {10: "பத்து", 11: "பதினொன்று", 12: "பன்னிரண்டு", 13: "பதிமூன்று", 14: "பதினான்கு", 15: "பதினைந்து", 16: "பதினாறு",
         17: "பதினேழு", 18: "பதினெட்டு", 19: "பத்தொன்பது"}
TENS = {2: "இருபது", 3: "முப்பது", 4: "நாற்பது", 5: "ஐம்பது", 6: "அறுபது", 7: "எழுபது", 8: "எண்பது", 9: "தொண்ணூறு"}
TENS_JOIN = {2: "இருபத்து", 3: "முப்பத்து", 4: "நாற்பத்து", 5: "ஐம்பத்து", 6: "அறுபத்து", 7: "எழுபத்து", 8: "எண்பத்து", 9: "தொண்ணூற்று"}
HUND = {1: "நூறு", 2: "இருநூறு", 3: "முந்நூறு", 4: "நானூறு", 5: "ஐந்நூறு", 6: "அறுநூறு", 7: "எழுநூறு", 8: "எண்ணூறு", 9: "தொள்ளாயிரம்"}
HUND_JOIN = {1: "நூற்று", 2: "இருநூற்று", 3: "முந்நூற்று", 4: "நானூற்று", 5: "ஐந்நூற்று", 6: "அறுநூற்று", 7: "எழுநூற்று", 8: "எண்ணூற்று", 9: "தொள்ளாயிரத்து"}


def _below_100(n):
    if n < 10:
        return ONES[n]
    if n < 20:
        return TEENS[n]
    t, o = divmod(n, 10)
    return TENS[t] if o == 0 else TENS_JOIN[t] + " " + ONES[o]


def _below_1000(n):
    h, r = divmod(n, 100)
    if h == 0:
        return _below_100(r)
    if r == 0:
        return HUND[h]
    rest = _below_100(r)
    if r < 10 and rest[0] in VSIGN:      # owner 14 Dec: 108 -> நூற்றெட்டு (not 'நூற்று எட்டு'), 105 -> நூற்றைந்து
        return HUND_JOIN[h][:-1] + VSIGN[rest[0]] + rest[1:]
    return HUND_JOIN[h] + " " + rest


def _mult(w):
    """number used before ஆயிரம்/லட்சம்/கோடி: ஒன்று -> ஒரு, பதினொன்று -> பதினொரு"""
    return re.sub(r"பதினொன்று$", "பதினொரு", re.sub(r"ஒன்று$", "ஒரு", w))


def words(n):
    """0 .. 99,99,99,999"""
    if n == 0:
        return "பூஜ்ஜியம்"
    parts = []
    crore, n = divmod(n, 10_000_000)
    lakh, n = divmod(n, 100_000)
    thou, n = divmod(n, 1000)
    if crore:
        # owner 24 Dec (RN-1477, ரூ.4,155.41 கோடி): 1,000 crore and more stopped every voice, so the reel was never made
        parts.append(_mult(words(crore)) + (" கோடியே" if (lakh or thou or n) else " கோடி"))
    if lakh:
        parts.append(_mult(_below_1000(lakh)) + (" லட்சத்து" if (thou or n) else " லட்சம்"))
    if thou:
        parts.append(("" if thou == 1 else _mult(_below_1000(thou)) + " ") + ("ஆயிரத்து" if n else "ஆயிரம்"))
    if n:
        parts.append(_below_1000(n))
    out = " ".join(p for p in parts if p).strip()
    out = re.sub(r"த்து ஒரு ஆயிர", "த்தொரு ஆயிர", out)
    for a, b in _AYIRAM:      # இரண்டு ஆயிரம் -> இரண்டாயிரம் (the form a news reader says)
        out = re.sub(a + r" ஆயிர", b + "ாயிர", out)
    return out


# owner 14 Dec: tens and the -த்தோர் form too: ஐம்பது ஆயிரம் -> ஐம்பதாயிரம், நாற்பத்து ஒரு ஆயிரம் -> நாற்பத்தோராயிரம்
_AYIRAM = [("த்தொரு", "த்தோர"), ("இருபது", "இருபத"), ("முப்பது", "முப்பத"), ("நாற்பது", "நாற்பத"), ("ஐம்பது", "ஐம்பத"), ("அறுபது", "அறுபத"),
           ("எழுபது", "எழுபத"), ("எண்பது", "எண்பத"), ("தொண்ணூறு", "தொண்ணூற"), ("பதினொரு", "பதினோர"), ("பன்னிரண்டு", "பன்னிரண்ட"), ("இரண்டு", "இரண்ட"), ("மூன்று", "மூவ"), ("நான்கு", "நால"), ("ஐந்து", "ஐய"), ("ஏழு", "ஏழ"), ("எட்டு", "எட்ட"), ("ஒன்பது", "ஒன்பத"), ("பத்து", "பத்த"), ("ஆறு", "ஆற")]


ORD = re.compile(r"(\d[\d,]*)\s*-?\s*(ஆம்|ம்)(?![\u0B80-\u0BFF])")      # owner 14 Dec: '108 ஆம்புலன்ஸ்' is not an ordinal
ORD_VADU = re.compile(r"(\d[\d,]*)\s*-?\s*(?:ஆவது|வது)")
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
SHORT_MONTH = ["ஜன", "பிப்", "மார்", "ஏப்", "", "", "", "ஆக", "செப்", "அக்", "நவ", "டிச"]
MONTHS = ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"]
DAYPART = r"(காலை|மாலை|இரவு|மதியம்|அதிகாலை|பிற்பகல்|முற்பகல்|நண்பகல்|நள்ளிரவு)"


def half(n, money=False):
    """2.5 -> இரண்டரை, 10.5 -> பத்தரை (how a news reader says a half); money=True: 4.5 -> நாலரை (4½ லட்சம்)"""
    if n == 0:
        return "அரை"
    w = words(n)
    if money and n == 4:
        return "நாலரை"
    return w[:-1] + "ரை" if w.endswith("ு") else w + " அரை"


def _time(h, mm):
    h, mm = int(h), int(mm)
    if mm == 0:
        return words(h)
    if mm == 30:
        return half(h)
    return words(h) + " மணி " + words(mm) + " நிமிடம்"      # owner 13 Dec: 2.02 was heard 'இரண்டு இரண்டு'


MIN_FORM = {"": "நிமிடம்", "க்கு": "நிமிடத்துக்கு", "யளவில்": "நிமிட அளவில்", "க்குள்": "நிமிடத்துக்குள்", "யில்": "நிமிடத்தில்",
            "யிலிருந்து": "நிமிடத்திலிருந்து", "க்கும்": "நிமிடத்துக்கும்"}


def _clock(m):
    """owner 13 Dec: '2.02 மணிக்கு' -> 'இரண்டு மணி இரண்டு நிமிடத்துக்கு' (the hour word is said once, then the minutes);
    full / half hours stay 'நான்கு மணிக்கு' / 'பத்தரை மணி'"""
    h, mm, unit = int(m.group(1)), int(m.group(2)), m.group(3)
    if mm in (0, 30):
        return _time(h, mm) + " " + unit
    rest = unit[3:] if unit.startswith("மணி") else ""
    return words(h) + " மணி " + words(mm) + " " + MIN_FORM.get(rest, "நிமிடம்")



# ---- owner 12 Nov (RN-534): numbers that belong to an ENGLISH name are said in English, as people say them -------------------
EN = {0: "ஜீரோ", 1: "ஒன்", 2: "டூ", 3: "த்ரீ", 4: "ஃபோர்", 5: "ஃபைவ்", 6: "சிக்ஸ்", 7: "செவன்", 8: "எய்ட்", 9: "நைன்", 10: "டென்",
      11: "லெவன்", 12: "ட்வெல்வ்", 13: "தர்டீன்", 14: "ஃபோர்டீன்", 15: "ஃபிஃப்டீன்", 16: "சிக்ஸ்டீன்", 17: "செவன்டீன்",
      18: "எய்டீன்", 19: "நைன்டீன்"}
EN_TENS = {2: "ட்வென்டி", 3: "தர்டி", 4: "ஃபோர்டி", 5: "ஃபிஃப்டி", 6: "சிக்ஸ்டி", 7: "செவன்டி", 8: "எய்டி", 9: "நைன்டி"}
LET = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", ["ஏ", "பி", "சி", "டி", "இ", "எஃப்", "ஜி", "ஹெச்", "ஐ", "ஜே", "கே", "எல்", "எம்", "என்", "ஓ",
                                              "பி", "க்யூ", "ஆர்", "எஸ்", "டி", "யூ", "வி", "டபிள்யூ", "எக்ஸ்", "வை", "இசட்"]))
# words / letter names that are followed by an English number: பிளஸ் 2, குரூப் 4, டி20, ஆர்15, ஏ1 (accused), வி3, ஐ50
EN_WORD = r"பிளஸ்|குரூப்|லெவல்|மாடல்|டைப்|வெர்ஷன்"      # may have a space before the number: பிளஸ் 2, குரூப் 4
EN_LETTER = r"ஏ|பி|சி|டி|ஜி|ஐ|ஜே|கே|எல்|எம்|என்|ஆர்|எஸ்|வி|எக்ஸ்|எஃப்|யூ|வை|இசட்|க்யூ|டபிள்யூ|[A-Za-z]{1,3}"      # attached only: டி20, ஆர்15, ஏ1, T20
# ('எம்.எல்.ஏ. 3 பேர்' keeps 'மூன்று': a letter with a SPACE before the number is not an English name)
EN_SUFFIX = r"ஜி|டி|ஏ|பி|சி|எக்ஸ்|[A-Za-z]"      # 4ஜி, 5G, 3டி, குரூப் 2ஏ
TA = "\u0B80-\u0BFF"


def en_number(n):
    if n < 20:
        return EN[n]
    if n < 100:
        t, o = divmod(n, 10)
        return EN_TENS[t] + ("" if o == 0 else " " + EN[o])
    return " ".join(EN[int(c)] for c in str(n))      # model numbers: 150 -> ஒன் ஃபைவ் ஜீரோ


def _letters(w):
    return " ".join(LET.get(c.upper(), c) for c in w) if re.fullmatch(r"[A-Za-z]+", w) else w


def english_names(t):
    t = re.sub(r"(?<![\d.,])(\d{1,2})[-–]?(" + EN_SUFFIX + r")(?![" + TA + r"A-Za-z])",
               lambda m: en_number(int(m.group(1))) + " " + _letters(m.group(2)), t)
    t = re.sub(r"(?<![" + TA + r"A-Za-z\d])(?:(" + EN_WORD + r")\s*[-–]?\s*|(?!NH|SH)(" + EN_LETTER + r")[-–]?)(\d{1,3})(?!\d|[,.]\d)",
               lambda m: _letters(m.group(1) or m.group(2)) + " " + en_number(int(m.group(3))), t)
    t = re.sub(r"\+\s*([12])(?![\d.,])", lambda m: "பிளஸ் " + en_number(int(m.group(1))), t)      # +2 / +1
    return t


# ---- owner 12 Nov: a case ending written after a number is part of the word: 40-க்கும் -> நாற்பதுக்கும், 2021-ல் -> ...ஒன்றில் ---------
ENDINGS = r"இலிருந்து|லிருந்து|க்குள்|க்கும்|க்குப்|க்கு|ஆகவும்|ஆகும்|ஆக|ஆல்|இல்|இன்|ல்|உம்|ஐ|ஓடு|உடன்"
NUM_END = re.compile(r"(?P<n>\d[\d,]*(?:\.\d+)?)(?:\s*[-–]\s*)?(?P<end>" + ENDINGS + r")(?![" + TA + r"])")
VSIGN = {"அ": "", "ஆ": "ா", "இ": "ி", "ஈ": "ீ", "உ": "ு", "ஊ": "ூ", "எ": "ெ", "ஏ": "ே", "ஐ": "ை", "ஒ": "ொ", "ஓ": "ோ"}


def join_ending(w, e):
    w = w.rstrip()
    if not e:
        return w
    if e in ("ல்", "லிருந்து"):
        e = "இ" + e                                  # 2021ல் = 2021இல்
    if e[0] in VSIGN:
        sign, rest = VSIGN[e[0]], e[1:]
        if w.endswith("ு"):
            return w[:-1] + sign + rest                 # ஒன்று+இல் -> ஒன்றில், ஆறு+ஆக -> ஆறாக
        if w.endswith("ம்"):
            if e[0] in "இஐஓ" or e == "ஆல்":
                return w[:-2] + "த்த" + sign + rest      # ஆயிரம்+இல் -> ஆயிரத்தில்
            if e == "உடன்":
                return w[:-2] + "த்துடன்"
            return w[:-1] + sign + rest                 # ஆயிரம்+ஆக -> ஆயிரமாக
        if w.endswith("்"):
            return w[:-1] + sign + rest                 # ரூபாய்+ஆக -> ரூபாயாக
        return w + "ய" + sign + rest                    # கோடி+இல் -> கோடியில்
    if w.endswith("ம்"):
        return w[:-2] + "த்து" + e                      # ஆயிரம்+க்கு -> ஆயிரத்துக்கு
    return w + e                                        # நாற்பது+க்கும் -> நாற்பதுக்கும், ரூபாய்+க்கு -> ரூபாய்க்கு


DIGIT = ["பூஜ்ஜியம்", "ஒன்று", "இரண்டு", "மூன்று", "நான்கு", "ஐந்து", "ஆறு", "ஏழு", "எட்டு", "ஒன்பது"]
# owner 13 Dec (Tirupur RN-717: '99521 83761' was read 'தொண்ணூற்று ஒன்பதாயிரத்து ஐந்நூற்று இருபத்து ஒன்று ...' - the same words again
# and again): a phone / landline / long code is read DIGIT BY DIGIT, its groups with a short pause (", ")
_UNIT_AFTER = re.compile(r"\s*(?:ரூபாய்|ரூ\.|கோடி|லட்சம்|ஆயிரம்|பேர்|டன்|ஏக்கர்|கிலோ|கி\.?மீ|மீட்டர்|சதுர|லிட்டர்|வாக்கு|மாணவ|குடும்ப|வீடு"
                         r"|கன\s?அடி|கன\s?மீட்டர்|டி\.?எம்\.?சி|மெகா\s?வாட்|யூனிட்|வாகன|பயணி|பக்தர்|நபர்|விவசாயி|பயனாளி|ஹெக்டேர்|மூட்டை"
                         r"|மரக்கன்று|கால்நடை|முட்டை|அடி|சதவீத|%)")      # owner 14 Dec: '120000 கனஅடி', '25000-50000 பேர்' are amounts


def is_amount(t, start, end):
    """owner 14 Dec: the number t[start:end] is an amount / count, never a phone number - a unit after it (பேர், கனஅடி, ரூபாய் ...),
    ₹ / ரூ before it, or a range of round numbers ('25000-50000')"""
    if re.search(r"(?:₹|ரூ\.?|Rs\.?)\s*$", t[max(0, start - 5):start]) or _UNIT_AFTER.match(t, end):
        return True
    m = re.fullmatch(r"\s*(\d+)\s*[-–]\s*(\d+)\s*", t[start:end])
    return bool(m and m.group(1).endswith("000") and m.group(2).endswith("000"))
_PHONE_PATTERNS = [
    re.compile(r"(?:\+\s?91[\s-]?|(?<![\d])0(?=\d{10}(?!\d)))(\d{5})[\s-]?(\d{5})(?![\d])"),     # +91 98765 43210 / 09876543210
    re.compile(r"(?<![\d,.])(0\d{2,4})[\s-](\d{6,8})(?!\d|[,.]\d)"),                                   # 0421-2241234 (STD landline)
    re.compile(r"(?<![\d,.])(\d{5})[\s-](\d{5})(?!\d|[,.]\d)"),                                        # 99521 83761
    re.compile(r"(?<![\d,.])([6-9]\d{9})(?!\d|[,.]\d)"),                                                 # 9952183761
    re.compile(r"(?<![\d,.])(1800)[\s-]?(\d{3})[\s-]?(\d{3,4})(?!\d|[,.]\d)"),                          # 1800 425 1234 toll-free
]


def digits_aloud(s):
    """'99521' -> 'ஒன்பது ஒன்பது ஐந்து இரண்டு ஒன்று'"""
    return " ".join(DIGIT[int(c)] for c in s if c.isdigit())


def speak_phones(t):
    """phone-like numbers in t -> digit by digit (groups joined with ', '); 6+ digit codes without a unit (PIN 641603, ID numbers)
    also digit by digit; money and counts (with ரூ / ₹ before, or a unit after) are left to the number reader"""
    for pat in _PHONE_PATTERNS:
        t = pat.sub(lambda m, s=t: m.group() if is_amount(s, m.start(), m.end())
                    else ", ".join(digits_aloud(g) for g in m.groups() if g) + " ", t)

    def _long(m):
        if is_amount(t_now, m.start(), m.end()) or m.group().endswith("000"):      # owner 14 Dec: '120000' is a count, not a code
            return m.group()
        return digits_aloud(m.group()) + " "
    t_now = t
    t = re.sub(r"(?<![\d,.])\d{6,}(?!\d|[,.]\d)", _long, t)
    return re.sub(r"[ ]{2,}", " ", t)


# ---- owner 14 Dec (audit: 'ரூ.13 லட்சத்துக்கு' was read 'பதிமூன்று ரூபாய் லட்சத்துக்கு'; '7½ கோடி' lost its half; 'ரூ.1.92 கோடி' was 'ஒன்று புள்ளி ...'):
# money / amounts written with லட்சம் / கோடி / ஆயிரம் (any case ending) are read as one phrase, ரூபாய் after the LAST unit
_UNIT_WORD = {"லட்ச": ("லட்சம்", 100_000, "லட்சத்து"), "கோடி": ("கோடி", 10_000_000, "கோடியே"), "ஆயிர": ("ஆயிரம்", 1000, "ஆயிரத்து")}
_P1 = re.compile(r"(?<![\d.,])(?:(₹|ரூ\.?)\s*)?(\d[\d,]*(?:\.\d+)?)\s*(லட்ச|கோடி|ஆயிர)([\u0B80-\u0BFF]*)")
_PN = re.compile(r"\s+(\d[\d,]*)\s*(லட்ச|கோடி|ஆயிர)([\u0B80-\u0BFF]*)")
_RUPEE = re.compile(r"\s*ரூபாய்([\u0B80-\u0BFF]*)")
_SIGN_VOWEL = {v: k for k, v in VSIGN.items() if v}


def _combining(u, rest):
    return rest == ("யே" if u == "கோடி" else "த்து")


def _unit_ending(u, rest):
    """(ending for join_ending, trailing 'ப்') of the case ending written on a unit word (லட்சத்துக்கு -> 'க்கு', கோடியை -> 'ஐ'); None = not understood"""
    tail = ""
    if rest.endswith("ப்") and len(rest) > 2:
        rest, tail = rest[:-2], "ப்"
    if rest in ("", "ம்") and u != "கோடி":
        return "", tail
    if rest == "" and u == "கோடி":
        return "", tail
    if rest == "த்துடன்":
        return "உடன்", tail
    if rest == "த்திற்கு":
        return "க்கு", tail
    for lead in (("த்து", "த்த", "ம") if u != "கோடி" else ("ய",)):
        if rest.startswith(lead) and not (lead == "த்து" and rest[4:5] in ("ட",)):
            r = rest[len(lead):]
            if r[:1] in _SIGN_VOWEL:
                r = _SIGN_VOWEL[r[:1]] + r[1:]
            elif r[:1] in ("ா",):
                r = "ஆ" + r[1:]
            if r == "" and lead == "ம":
                return "", tail
            if re.fullmatch(ENDINGS, r):
                return r, tail
            return None
    if re.fullmatch(ENDINGS, rest):
        return rest, tail
    return None


def _money_words(parts, rs):
    """parts [(number text, unit stem)] -> Tamil words (no case ending, no ரூபாய்); None when it can not be said"""
    out = []
    for i, (n, u) in enumerate(parts):
        nom, mult, comb = _UNIT_WORD[u]
        last = i == len(parts) - 1
        n = n.replace(",", "")
        if "." in n:
            if len(parts) > 1:
                return None
            from decimal import Decimal
            d = Decimal(n)
            if d - int(d) == Decimal("0.5"):
                return half(int(d), True) + " " + nom
            v = d * mult
            if v != int(v):
                return None
            return words(int(v))      # 1.92 கோடி -> ஒரு கோடியே தொண்ணூற்று இரண்டு லட்சம்
        n = int(n)
        if u == "ஆயிர" and n == 1:
            w = comb if not last else nom
        else:
            w = _mult(words(n)) + " " + (nom if last else comb)
            if u == "ஆயிர":
                w = re.sub(r"த்து ஒரு ஆயிர", "த்தொரு ஆயிர", w)
                for a, b in _AYIRAM:
                    w = re.sub(a + r" ஆயிர", b + "ாயிர", w)
        out.append(w)
    return " ".join(out)


def money(t):
    out, pos = [], 0
    while True:
        m = _P1.search(t, pos)
        if not m:
            out.append(t[pos:])
            return "".join(out)
        out.append(t[pos:m.start()])
        rs, n, u, rest = m.groups()
        parts, end = [(n, u)], m.end()
        while _combining(u, rest):
            m2 = _PN.match(t, end)
            if not m2:
                break
            n, u, rest = m2.groups()
            parts.append((n, u))
            end = m2.end()
        rp = _RUPEE.match(t, end)
        if rp and rest in ("", "ம்"):
            rest, end, u = rp.group(1), rp.end(), "கோடி"      # 'ரூ.5 கோடி ரூபாய்க்கு': the ending is on ரூபாய்
            rs = rs or "ரூ"
        special = "." in parts[0][0] or any(c in parts[0][0] for c in "½")
        if not (rs or special) or _combining(u, rest):
            out.append(t[m.start():end])
            pos = end
            continue
        ue = _unit_ending(u, rest)
        ph = _money_words(parts, rs)
        if ue is None or ph is None:
            out.append(t[m.start():end])
            pos = end
            continue
        e, tail = ue
        out.append((ph + " " + join_ending("ரூபாய்", e) if rs else join_ending(ph, e)) + tail + " ")
        pos = end


_ADJ_NOT = re.compile(r"(?:முதல்|வரை|ஆம்|ஆவது|வது|தேதி|மற்றும்|ஆகிய|என|ஆகும்|ஆக|பேர்|புள்ளி|அல்லது|ஜனவரி|பிப்ரவரி|மார்ச்|ஏப்ரல்|மே|ஜூன்|ஜூலை|ஆகஸ்ட்|செப்டம்பர்|அக்டோபர்|நவம்பர்|டிசம்பர்)")


def adjective(w):
    """owner 14 Dec: a number before a noun: ஒன்று -> ஒரு, பதினொன்று -> பதினொரு, அறுபத்து ஒன்று -> அறுபத்தொரு"""
    if w == "ஒன்று":
        return "ஒரு"
    if w.endswith("பதினொன்று"):
        return w[:-9] + "பதினொரு"
    if w.endswith(" ஒன்று"):
        head = w[:-6]
        return head[:-1] + "ொரு" if head.endswith("ு") else head + " ஒரு"
    return w


def speak_numbers(t):
    """replace every number in a Tamil sentence by its Tamil words (12ம் -> பன்னிரண்டாம், 11,600 -> பதினோராயிரத்து அறுநூறு style)"""
    t = re.sub(r"<[^>]+>", "", t)                       # stray html (<b>56</b>)
    t = re.sub(r"(?<![" + TA + r"])நெ\.\s*(?=\d)", "எண் ", t)      # நெ.4 வார்டு -> எண் நான்கு வார்டு
    t = re.sub(r"(\d*)\s?([½¼¾])", lambda m: (m.group(1) or "0") + {"½": ".5", "¼": ".25", "¾": ".75"}[m.group(2)], t)      # owner 14 Dec: 7½ கோடி
    t = re.sub(r"(?<![\u0B80-\u0BFF])(ஜன|பிப்|மார்|ஏப்|ஆக|செப்|அக்|நவ|டிச)\.\s?(\d{1,2})(?![\d])",
               lambda m: MONTHS[SHORT_MONTH.index(m.group(1))] + " " + m.group(2), t)      # owner 14 Dec: 'டிச.14' -> 'டிசம்பர் 14'
    t = speak_phones(t)      # owner 13 Dec: phone / landline / long codes digit by digit (before the date / range rules)
    t = re.sub(r"((?:எண்|எண்\.)\s*)(\d{3,})(?![\d,.])|((?:ரயில்|ரெயில்)\s*(?:எண்\s*)?)(\d{4,})(?![\d,.])",
               lambda m: (m.group(1) or m.group(3)) + digits_aloud(m.group(2) or m.group(4)) + " ", t)      # owner 14 Dec: train / vehicle numbers digit by digit
    t = english_names(t)      # owner 12 Nov (RN-534 'பிளஸ் 2'): a number that is part of an English name is said in English
    # dates 26.10.2026 / 26/10/2026 / 26-10-2026 -> அக்டோபர் 26ஆம் தேதி (2026)
    def _date(m):
        d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
        if not (1 <= d <= 31 and 1 <= mo <= 12):
            return m.group()
        import datetime
        y = ("20" + y) if len(y) == 2 else y
        year = "" if y == str(datetime.date.today().year) else f"{y}ஆம் ஆண்டு "      # the current year is not read out
        return f"{year}{MONTHS[mo - 1]} {d}ஆம் தேதி "
    t = re.sub(r"(?<![\d.])(\d{1,2})[./-](\d{1,2})[./-](\d{4}|\d{2})(?![\d.])\s*(தேதி)?", lambda m: _date(m), t)
    # times: காலை 10.30 மணி / 4:30 மணிக்கு -> பத்தரை மணி / நான்கரை மணிக்கு; 10.45 மணி -> பத்து நாற்பத்து ஐந்து மணி
    t = re.sub(r"(?<![\d.])(\d{1,2})[.:](\d{2})\s*(மணி[\u0B80-\u0BFF]*|ம\.|hrs)", _clock, t)      # owner 13 Dec
    t = re.sub(DAYPART + r"\s*(\d{1,2})[.:](\d{2})(?![\d])", lambda m: m.group(1) + " " + _time(m.group(2), m.group(3)), t)
    # money with paise: ரூ.5.70 -> 5 ரூபாய் 70 காசு (not "five point seven zero")
    def _paise(m):
        rs, ps = m.group(1), (m.group(2) + "0")[:2]
        return f"{rs} ரூபாய்" + ("" if int(ps) == 0 else f" {int(ps)} காசு")
    t = re.sub(r"(?:₹|ரூ\.?)\s*(\d[\d,]*)\.(\d{1,2})(?![\d])(?!\s*(?:லட்ச|ஆயிர|கோடி))", _paise, t)
    # ranges: 10-12 வகுப்பு -> 10 முதல் 12; a year range 2025-26 is read as two numbers
    t = re.sub(r"(?<![\d.])(\d{4})\s*[-–]\s*(\d{2})(?![\d])", r"\1 \2", t)
    t = re.sub(r"(?<![\d.])(\d[\d,]*)\s*[-–]\s*(\d[\d,]*)(?![\d.])", r"\1 முதல் \2", t)
    t = money(t)      # owner 14 Dec
    t = re.sub(r"(?:₹|ரூ\.?)\s*(\d[\d,]*(?:\.\d+)?)\s*(லட்சம்|ஆயிரம்|கோடி)", r"\1 \2 ரூபாய்", t)      # ரூ.9 லட்சம் -> 9 லட்சம் ரூபாய்
    t = re.sub(r"(?:₹|ரூ\.?)\s*(\d[\d,]*(?:\.\d+)?)(?:(?:\s*[-–]\s*|\s+)?(" + ENDINGS + r")(?![" + TA + r"]))?",
               lambda m: m.group(1) + " " + (join_ending("ரூபாய்", m.group(2)) if m.group(2) else "ரூபாய்"), t)      # ரூ.11,600 -> 11,600 ரூபாய்
    t = t.replace("%", " சதவீதம்")

    def ordinal(m):
        n = int(m.group(1).replace(",", ""))
        w = words(n)
        return (w[:-1] + "ாம்" if w.endswith("ு") else w + "ஆம்") + " "

    def vadu(m):
        w = words(int(m.group(1).replace(",", "")))
        return (w[:-1] + "ாவது" if w.endswith("ு") else (w[:-2] + "மாவது" if w.endswith("ம்") else w + "ஆவது")) + " "

    def num(m):
        s = m.group().replace(",", "")
        if "." in s:
            a, b = s.split(".", 1)
            if b.rstrip("0") == "5":
                return half(int(a)) + " "
            if b.rstrip("0") == "":
                return words(int(a)) + " "
            b = b.rstrip("0")      # owner 13 Dec: 3.600 -> மூன்று புள்ளி ஆறு; 7.44 -> ஏழு புள்ளி நாற்பத்து நான்கு (not 'நான்கு நான்கு')
            if len(b) <= 2 and not b.startswith("0"):
                return words(int(a)) + " புள்ளி " + words(int(b)) + " "
            return words(int(a)) + " புள்ளி " + " ".join(ONES[int(c)] or "பூஜ்ஜியம்" for c in b) + " "
        if len(s) > 9:
            return " ".join(ONES[int(c)] or "பூஜ்ஜியம்" for c in s) + " "
        return words(int(s)) + " "
    t = re.sub(r"(?<![\d.,:/\-–])0\d+(?![\d]|[.:,]\d)", lambda m: digits_aloud(m.group()) + " ", t)      # owner 14 Dec: 006 -> digit by digit
    t = ORD_VADU.sub(vadu, t)
    t = ORD.sub(ordinal, t)
    t = NUM_END.sub(lambda m: join_ending(num(NUM.match(m.group("n"))), m.group("end")) + " ", t)      # 40-க்கும் -> நாற்பதுக்கும்
    def num_adj(m):      # owner 14 Dec: 1 before a noun -> ஒரு (ஒரு கோடி / கிலோ / கடை), 61 வயது -> அறுபத்தொரு வயது
        w = num(m)
        nx = re.match(r"\s*([\u0B80-\u0BFF]+)", m.string[m.end():])
        s_ = m.group().replace(",", "")
        if nx and s_.isdigit() and not 1900 <= int(s_) <= 2100 and not _ADJ_NOT.match(nx.group(1)):
            w = adjective(w.strip()) + " "
        return w
    t = NUM.sub(num_adj, t)
    return re.sub(r"\s+", " ", t).strip()


if __name__ == "__main__":
    for s in ["56 தென்னை மரங்கள்", "ரூ.11,600 பறிமுதல்", "1,200 வாக்காளர்கள்", "12ம் தேதி 20ம் தேதி", "2,600 டன்", "10 ரூபாய் இயக்கம்", "<b>200</b> சவுக்கு", "24 ஏக்கர்", "45%", "3.5 கோடி", "105 பேர்", "2026"]:
        print(s, "->", speak_numbers(s))

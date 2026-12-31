"""Full place names and spoken forms. News sites shorten names (மே.பாளையம், பெ.நா.பாளையம்) and use abbreviations (ஆர்.டி.ஓ.): a voice engine reads
those badly and many viewers do not recognise them. Everything we publish uses the full name; the reel voice also gets spoken role words."""
import re

# (pattern, full name). The ending (-ில், -இல், -க்கு ...) after the matched name is kept.
PLACES = [
    (r"(?<![\u0B80-\u0BFF.])ப\s?\.\s?வேல(?:ூ|ுா)ர", "பரமத்தி வேலூர"),
    (r"மே\s?\.\s?பாளைய", "மேட்டுப்பாளைய"),
    (r"பெ\s?\.\s?நா\s?\.\s?பாளைய", "பெரியநாயக்கன்பாளைய"),
    (r"கோயமுத்தூ", "கோயம்புத்தூ"),
    (r"கோயம்புத்துா", "கோயம்புத்தூ"),
]
# only for the spoken reel script (the screen text may keep the short, well-known forms)
D = r"\s?\.\s?"      # the dot between the letters of a Tamil abbreviation (எஸ்.ஐ. / எஸ் . ஐ)
ROLES = [
    # longest first: ஏ.டி.எஸ்.பி. must not become ஏ.+டி.எஸ்.பி.
    (r"ஏ" + D + r"டி" + D + r"எஸ்" + D + r"பி\s?\.?,?|(?<![A-Za-z])ADSP(?![A-Za-z])", "கூடுதல் காவல் கண்காணிப்பாளர்"),
    (r"எஸ்" + D + r"எஸ்" + D + r"ஐ\s?\.?,?|(?<![A-Za-z])SSI(?![A-Za-z])", "சிறப்பு உதவி ஆய்வாளர்"),
    (r"(?<![அ-ஹ.])எஸ்" + D + r"ஐ\s?\.?,?|(?<![A-Za-z])SI(?![A-Za-z])", "காவல் உதவி ஆய்வாளர்"),
    (r"(?<![A-Za-z])DSP(?![A-Za-z])", "காவல் துணை கண்காணிப்பாளர்"),
    (r"(?<![A-Za-z])SP(?![A-Za-z])", "காவல் கண்காணிப்பாளர்"),
    (r"எம்" + D + r"எல்" + D + r"ஏ\s?\.?,?|(?<![A-Za-z])MLA(?![A-Za-z])", "சட்டமன்ற உறுப்பினர்"),
    (r"(?<![அ-ஹ.])எம்" + D + r"பி\s?\.?,?(?!\s?[அ-ஹ]\s?\.)|(?<![A-Za-z])MP(?![A-Za-z])", "நாடாளுமன்ற உறுப்பினர்"),
    (r"வி" + D + r"ஏ" + D + r"ஓ\s?\.?,?|(?<![A-Za-z])VAO(?![A-Za-z])", "கிராம நிர்வாக அலுவலர்"),
    (r"(?<![அ-ஹ.])ஆர்" + D + r"ஐ\s?\.?,?(?!\s?[அ-ஹ]\s?\.)", "வருவாய் ஆய்வாளர்"),
    (r"(?<![A-Za-z])RDO(?![A-Za-z])", "வருவாய் கோட்டாட்சியர்"),
    (r"(?<![A-Za-z])BDO(?![A-Za-z])", "வட்டார வளர்ச்சி அலுவலர்"),
    (r"(?<![A-Za-z])DRO(?![A-Za-z])", "மாவட்ட வருவாய் அலுவலர்"),
    (r"டி" + D + r"என்" + D + r"இ" + D + r"பி\s?\.?,?|(?<![A-Za-z])TNEB(?![A-Za-z])", "மின்சார வாரியம்"),
    (r"(?<![A-Za-z])TNSTC(?![A-Za-z])", "அரசுப் போக்குவரத்துக் கழகம்"),
    (r"(?<=\d)\s?எம்" + D + r"எம்\s?\.?,?", " மில்லிமீட்டர்"),      # 19 Nov: '300 எம்.எம். குழாய்' (the English mm)
    (r"மி" + D + r"மீ\s?\.?,?", "மில்லிமீட்டர்"),
    (r"செ" + D + r"மீ\s?\.?,?", "சென்டிமீட்டர்"),
    (r"கி" + D + r"கி(?:ராம்)?(?![\u0B80-\u0BFF])(?:\s?\.)?,?", "கிலோகிராம்"),
    (r"ச" + D + r"அடி", "சதுர அடி"),
    (r"(?<![A-Za-z])No\.\s?", "எண் "),
    (r"(?<![A-Za-z])NEET(?![A-Za-z])", "நீட்"),
    (r"(?<![A-Za-z])TASMAC(?![A-Za-z])", "டாஸ்மாக்"),
    (r"(?<![A-Za-z])COVID(?![A-Za-z])", "கோவிட்"),
    (r"ஆர்\s?\.\s?டி\s?\.\s?ஓ\s?\.?,?", "வருவாய் கோட்டாட்சியர்"),
    (r"டி\s?\.\s?ஆர்\s?\.\s?ஓ\s?\.?,?", "மாவட்ட வருவாய் அலுவலர்"),
    (r"பி\s?\.\s?டி\s?\.\s?ஓ\s?\.?,?", "வட்டார வளர்ச்சி அலுவலர்"),
    (r"டி\s?\.\s?எஸ்\s?\.\s?பி\s?\.?,?", "காவல் துணை கண்காணிப்பாளர்"),
    (r"எஸ்\s?\.\s?பி\s?\.?,?", "காவல் கண்காணிப்பாளர்"),
    (r"ஜி\s?\.\s?ஹெச்\s?\.?,?|ஜி\s?\.\s?எச்\s?\.?,?", "அரசு மருத்துவமனை"),
    (r"கி\s?\.\s?மீ\s?\.?,?", "கிலோமீட்டர்"),
    (r"அக்\s?\.", "அக்டோபர்"),
]


_SIGNS = "\u0bbe\u0bbf\u0bc0\u0bc1\u0bc2\u0bc6\u0bc7\u0bc8\u0bca\u0bcb\u0bcc"
_ABBR_MONTHS = {"ஜன": "ஜனவரி", "பிப்": "பிப்ரவரி", "மார்": "மார்ச்", "ஏப்": "ஏப்ரல்", "ஆக": "ஆகஸ்ட்", "செப்": "செப்டம்பர்", "அக்": "அக்டோபர்",
                "நவ": "நவம்பர்", "டிச": "டிசம்பர்"}


# owner 23 Dec: the papers' old print forms and a word typed twice never reach the screen, the caption or the voice
def old_print(text):
    """'வேலுார்' -> 'வேலூர்', 'அவா்கள்' -> 'அவர்கள்' (both old forms are invalid letter sequences today, so this never changes a good word)"""
    text = (text or "").replace("\u0bc1\u0bbe", "\u0bc2").replace("\u0bbe\u0bcd", "\u0bb0\u0bcd")
    text = re.sub("([\u0bbf\u0bc0])\\1", r"\1", text)      # 'திிருப்பூர்': the same vowel sign typed twice
    return text.replace("போலிஸ", "போலீஸ").replace("துய்மை", "தூய்மை")      # owner 23 Dec: Mohanur RN-1439 caption


# doubling that is normal Tamil and stays
REDUP = {"விடிய", "மெல்ல", "மெதுவாக", "சிறிது", "கொஞ்சம்", "வேகமாக", "அங்கும்", "இங்கும்", "தனித்தனி", "ஒவ்வொன்றாக", "நாள்", "வீடு", "தெரு",
         "கடகட", "பளபள", "மளமள", "சலசல", "திடீர்", "மீண்டும்", "நன்றாக", "யார்", "விட்டு", "மாறி", "டிஷூம்", "சிறு", "என்ன", "எங்கே", "வேறு",
         "புதிய", "பெரிய", "சின்ன", "மாதம்", "வரிசை", "ஒவ்வொரு"}
_TWICE = re.compile(r"(?<![\u0B80-\u0BFF])([\u0B80-\u0BFF]{4,}) \1(?![\u0B80-\u0BFF])")


# owner 24 Dec (Rasipuram RN-1456: 'பலகையும் வைக்கப்பட்டது வைக்கப்பட்டுள்ளது'): the same verb in two tenses side by side - the second one stays
_TWO_TENSES = re.compile(r"(?<![\u0B80-\u0BFF])([\u0B80-\u0BFF]{3,})(து|ன|னர்|ார்) (\1ுள்ள\2)(?![\u0B80-\u0BFF])")


# owner 29 Dec (Namakkal RN-1576 'அறிமுகம் செய்தார் செய்துள்ளார்'): the writer gave the same verb twice, the second form stays
_VERB_TWICE = re.compile(r"(?<!\S)(\S{2,})(?:தார்|தனர்|தது)\s+(\1துள்ள(?:ார்|னர்|து))|(?<!\S)(\S{2,})ி(?:னார்|னர்|யது)\s+(\3ியுள்ள(?:ார்|னர்|து))")


def undouble(text):
    """'கைது செய்யப்பட்டார் செய்யப்பட்டார்.' -> 'கைது செய்யப்பட்டார்.' (a comma or full stop between the two words keeps both: a list)"""
    text = _TWO_TENSES.sub(r"\3", text or "")
    return _TWICE.sub(lambda m: m.group(0) if m.group(1) in REDUP else m.group(1), text or "")


def full_places(text):
    for pat, full in PLACES:
        text = re.sub(pat, full, text or "")
    # owner 14 Dec (Namakkal RN-1068: 'ஜன. 24-ஆம் தேதி' was cut after 'ஜன.' and read with the wrong month): a short month before a date is written in full
    text = re.sub(r"(?<![\u0B80-\u0BFF])(ஜன|பிப்|மார்|ஏப்|ஆக|செப்|அக்|நவ|டிச)\s?\.\s?(?=\d)", lambda m: _ABBR_MONTHS[m.group(1)] + " ", text or "")
    text = re.sub(r"\(\s*பொ\s*\)\.?", "பொறுப்பு", text)      # owner 14 Dec: 'டிஎஸ்பி (பொ)' = in charge
    text = _VERB_TWICE.sub(lambda m: m.group(2) or m.group(4), text)
    return ages(undouble(old_print(text)))


MONTH_WORDS = ("ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்")


AGE_KEEP_UNDER, AGE_KEEP_FROM = 18, 60      # owner 12 Dec: an age is told only when it matters - a child / student, or an elderly person


def _age_kept(n):
    n = int(n)
    return n < AGE_KEEP_UNDER or n >= AGE_KEEP_FROM


def ages(text):
    """owner 28 Oct (RN-156 'செல்வம், 47,' / 'செல்வம் (47)'): newspaper shorthand ages are said with the word வயது - 'செல்வம் (47 வயது)'.
    owner 12 Dec ("do not mention age ... name only"): an adult's age after a name is left out - 'செல்வம் (47)' -> 'செல்வம்';
    a child's (under 18) or an elderly person's (60+) age stays, because there the age is part of the news: 'ராஜா (12 வயது)'."""
    W = r"(?<![\u0B80-\u0BFF])([\u0B80-\u0BFF]+)"
    keep = lambda f: lambda m: m.group(0) if m.group(1) in MONTH_WORDS else f(m)
    say = lambda m, tail="": f"{m.group(1)} ({m.group(2)} வயது){tail}" if _age_kept(m.group(2)) else f"{m.group(1)}{tail}"
    text = re.sub(W + r",\s?(\d{1,2}),(?!\s*\d)", keep(lambda m: say(m, ",")), text or "")
    text = re.sub(W + r"\s?\(\s*(?:வயது\s*)?(\d{1,2})(?:\s*வயது)?\s*\)", keep(say), text)
    # owner 12 Dec (4 days of stories: 'அப்துல் மஜித், 30 வயது;', '40 வயது சுப்பிரமணி', '25 வயது இளைஞர்'): the other ways an adult's age is
    # written are left out too. A sentence about an age LIMIT (job / scheme / exam: '18 முதல் 35 வயது வரை') is never touched.
    out = []
    B, E = r"(?:<b>)?", r"(?:</b>)?"      # the cards mark key words in bold: '<b>52 வயது</b>'
    A = B + r"(\d{1,2})\s?வயது(?:டையவர்)?" + E
    for sent in re.split(r"(?<=[.!?\n])", text):
        if LIMIT.search(sent):
            out.append(sent)
            continue
        new = sent
        # 'அவருக்கு 24 வயது.' - a sentence that only tells an adult's age
        new = re.sub(r"\s*(?:அவருக்கு|இவருக்கு)\s" + A + r"\s*[.;]\s*", lambda m: m.group(0) if _age_kept(m.group(1)) else "", new)
        # 'பாஸ்கர், 31 வயது, ...' / 'ஜானகிராமன், <b>52 வயது</b>"' / 'கோபாலகிருஷ்ணன் 35 வயது.'
        new = re.sub(W + r"(,?)\s?" + A + r"(?=\s*[,;.)\"\-–]|\s*என|\s*$)", lambda m: m.group(0) if _age_kept(m.group(3)) else m.group(1), new)
        # 'முருகன், 29 வயது ஆகியோரை' -> 'முருகன் ஆகியோரை'
        new = re.sub(W + r",\s?" + A + r"\s+(?=(?:<b>)?[஀-௿])", lambda m: m.group(0) if _age_kept(m.group(2)) else m.group(1) + " ", new)
        # owner 14 Dec: 'சுமார் 45 வயது மதிக்கத்தக்க ஆண்' -> 'ஆண்' - the whole estimate goes, never 'சுமார் மதிக்கத்தக்க ஆண்'
        new = re.sub(r"(?:(?<![\u0B80-\u0BFF])(?:சுமார்|ஏறத்தாழ|கிட்டத்தட்ட)\s+)?(?<![\d.,])" + B + r"(\d{1,2})\s?(?:வயதுடைய|வயதான|வயது)" + E
                     + r"(?:\s+(?:மதிக்கத்\s?தக்க|மதிக்கதக்க))?\s+(?=(?:<b>)?[஀-௿])", lambda m: m.group(0) if _age_kept(m.group(1)) else "", new)
        # '40 வயது சுப்பிரமணி' / '<b>25 வயது</b> இளைஞர்' / '23 வயது <b>நவீன்</b>'
        new = re.sub(r"(?<![\d.,])" + B + r"(\d{1,2})\s?(?:வயதுடைய|வயதான|வயது)" + E + r"\s+(?=(?:<b>)?[஀-௿])",
                     lambda m: m.group(0) if _age_kept(m.group(1)) else "", new)
        # 'திருவாடனையைச் சேர்ந்த <b>24 வயது</b>"' - an age alone at the end of a card line
        new = re.sub(r"\s" + A + r"(?=\")", lambda m: m.group(0) if _age_kept(m.group(1)) else "", new)
        out.append(new)
    return re.sub(r"(?<=[\u0B80-\u0BFF]),\s+(?=ஆகிய)", " ", "".join(out))      # 'குணசேகரன், ஆகிய மூவரையும்' -> 'குணசேகரன் ஆகிய மூவரையும்'


# a sentence that gives an age limit or range - it is a rule people must know, never a person's age
LIMIT = re.compile(r"வரம்பு|(?<![\u0B80-\u0BFF])வரை(?![\u0B80-\u0BFF])|நிரம்ப|மேற்பட்ட|மேல்பட்ட|உட்பட்ட|கீழ்|குறைவான|அதிகமான|தகுதி|விண்ணப்ப|பூர்த்தி|முதல்\s*\d|வயதுக்கு|வயதினர|வயதில்|வயதை"
                   # owner 31 Dec (Coimbatore RN-1715, the help for Tamil scholars: '58 வயது நிறைவடைந்திருக்க வேண்டும்' lost its 58)
                   r"|\d\s?வயது(?:</b>)?\s+(?:நிறைவ|நிறைந்த|கடந்த(?:வர|ோர|ிரு)|ஆன(?:வர|ோர)|ஆகியிரு|அடைந்த|எட்டிய)")


# English letters as a Tamil news reader says them (the voice model drops Latin letters completely: "TNPSC" was silent)
LATIN = {"A": "ஏ", "B": "பி", "C": "சி", "D": "டி", "E": "இ", "F": "எஃப்", "G": "ஜி", "H": "ஹெச்", "I": "ஐ", "J": "ஜே", "K": "கே", "L": "எல்", "M": "எம்",
         "N": "என்", "O": "ஓ", "P": "பி", "Q": "க்யூ", "R": "ஆர்", "S": "எஸ்", "T": "டி", "U": "யு", "V": "வி", "W": "டபிள்யூ", "X": "எக்ஸ்", "Y": "ஒய்", "Z": "இசட்"}


# owner 13 Dec (replaces 19 Nov's letter-by-letter reading): a party short name is said as ONE word, as people say it ("திமுக", not
# "தி மு க"), and shown in ONE undotted form everywhere (screen, headline, caption): parties() below. The letters list finds the dotted
# spellings (தி.மு.க., அ.இ.அ.தி.மு.க.). Longest first.
PARTIES = [("அமமுக", "அ ம மு க"), ("அதிமுக", "அ தி மு க"), ("தேமுதிக", "தே மு தி க"), ("மதிமுக", "ம தி மு க"), ("திமுக", "தி மு க"),
           ("தவெக", "த வெ க"), ("தவாக", "த வா க"), ("பாஜக", "பா ஜ க"), ("பாமக", "பா ம க"), ("விசிக", "வி சி க"), ("நாதக", "நா த க"),
           # owner 27 Nov evening (political reels): more short forms the voice read as one word
           ("கொமதேக", "கொ ம தே க"), ("தமாகா", "த மா கா"), ("மநீம", "ம நீ ம"), ("மமக", "ம ம க"), ("இஜக", "இ ஜ க"),
           ("அஇஅதிமுக", "அ இ அ தி மு க"), ("இபிஎஸ்", "இ பி எஸ்"), ("ஓபிஎஸ்", "ஓ பி எஸ்"), ("டிடிவி", "டி டி வி"),
           ("சிபிஎம்", "சி பி எம்"), ("சிபிஐ", "சி பி ஐ"), ("எஸ்டிபிஐ", "எஸ் டி பி ஐ")]
PARTIES.sort(key=lambda x: -len(x[0]))      # longest first (அஇஅதிமுக before அதிமுக, எஸ்டிபிஐ before சிபிஐ)


# English-letter short names people DO say letter by letter (இ பி எஸ், சி பி எம்) - never joined into one word
LETTER_ABBR = [("எஸ்டிபிஐ", "எஸ் டி பி ஐ"), ("இபிஎஸ்", "இ பி எஸ்"), ("ஓபிஎஸ்", "ஓ பி எஸ்"), ("டிடிவி", "டி டி வி"),
               ("சிபிஎம்", "சி பி எம்"), ("சிபிஐ", "சி பி ஐ")]
_LETTER_WORDS = {w for w, _ in LETTER_ABBR}
PARTY_WORDS = sorted({w for w, _ in PARTIES if w not in _LETTER_WORDS}, key=len, reverse=True)
_TA = "\u0B80-\u0BFF"
_END_DOT = r"(?:\s?\.,?(?=\s*\S))?"      # Dinamalar's ".," after an abbreviation is one mark      # the abbreviation's last dot - kept when it ends the text (a full stop)


def parties(text, short=False):
    """owner 13 Dec: party names in ONE undotted form - தி.மு.க. / தி மு க -> திமுக, அ.இ.அ.தி.மு.க. -> அதிமுக, பா.ஜ.க. / பா.ஜ. -> பாஜக;
    மா.கம்யூ. -> மார்க்சிஸ்ட் கம்யூனிஸ்ட், இ.கம்யூ. -> இந்திய கம்யூனிஸ்ட் (short=True, for short screen lines: சிபிஎம் / சிபிஐ).
    Person initials (மு.க. ஸ்டாலின்) are not touched. 'தி.மு.க.,வினர்' -> 'திமுகவினர்'."""
    if not text:
        return text
    text = old_print(text)
    text = re.sub(r"(?<![" + _TA + r"])அஇஅதிமுக", "அதிமுக", text)
    for word, letters in [("அதிமுக", "அ இ அ தி மு க")] + [x for x in PARTIES if x[0] not in _LETTER_WORDS and x[0] != "அஇஅதிமுக"]:
        parts = letters.split()
        pat = r"(?<![" + _TA + r".])" + r"\s?\.\s?".join(parts) + _END_DOT + r"(?![" + _TA + r"])"
        text = re.sub(pat, word, text)
        spaced = r"(?<![" + _TA + r".])" + r" ".join(parts) + r"(?![" + _TA + r"])"      # 'தி மு க' (spaced letters)
        text = re.sub(spaced, word, text)
    text = re.sub(r"(?<![" + _TA + r".])பா\s?\.\s?ஜ" + _END_DOT + r"(?!\s?\.?\s?க)(?![" + _TA + r"])", "பாஜக", text)      # Dinamalar's பா.ஜ.
    cpm, cpi = ("சிபிஎம்", "சிபிஐ") if short else ("மார்க்சிஸ்ட் கம்யூனிஸ்ட்", "இந்திய கம்யூனிஸ்ட்")
    text = re.sub(r"(?<![" + _TA + r".])(?:மா\s?\.?\s?|மார்க்சிஸ்ட்\s)கம்யூ" + _END_DOT + r"(?![" + _TA + r"])", cpm, text)
    text = re.sub(r"(?<![" + _TA + r".])இ\s?\.?\s?கம்யூ" + _END_DOT + r"(?![" + _TA + r"])", cpi, text)
    text = re.sub(r"(?<![" + _TA + r".])கம்யூ" + _END_DOT + r"(?![" + _TA + r"])", "கம்யூனிஸ்ட்", text)
    for w in PARTY_WORDS + ["சிபிஎம்", "சிபிஐ"]:      # 'திமுக,வினர்' (the paper's comma after the dot) -> 'திமுகவினர்'
        text = re.sub(re.escape(w) + r"\s?,(?=[" + _TA + r"])", w, text)
    return text

# owner 14 Dec (Coimbatore RN-1168: 'எஸ்.ஐ.எச்.எஸ் காலனி' was read 'காவல் உதவி ஆய்வாளர்எச்.எஸ் காலனி'): a role abbreviation is said as the
# role only when it stands alone. Inside a longer name - another initial right after it with no space (எஸ்.ஐ.எச்.எஸ்), an initial right
# before it (ஏ.எஸ்.பி), or a place word after it (காலனி / நகர் / சாலை / தெரு / பள்ளி ...) - it is left to be read letter by letter.
_L1 = r"[அ-ஹ](?:[\u0bbe-\u0bcc](?:[அ-ஹ]\u0bcd)?|[அ-ஹ]\u0bcd|\u0bcd)?"      # owner 14 Dec: ஹெச் (vowel sign + pulli consonant) is one letter too
_NAME_AFTER = re.compile(r"^(?:\.?" + _L1 + r"\s?\.)|^[\s.,]*(?:" + _L1 + r"\s?\.\s?){0,4}(?:காலனி|நகர|சாலை|ரோடு|தெரு|வீதி|பள்ளி|கல்லூரி|"
                         r"மருத்துவமனை|குடியிருப்பு|லே\s?அவுட்|லேஅவுட்|மில்|பேக்டரி|நிறுவன)")
_NAME_BEFORE = re.compile(r"(?:^|[^\u0B80-\u0BFF])" + _L1 + r"\.$")
_UNITS = {"மில்லிமீட்டர்", " மில்லிமீட்டர்", "சென்டிமீட்டர்", "கிலோகிராம்", "சதுர அடி", "எண் ", "கிலோமீட்டர்", "அக்டோபர்", "நீட்", "டாஸ்மாக்",
          "கோவிட்"}


# owner 14 Dec (Coimbatore: 'மாநிலத் தலைவர் டி.எஸ். பிரபுராஜா' became 'மாநிலத் தலைவர் காவல் துணை கண்காணிப்பாளர் பிரபுராஜா'): the initials right after
# the title of an organisation's office-bearer are a person's name, never a police rank
_TITLE_BEFORE = re.compile(r"(?:தலைவர்|தலைவா்|செயலாளர்|செயலர்|பொருளாளர்|நிர்வாகி|ஒருங்கிணைப்பாளர்|அமைப்பாளர்|நிறுவனர்|தலைவி)\s*$")


def _sub_role(pat, full, text):
    if full in _UNITS:
        return re.sub(pat, full, text)

    def one(m):
        after = text[m.end():m.end() + 40]
        if _TITLE_BEFORE.search(text[max(0, m.start() - 20):m.start()]):
            return m.group(0)
        if _NAME_AFTER.search(after) or _NAME_BEFORE.search(text[max(0, m.start() - 6):m.start()]):
            return m.group(0)
        glued = re.match(r"\.?([\u0B80-\u0BFF]+)", after)      # Salem RN-692 'எஸ்.பி.வேலுமணி' (a person's initials) was read 'காவல் கண்காணிப்பாளர்வேலுமணி'
        if glued and m.group(0).rstrip(" ,")[-1:] in ".\u0bcd\u0bbf\u0bc8\u0bcb" and not _SUFFIX.match(glued.group(1)):
            return m.group(0)
        return full
    return re.sub(pat, one, text)


# a case ending written right after an abbreviation ('எஸ்.ஐ.க்கு', 'எம்.எல்.ஏ.வும்') - anything else glued to it is a name
_SUFFIX = re.compile(r"^(?:க்கு|கு|வுக்கு|யுக்கு|வும்|யும்|உம்|க்கள்|கள்|க்களும்|க்களுக்கு|களும்|களுக்கு|யிடம்|இடம்|விடம்|வின்|யின்|இன்|வை|யை|ஐ|வால்|யால்|"
                     r"ஆல்|வாக|யாக|ஆக|வாகவும்|ஆகவும்|வோ|யோ|தான்|வுடன்|யுடன்|உடன்|வாகப்|ஆகப்)$")
_PLURAL_FIX = ("காவல் உதவி ஆய்வாளர்", "சிறப்பு உதவி ஆய்வாளர்", "காவல் கண்காணிப்பாளர்", "காவல் துணை கண்காணிப்பாளர்", "சட்டமன்ற உறுப்பினர்",
               "நாடாளுமன்ற உறுப்பினர்", "கிராம நிர்வாக அலுவலர்", "வருவாய் ஆய்வாளர்", "வருவாய் கோட்டாட்சியர்", "வட்டார வளர்ச்சி அலுவலர்",
               "மாவட்ட வருவாய் அலுவலர்", "கூடுதல் காவல் கண்காணிப்பாளர்")


def _role_endings(text):
    """'ஏ.டி.எஸ்.பி.க்கள்' became 'கூடுதல் காவல் கண்காணிப்பாளர்க்கள்' (Namakkal RN-1146): the Tamil ending of the role word"""
    for r in _PLURAL_FIX:
        text = text.replace(r + "க்கள்", r + "கள்").replace(r + "க்கு", r[:-1] + "ுக்கு").replace(r + "கு", r[:-1] + "ுக்கு")
    return text


def _glue(letters, end):
    """the spoken letters + the case ending written after them, as one unit (இ பி எஸ் + க்கு -> 'இ பி எஸ்க்கு'; எஸ் + ை -> 'எஸை')"""
    if not end:
        return letters + " "
    return letters[:-1] + end if end[0] in _SIGNS else letters + end


def spoken(text):
    text = full_places(text)
    for pat, full in ROLES:
        text = _sub_role(pat, full, text)
    text = _role_endings(text)
    text = parties(text)      # owner 13 Dec: திமுக / அதிமுக / தவெக / பாஜக said as ONE word (was 'தி மு க'); மா.கம்யூ. -> full name
    for short, letters in LETTER_ABBR:      # English-letter short names: இபிஎஸ் -> இ பி எஸ் (as people say them)
        # owner 14 Dec: 'இபிஎஸ்க்கு' -> 'இ பி எஸ்க்கு' (the ending stays one unit with the last letter, never 'இ பி எஸ் க்கு')
        text = re.sub(r"(?<![\u0B80-\u0BFF])" + short + r"(க்கு|க்கும்|க்கே|ின்|ிடம்|ுடன்|ை|ும்|ால்|ில்)?",
                      lambda m, l=letters: _glue(l, m.group(1)), text)
        text = text.replace(letters + "  ", letters + " ")
    text = re.sub(r"(?<=[\u0B80-\u0BFF]) (?=[,.;:!?])", "", text)
    # 19 Nov: 'L&T' was read 'T' (the voice drops '&' and single English letters); '4 X 400 மீட்டர்' lost its X
    text = re.sub(r"(?<![A-Za-z])([A-Z])\s?&\s?([A-Z])(?![A-Za-z])", lambda m: f"{LATIN[m.group(1)]} அண்ட் {LATIN[m.group(2)]}", text)
    text = re.sub(r"(?<=\d)\s?[xX×]\s?(?=\d)", " இன்டு ", text)
    # any other abbreviation is read letter by letter: TNPSC -> டி என் பி எஸ் சி, ஐ.பி.எஸ். -> ஐ பி எஸ், தி.மு.க. -> தி மு க
    text = re.sub(r"(?<![A-Za-z])[A-Z]{2,7}(?![A-Za-z])", lambda m: " ".join(LATIN[c] for c in m.group()), text)
    L = r"[அ-ஹ](?:[\u0bbe-\u0bcc](?:[அ-ஹ]\u0bcd)?|[அ-ஹ]\u0bcd|\u0bcd)?"      # one spoken letter: ஐ, பி, எஸ், எம், தி, க, ஹெச்
    # 19 Nov: two-letter initials too (ஆர்.வி. ஜெயக்குமார், கே.கே. நகர் were read with a stop after every letter)
    # owner 14 Dec: a case ending right after the dotted letters (இ.பி.எஸ்.க்கு) is NOT one more initial - it stays glued to the last letter
    text = re.sub(r"(?<![அ-ஹ\u0bbe-\u0bcd])((?:" + L + r"\s?\.\s?){1,}(?!க்கு|க்கும்|க்கே|க்குள்)" + L + r")\.?",
                  lambda m: " ".join(x.strip() for x in m.group(1).split(".") if x.strip()), text)
    for a, b in (("ர்வும்", "ரும்"), ("ர்வின்", "ரின்"), ("ர்வுக்கு", "ருக்கு")):      # the ending that followed the abbreviation (ஆர்.டி.ஓ.,வும்)
        text = text.replace(a, b)
    return text


# ---- owner 2 Nov: SCREEN text shows the English abbreviations people know (MLA, LPG, DSP ...); the VOICE is not changed.
# Tamil spells D and T the same (டி) and B and P the same (பி): a word is shown in English ONLY when one of its readings is a known
# abbreviation below - an unknown one stays in Tamil (a wrong English abbreviation is worse than the Tamil spelling).
KNOWN_ABBR = {
    "MLA", "MP", "DSP", "ADSP", "SP", "ASP", "DIG", "IG", "DGP", "VAO", "RDO", "BDO", "DRO", "RTO", "IAS", "IPS", "CBI", "CBCID",
    "NIA", "TNPSC", "TNEB", "EB", "TNSTC", "LPG", "CNG", "GST", "CCTV", "ATM", "IT", "AC", "TV", "AI", "GH", "ICU", "MBBS", "MD",
    "PG", "UG", "SSLC", "ITI", "IIT", "NSS", "NCC", "LIC", "SBI", "UPI", "OTP", "KYC", "EMI", "SIM", "PDF", "USB", "PWD", "NH", "CEO",
    "DMK", "ADMK", "BJP", "PMK", "AIADMK", "TVK", "SIPCOT", "SIDCO", "TIDEL", "COVID", "HIV", "DNA", "CM", "PM", "RTI", "FIR", "ESI", "PF",
}
_LETTER_OPTS = {}
for _k, _v in LATIN.items():
    _LETTER_OPTS.setdefault(_v, []).append(_k)
_LETTER_OPTS.update({"எச்": ["H"], "எப்": ["F"], "ஜெட்": ["Z"]})
LETTER = {k: v[0] for k, v in _LETTER_OPTS.items()}      # a Tamil letter name (used to find runs of spoken letters)
_LET = "|".join(sorted(map(re.escape, _LETTER_OPTS), key=len, reverse=True))
DISPLAY_ROLES = [      # the voice says the role in Tamil (spoken() above); the screen shows the abbreviation - longest first
    ("கூடுதல் காவல் கண்காணிப்பாளர்", "ADSP"), ("காவல் துணை கண்காணிப்பாளர்", "DSP"), ("காவல் கண்காணிப்பாளர்", "SP"),
    ("சிறப்பு உதவி ஆய்வாளர்", "எஸ்எஸ்ஐ"), ("காவல் உதவி ஆய்வாளர்", "எஸ்ஐ"), ("சட்டமன்ற உறுப்பினர்", "MLA"), ("நாடாளுமன்ற உறுப்பினர்", "MP"),
    ("கிராம நிர்வாக அலுவலர்", "VAO"), ("வருவாய் கோட்டாட்சியர்", "RDO"), ("வட்டார வளர்ச்சி அலுவலர்", "BDO"), ("மாவட்ட வருவாய் அலுவலர்", "DRO"),
]


# owner 2 Nov: an abbreviation that is also a Tamil word is shown in English only when the next / previous word shows the meaning
# ('ஏசி பஸ்' = AC bus; 'ஏசி பேசினார்' = scolded - stays Tamil)
CONTEXT = {"AC": ("பஸ்", "பேருந்து", "அறை", "வசதி", "இயந்திர", "மெஷின்", "ரயில்", "பெட்டி", "மெக்கானிக்", "கடை", "பழுது", "ஓட்டல்", "தியேட்டர்", "திரையரங்க", "காற்று")}


def _context_ok(en, prev, nxt):
    words = CONTEXT.get(en)
    return not words or any(w and any(w.startswith(c) for c in words) for w in (prev, nxt))


def _readings(parts):
    out = [""]
    for p in parts:
        out = [o + x for o in out for x in _LETTER_OPTS[p]]
        if len(out) > 64:
            return []
    return out


def _known(parts):
    """the known abbreviation these Tamil letter names spell ('டி','எஸ்','பி' -> 'DSP'), else ''"""
    if len(parts) < 2 or not all(p in _LETTER_OPTS for p in parts):
        return ""
    return next((r for r in _readings(parts) if r in KNOWN_ABBR), "")


def _split_letters(tok):
    out, i = [], 0
    while i < len(tok):
        m = re.match(_LET, tok[i:])
        if not m:
            return []
        out.append(m.group(0))
        i += len(m.group(0))
    return out


def _abbr_token(tok, prev="", nxt=""):
    """one screen word: 'எல்பிஜி' / 'டி.எஸ்.பி.' / 'எம்எல்ஏ-வின்' -> 'LPG' / 'DSP' / 'MLA-வின்' (else unchanged)"""
    m = re.match(r"^([\u0B80-\u0BFF.]+?)(-[\u0B80-\u0BFF]+)?([,.!?:;]*)$", tok)
    if not m:
        return tok
    core, suf, punct = m.group(1), m.group(2) or "", m.group(3)
    dotted = "." in core or punct.startswith(".")
    parts = [p for p in core.split(".") if p] if "." in core else _split_letters(core)
    en = _known(parts)
    if en and not _context_ok(en, prev, nxt):
        return tok
    if en and dotted and punct.startswith(".") and len(parts) >= 2 and "." in core:
        punct = punct[1:]      # 'டி.எஸ்.பி.' -> 'DSP' (the last dot belongs to the abbreviation)
    return (en + suf + punct) if en else tok


def latin_abbr(text):
    """screen text (headline, fact cards, summary): Tamil-spelled English abbreviations -> English letters"""
    if not text:
        return text
    # owner 23 Dec: no "SI" in English letters on screen (viewers saw "SI சாந்தகுமார்") - the Tamil form, as the papers write it
    text = re.sub(r"(?<![A-Za-z])SSI(?![A-Za-z])", "எஸ்எஸ்ஐ", text)
    text = re.sub(r"(?<![A-Za-z])SI(?![A-Za-z])", "எஸ்ஐ", text)
    for ta, en in DISPLAY_ROLES:
        text = re.sub(re.escape(ta) + r"(?=$|[\s,.!?:;])", en, text)
    toks = text.split(" ")
    out, run = [], []
    def flush():
        en = _known(run) if len(run) >= 2 else ""
        out.extend([en] if en else run)
        run.clear()
    for k, t in enumerate(toks):
        if t in _LETTER_OPTS:
            run.append(t)
            continue
        flush()
        out.append(_abbr_token(t, toks[k - 1] if k else "", toks[k + 1] if k + 1 < len(toks) else ""))
    flush()
    return " ".join(out)


def latin_abbr_words(words):
    """timed subtitle words [(word, start, end)]: spoken letters ('எல்', 'பி', 'ஜி') shown as one word 'LPG' over the same time,
    the voice's role words shown as the abbreviation, other words through _abbr_token"""
    out, i = [], 0
    strip = lambda w: w.rstrip(",.!?:;")
    while i < len(words):
        hit = None
        for ta, en in DISPLAY_ROLES:
            n = len(ta.split())
            seg = [w[0] for w in words[i:i + n]]
            if len(seg) == n and strip(" ".join(seg)) == ta:
                hit = (en + seg[-1][len(strip(seg[-1])):], n)
                break
        if hit:
            out.append((hit[0], words[i][1], words[i + hit[1] - 1][2]))
            i += hit[1]
            continue
        j = i
        while j < len(words) and strip(words[j][0]) in _LETTER_OPTS:
            j += 1
            if words[j - 1][0] != strip(words[j - 1][0]):
                break
        en = _known([strip(w[0]) for w in words[i:j]]) if j - i >= 2 else ""
        if en:
            last = words[j - 1][0]
            out.append((en + last[len(strip(last)):], words[i][1], words[j - 1][2]))
            i = j
            continue
        out.append((_abbr_token(words[i][0], words[i - 1][0] if i else "", words[i + 1][0] if i + 1 < len(words) else ""), words[i][1], words[i][2]))
        i += 1
    return out

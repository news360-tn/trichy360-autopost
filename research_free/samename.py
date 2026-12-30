"""owner 29 Dec: a town whose name exists in two districts. The headline check (allnews.has_place) passed the news of the OTHER one as ours:
'நரசிங்கபுரத்தில் மருந்துக் கடையில் ...' was Tiruvallur's Narasingapuram on Salem 360 (RN-1112), 'கடலூர் புதுச்சத்திரம் ... படகு' was
Cuddalore's Puduchatram on Rasipuram 360 (RN-1553). The article itself says it: another district's name stands right before the town
('திருவள்ளூர் அருகே நரசிங்கபுரம்', 'கடலூர் மாவட்டம் புதுச்சத்திரம்') and our own district is named nowhere in the headline and the first lines.
A list of towns with commas ('சென்னை, போத்தனூர், மதுரை') is no proof, and a headline with a second town of ours stays ours.
No AI, no network. The same file in every repository. Never raises: a fault here lets the news through as before."""
import re

DISTRICTS = {
    "chennai": ["சென்னை"], "thiruvallur": ["திருவள்ளூர்", "திருவள்ளுர்"], "kancheepuram": ["காஞ்சிபுரம்"], "chengalpattu": ["செங்கல்பட்டு"],
    "vellore": ["வேலூர்"], "ranipet": ["ராணிப்பேட்டை"], "tirupattur": ["திருப்பத்தூர்"], "krishnagiri": ["கிருஷ்ணகிரி"],
    "dharmapuri": ["தர்மபுரி", "தருமபுரி"], "tiruvannamalai": ["திருவண்ணாமலை"], "villupuram": ["விழுப்புரம்"], "kallakurichi": ["கள்ளக்குறிச்சி"],
    "cuddalore": ["கடலூர்"], "salem": ["சேலம்"], "namakkal": ["நாமக்கல்"], "erode": ["ஈரோடு"], "nilgiris": ["நீலகிரி"],
    "coimbatore": ["கோவை", "கோயம்புத்தூர்"], "tirupur": ["திருப்பூர்"], "karur": ["கரூர்"], "trichy": ["திருச்சி", "திருச்சிராப்பள்ளி"],
    "perambalur": ["பெரம்பலூர்"], "ariyalur": ["அரியலூர்"], "thanjavur": ["தஞ்சாவூர்", "தஞ்சை"], "nagapattinam": ["நாகப்பட்டினம்", "நாகை"],
    "mayiladuthurai": ["மயிலாடுதுறை"], "tiruvarur": ["திருவாரூர்"], "pudukkottai": ["புதுக்கோட்டை"], "dindigul": ["திண்டுக்கல்"],
    "madurai": ["மதுரை"], "theni": ["தேனி"], "sivaganga": ["சிவகங்கை"], "ramanathapuram": ["ராமநாதபுரம்"], "virudhunagar": ["விருதுநகர்"],
    "tenkasi": ["தென்காசி"], "tirunelveli": ["திருநெல்வேலி", "நெல்லை"], "thoothukudi": ["தூத்துக்குடி"], "kanyakumari": ["கன்னியாகுமரி", "குமரி"],
    "puducherry": ["புதுச்சேரி"]}
ALIAS = {"tiruppur": "tirupur", "tiruchi": "trichy", "tiruchirappalli": "trichy", "kovai": "coimbatore"}
# districts that touch ours: 'ஈரோடு அருகே பள்ளிப்பாளையம்' is Namakkal news, so 'near' is no proof there - only 'X மாவட்டம்' is
NEAR = {"namakkal": {"salem", "erode", "karur", "trichy", "perambalur", "dharmapuri"}, "salem": {"namakkal", "erode", "dharmapuri", "krishnagiri", "kallakurichi", "perambalur", "trichy"},
        "erode": {"namakkal", "salem", "karur", "tirupur", "coimbatore", "nilgiris", "dharmapuri"}, "karur": {"namakkal", "erode", "tirupur", "dindigul", "trichy"},
        "trichy": {"karur", "namakkal", "salem", "perambalur", "ariyalur", "thanjavur", "pudukkottai", "dindigul", "sivaganga"},
        "tirupur": {"coimbatore", "erode", "karur", "dindigul"}, "coimbatore": {"tirupur", "erode", "nilgiris"}}


# owner 30 Dec: a town, village or hill of ours whose name another place has too, and the words of the news that say it is the other one:
# Coonoor's Kota village கொல்லிமலை on Namakkal 360 (RN-1599), Kerala's சிவகிரி on Erode 360 (RN-1164), the Chennai seat கொளத்தூர் on Salem 360 (RN-1182)
DOUBLE = {"கொல்லிமலை": r"கோத்தர்|குன்னூர்\s+கொல்லிமலை",
          "சிவகிரி": r"வர்கலா|நாராயண\s*குரு|சிவகிரி\s+(?:மடம்|மடத்த|புனித)|வாசுதேவநல்லூர்|புளியங்குடி|தென்காசி",
          "கொளத்தூர்": r"இடைத்\s*தேர்தல்|ஸ்டாலின்|கொளத்தூர்\s+(?:சட்டமன்ற\s*|சட்டப்பேரவை\s*)?(?:தொகுதி|எம்எல்ஏ|எம்\.எல்\.ஏ)|சென்னை\s+கொளத்தூர்|வில்லிவாக்கம்|பெரம்பூர்",
          "ஆத்தூர்": r"அச்சிறுபாக்கம்|அச்சரப்பாக்கம்|அச்சரபாக்கம்|ஐ\.?\s*பெரியசாமி|ஆறுமுகநேரி|திருச்செந்தூர்"}
OUTSIDE = ("கேரளா", "கேரளம்", "கேரள மாநிலம்", "கர்நாடகா", "கர்நாடகம்", "கர்நாடக மாநிலம்", "ஆந்திரா", "ஆந்திர மாநிலம்", "ஆந்திரப் பிரதேசம்", "தெலங்கானா", "இலங்கை")


def without_doubles(texts):
    """the texts of ONE news without a town name of ours that means the other place of that name (the texts together say which one it is)"""
    texts = [str(t or "").replace("ுா", "ூ") for t in texts]
    every = " . ".join(texts)
    for town, other in DOUBLE.items():
        if town[:-1] in every and re.search(other, every):
            texts = [re.sub(r"(?<![\u0b80-\u0bff])" + _stem(town) + r"[\u0b80-\u0bff]*", " ", t) for t in texts]
    return texts


def _stem(w):
    return w[:-2] if w.endswith("ம்") else (w[:-1] if w.endswith("\u0bcd") or w.endswith("\u0bc1") else w)


def own():
    import allnews
    for s in getattr(allnews, "DISTRICT_SLUGS", None) or ("namakkal",):
        s = ALIAS.get(str(s).lower(), str(s).lower())
        if s in DISTRICTS:
            return s
    return ""


def first_lines(body, n=3):
    """the story's first sentences without the page's own follow line"""
    t = re.sub(r"மேலும் செய்திகளுக்கு.*$", "", body or "", flags=re.S)
    return " ".join(re.split(r"(?<=[.!?])\s+", t.strip())[:n])


def elsewhere(headline, body="", me=None):
    """'' = ours (or not certain); else the reason: the town in the headline is the one of another district"""
    try:
        import allnews
        me = me or own()
        if not me or not headline:
            return ""
        text = f"{headline} . {first_lines(body)}"
        if any(re.search(r"(?<![\u0b80-\u0bff])" + _stem(w), text) for w in DISTRICTS[me]):
            return ""
        places = [p for p in allnews.places_in(headline) if len(p) >= 4 and p not in DISTRICTS[me]]
        if not places:
            return ""
        for d, names in DISTRICTS.items():
            if d == me:
                continue
            for w in names:
                link = r"\s+மாவட்ட(?:ம்|த்தில்|த்தின்)?,?\s+" if d in NEAR.get(me, ()) else r"(?:\s+மாவட்ட(?:ம்|த்தில்|த்தின்)?,?|\s+அருகே(?:\s+உள்ள)?|\s+அடுத்த|\s+அருகில்(?:\s+உள்ள)?)?\s+"
                for m in re.finditer(r"(?<![\u0b80-\u0bff])" + w + link, text):
                    if d == "vellore" and re.search(r"(?:பரமத்தி\s*|ப\.\s*)$", text[:m.start()]):      # பரமத்தி வேலூர் is a town of Namakkal district
                        continue
                    after = text[m.end():m.end() + 80]
                    hit = next((p for p in places if after.startswith(_stem(p))), None)
                    if hit and any(p not in hit and hit not in p for p in places):      # the headline names another town of ours too (a power cut list)
                        continue
                    if hit and not re.match(r"(?:(?!\.\s).){0,60}சேர்ந்த", after):      # 'கடலூர் மாவட்டம் ... சேர்ந்தவர்': where a person comes from
                        return f"another district's {hit} (the article says {w})"
        return place_elsewhere(headline, body, me=me)
    except Exception:
        return ""


# owner 30 Dec (Salem RN-1173, the paddy store at 'ஆத்தூர், செங்கல்பட்டு'; before it eight 'கொளத்தூர், சென்னை' stories): the other district need not
# stand right before the town
_OWN_LINES = re.compile(r"#\S+|மேலும் செய்திகளுக்கு[^\n]*|[^\n]*(?:360|த்ரீ சிக்ஸ்டி)[^\n]*")


def place_elsewhere(headline, body="", places=(), me=None):
    """'' = ours (or not certain); else the reason. Our own district is named nowhere, the headline names one town of ours, and a district that
    does not touch ours is named as its place: the story's place line puts them together ('ஆத்தூர், செங்கல்பட்டு'), or the first sentences say
    'செங்கல்பட்டு மாவட்டத்தில்' and name no second town of ours. 'places' = the story's place lines (slides_spec.loc, the caption's place)."""
    try:
        import allnews
        me = me or own()
        if not me or not headline:
            return ""
        locs = [str(p) for p in places if p]
        text = _OWN_LINES.sub(" ", " . ".join([str(headline), str(body or ""), *locs]))
        if any(re.search(r"(?<![\u0b80-\u0bff])" + _stem(w), text) for w in DISTRICTS[me]):
            return ""
        T = r"(?<![\u0b80-\u0bff])"
        ours = [p for p in allnews.places_in(headline) if len(p) >= 4 and p not in DISTRICTS[me] and re.search(T + _stem(p), headline)
                and not re.search(T + _stem(p) + r"[\u0b80-\u0bff]*\s+(?:அணை|பழனி)", headline)]      # Mettur dam's water, a leader's name
        if not ours:
            return ""
        far = [(w, d) for d, names in DISTRICTS.items() if d != me and d not in NEAR.get(me, ()) for w in names]
        for line in locs:      # owner 30 Dec: 'சிவகிரி, கேரளா'
            if any(re.sub(r"\s+", " ", x).strip(" .()") in OUTSIDE for x in line.split(",")[1:]):
                hit = next((p for p in ours if re.search(T + _stem(p), line)), None)
                if hit:
                    return f"another {hit} (the story's place is outside the state)"
        for line in locs:
            parts = [re.sub(r"^\W*(?:இடம்|location)\s*:\s*", "", x, flags=re.I).strip(" .()") for x in line.split(",")]
            for w, d in far:
                if any(re.fullmatch(w + r"(?:\s+மாவட்ட\S*)?", x) for x in parts[1:]):
                    hit = next((p for p in ours if any(x.startswith(_stem(p)) for x in parts)), None)
                    if hit:
                        return f"another district's {hit} (the story's place says {w})"
        every = [p for p in allnews.places_in(text) if len(p) >= 4]
        if any(p not in q and q not in p for p in every for q in every):
            return ""
        first = first_lines(str(body or ""))
        for w, d in far:
            for m in re.finditer(T + w + r"\s+மாவட்ட(?:ம்|த்தில்|த்தின்)(?![\u0b80-\u0bff])", first):
                if not re.match(r"(?:(?!\.\s).){0,60}சேர்ந்த", first[m.end():]):
                    return f"another district's {ours[0]} (the article says {w} district)"
        return ""
    except Exception:
        return ""

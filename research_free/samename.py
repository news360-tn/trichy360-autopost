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
        return ""
    except Exception:
        return ""

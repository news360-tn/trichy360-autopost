"""owner 11 Dec: MyEB (myeb.in/power-cut/<district>) lists the coming TNPDCL shutdowns early. It is a SIGNAL only - never posted from,
never shown as a source. When it lists a coming cut in one of OUR towns and no paper notice for that day is in the queue yet, the
power-cut job runs extra news searches for that town, and the day's power-cut report lists it.

MyEB files places under its own district labels (Komarapalayam under Erode, Udumalpet under Coimbatore), so a place is matched against
OUR English town list, never by MyEB's label. The site is read at most once per run (our page + the neighbours it mislabels into), and
any failure (site down, page changed) is silent: no signal, nothing else changes."""
import datetime
import html
import re

URL = "https://myeb.in/power-cut/{}"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
EVERY_MIN = 170      # at most one read of the site per ~3 hours (the hourly job reads it about 6 times a day)
MAX_SEARCHES = 3      # extra news searches per run

# page -> (MyEB pages read, {English place: Tamil place}) - towns of OUR district only
PAGES = {
    "namakkal": (("namakkal", "erode", "salem"), {
        "Namakkal": "நாமக்கல்", "Rasipuram": "ராசிபுரம்", "Tiruchengode": "திருச்செங்கோடு", "Tiruchengodu": "திருச்செங்கோடு",
        "Komarapalayam": "குமாரபாளையம்", "Kumarapalayam": "குமாரபாளையம்", "Pallipalayam": "பள்ளிபாளையம்",
        "Paramathi": "பரமத்தி வேலூர்", "Paramathi Velur": "பரமத்தி வேலூர்", "Mohanur": "மோகனூர்", "Sendamangalam": "சேந்தமங்கலம்",
        "Kolli Hills": "கொல்லிமலை", "Kollimalai": "கொல்லிமலை", "Vennandur": "வெண்ணந்தூர்", "Puduchatram": "புதுச்சத்திரம்",
        "Erumapatti": "எருமப்பட்டி", "Mallasamudram": "மல்லசமுத்திரம்", "Elachipalayam": "எலச்சிபாளையம்",
        "Namagiripettai": "நாமகிரிப்பேட்டை", "Pandamangalam": "பாண்டமங்கலம்", "Jedarpalayam": "ஜேடர்பாளையம்"}),
    "salem": (("salem", "namakkal"), {
        "Salem": "சேலம்", "Attur": "ஆத்தூர்", "Mettur": "மேட்டூர்", "Omalur": "ஓமலூர்", "Edappadi": "எடப்பாடி", "Edapadi": "எடப்பாடி",
        "Sankari": "சங்ககிரி", "Sankagiri": "சங்ககிரி", "Vazhapadi": "வாழப்பாடி", "Valapady": "வாழப்பாடி", "Yercaud": "ஏற்காடு",
        "Gangavalli": "கெங்கவல்லி", "Thalaivasal": "தலைவாசல்", "Pethanaickenpalayam": "பெத்தநாயக்கன்பாளையம்",
        "Ayothiapattinam": "அயோத்தியாப்பட்டணம்", "Kadayampatti": "காடையாம்பட்டி", "Magudanchavadi": "மகுடஞ்சாவடி",
        "Panamarathupatti": "பனமரத்துப்பட்டி", "Nangavalli": "நங்கவள்ளி", "Tharamangalam": "தாரமங்கலம்", "Taramangalam": "தாரமங்கலம்",
        "Jalakandapuram": "ஜலகண்டாபுரம்", "Konganapuram": "கொங்கணாபுரம்", "Suramangalam": "சூரமங்கலம்"}),
    "erode": (("erode", "tiruppur"), {
        "Erode": "ஈரோடு", "Bhavani": "பவானி", "Gobichettipalayam": "கோபிசெட்டிபாளையம்", "Gobi": "கோபி", "Sathyamangalam": "சத்தியமங்கலம்",
        "Perundurai": "பெருந்துறை", "Anthiyur": "அந்தியூர்", "Kodumudi": "கொடுமுடி", "Modakurichi": "மொடக்குறிச்சி",
        "Chennimalai": "சென்னிமலை", "Bhavanisagar": "பவானிசாகர்", "Nambiyur": "நம்பியூர்", "Talavadi": "தாளவாடி", "Thalavadi": "தாளவாடி",
        "Ammapettai": "அம்மாபேட்டை", "Chithode": "சித்தோடு", "Kanjikoil": "காஞ்சிக்கோவில்", "Sivagiri": "சிவகிரி"}),
    "tirupur": (("tiruppur", "coimbatore"), {
        "Tiruppur": "திருப்பூர்", "Tirupur": "திருப்பூர்", "Avinashi": "அவிநாசி", "Palladam": "பல்லடம்", "Udumalpet": "உடுமலைப்பேட்டை",
        "Udumalaipettai": "உடுமலைப்பேட்டை", "Udumalai": "உடுமலை", "Dharapuram": "தாராபுரம்", "Kangeyam": "காங்கேயம்", "Kangayam": "காங்கேயம்",
        "Vellakoil": "வெள்ளகோவில்", "Vellakovil": "வெள்ளகோவில்", "Madathukulam": "மடத்துக்குளம்", "Uthukuli": "ஊத்துக்குளி",
        "Uthukuli": "ஊத்துக்குளி", "Kunnathur": "குன்னத்தூர்", "Perumanallur": "பெருமாநல்லூர்", "Mulanur": "மூலனூர்",
        "Komaralingam": "கொமரலிங்கம்", "Pongalur": "பொங்கலூர்"}),
    "karur": (("karur", "trichy", "namakkal"), {
        "Karur": "கரூர்", "Kulithalai": "குளித்தலை", "Aravakurichi": "அரவக்குறிச்சி", "Krishnarayapuram": "கிருஷ்ணராயபுரம்",
        "Manmangalam": "மண்மங்கலம்", "Pugalur": "புகழூர்", "Thogamalai": "தோகைமலை", "Kadavur": "கடவூர்",
        "Velayuthampalayam": "வேலாயுதம்பாளையம்", "Pallapatti": "பள்ளபட்டி", "Thanthoni": "தாந்தோணி", "Mayanur": "மாயனூர்"}),
    "trichy": (("trichy", "karur"), {
        "Trichy": "திருச்சி", "Tiruchirappalli": "திருச்சி", "Tiruchi": "திருச்சி", "Srirangam": "ஸ்ரீரங்கம்",
        "Thiruverumbur": "திருவெறும்பூர்", "Tiruverumbur": "திருவெறும்பூர்", "Lalgudi": "லால்குடி", "Manapparai": "மணப்பாறை",
        "Musiri": "முசிறி", "Thuraiyur": "துறையூர்", "Manachanallur": "மண்ணச்சநல்லூர்", "Mannachanallur": "மண்ணச்சநல்லூர்",
        "Thottiyam": "தொட்டியம்", "Thathaiyangarpet": "தாத்தையங்கார்பேட்டை", "Samayapuram": "சமயபுரம்", "Marungapuri": "மருங்காபுரி",
        "Vaiyampatti": "வையம்பட்டி", "Uppiliapuram": "உப்பிலியபுரம்", "Ariyamangalam": "அரியமங்கலம்", "Woraiyur": "உறையூர்"}),
    "coimbatore": (("coimbatore", "tiruppur"), {
        "Coimbatore": "கோவை", "Kovai": "கோவை", "Pollachi": "பொள்ளாச்சி", "Mettupalayam": "மேட்டுப்பாளையம்", "Sulur": "சூலூர்",
        "Annur": "அன்னூர்", "Karamadai": "காரமடை", "Kinathukadavu": "கிணத்துக்கடவு", "Valparai": "வால்பாறை", "Madukkarai": "மதுக்கரை",
        "Thondamuthur": "தொண்டாமுத்தூர்", "Periyanaickenpalayam": "பெரியநாயக்கன்பாளையம்", "Peelamedu": "பீளமேடு",
        "Ganapathy": "கணபதி", "Singanallur": "சிங்காநல்லூர்", "Saravanampatti": "சரவணம்பட்டி", "Kuniyamuthur": "குனியமுத்தூர்",
        "Vadavalli": "வடவள்ளி", "Thudiyalur": "துடியலூர்", "Negamam": "நெகமம்", "Anaimalai": "ஆனைமலை", "Sundarapuram": "சுந்தராபுரம்"}),
}
SECTION_PAGE = {"நாமக்கல்": "namakkal", "சேலம்": "salem", "ஈரோடு": "erode", "திருப்பூர்": "tirupur", "கரூர்": "karur", "திருச்சி": "trichy",
                "கோவை": "coimbatore"}

HEAD = re.compile(r"Power\s+shutdown\s*(\d{1,2})-(\d{1,2})-(\d{4})\s*[·•|\-–:]?\s*([^<\n]{0,60})", re.I)
ITEM = re.compile(r"<li[^>]*>(.*?)</li>", re.S | re.I)
READ = [0]      # MyEB pages read in the last coming() call


def page_key():
    """this repo's page (from allnews.SECTION_NAMES - the same file runs on all 7 pages)"""
    try:
        import allnews
        return next((SECTION_PAGE[n] for n in allnews.SECTION_NAMES if n in SECTION_PAGE), "")
    except Exception:
        return ""


def _plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def parse(h):
    """-> [{"day": date, "time": "9 AM - 4 PM", "places": [("Place", "District label"), ...]}] from one MyEB page"""
    h = html.unescape(re.sub(r"<script.*?</script>|<style.*?</style>", " ", h or "", flags=re.S | re.I))
    heads = list(HEAD.finditer(h))
    out = []
    for i, m in enumerate(heads):
        try:
            day = datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            continue
        seg = h[m.end():heads[i + 1].start() if i + 1 < len(heads) else len(h)]
        places = []
        for li in ITEM.findall(seg):
            t = _plain(li)
            pm = re.fullmatch(r"(.+?)\s*\(([^()]+)\)", t)
            places.append((pm.group(1).strip(), pm.group(2).strip()) if pm else (t, ""))
        out.append({"day": day, "time": _plain(m.group(4)).strip(" ·•|-–:"), "places": [p for p in places if p[0]]})
    return out


def _key(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


def our_place(place, towns):
    """the Tamil name of OUR town a MyEB place is (the place itself, or it starts with the town name: 'Attur Town'), '' otherwise"""
    words = re.findall(r"[A-Za-z]+", place or "")
    for en, ta in sorted(towns.items(), key=lambda x: -len(x[0])):
        n = len(re.findall(r"[A-Za-z]+", en))
        if words and _key(" ".join(words[:n])) == _key(en):
            return ta
    return ""


def fetch(slug, get=None):
    """the page's HTML, '' on any failure (silent)"""
    try:
        if get is None:
            import requests
            from pathlib import Path as _Here      # noqa: E402
            from sys import path as _path      # noqa: E402
            _path.append(str(_Here(__file__).resolve().parent.parent / "poster"))
            import safeerr      # noqa: E402,F401 - errors without the token (public logs)
            get = lambda u: requests.get(u, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        r = get(URL.format(slug))
        return r.text if getattr(r, "status_code", 200) == 200 else ""
    except Exception:
        return ""


def coming(page, today, get=None):
    """the coming cuts (today .. today+3) in our towns: [{"day", "time", "ta", "en"}] - [] when the site cannot be read"""
    slugs, towns = PAGES.get(page, ((), {}))
    out, seen = [], set()
    READ[0] = 0
    for slug in slugs:
        h = fetch(slug, get)
        READ[0] += bool(h)
        for c in parse(h):
            if not (today <= c["day"] <= today + datetime.timedelta(days=3)):
                continue
            for en, _label in c["places"]:
                ta = our_place(en, towns)
                if ta and (c["day"], ta) not in seen:
                    seen.add((c["day"], ta))
                    out.append({"day": c["day"].isoformat(), "time": c["time"], "ta": ta, "en": en})
    return out


def run(st, now, covered, get=None, page=None):
    """once per run: read MyEB (unless read in the last EVERY_MIN minutes), keep the day's signals in st["signals_today"] (the report
    lists them) and return the extra news searches for coming cuts that no paper notice covers yet. Never raises."""
    try:
        page = page or page_key()
        today = now.date()
        if st.get("signals_day") != today.isoformat():
            st["signals_day"], st["signals_today"], st["myeb_cuts"] = today.isoformat(), [], []
        last = st.get("myeb_at") or ""
        if not last or (now - datetime.datetime.fromisoformat(last)).total_seconds() / 60 >= EVERY_MIN:
            st["myeb_at"] = now.isoformat()
            cuts = coming(page, today, get)
            st["myeb_last"] = (f"read {READ[0]} of {len(PAGES.get(page, ((), {}))[0])} pages, {len(cuts)} coming cuts in our towns" if READ[0]
                               else "site not readable now (no signal)")
            if cuts:
                old = {(c["day"], c["ta"]) for c in st.get("myeb_cuts", [])}
                st["myeb_cuts"] = st.get("myeb_cuts", []) + [c for c in cuts if (c["day"], c["ta"]) not in old]
        queries, lines = [], []
        for c in st.get("myeb_cuts", []):
            if c["day"] < today.isoformat():
                continue
            have = covered(c["ta"], c["day"])
            lines.append(f"{c['day']} {c['time']}: {c['ta']} ({c['en']}) - " + ("paper notice found" if have else "no paper notice yet"))
            if not have and len(queries) < MAX_SEARCHES:
                queries.append(f"{c['ta']} மின்தடை")
        st["signals_today"] = list(dict.fromkeys(lines))
        return list(dict.fromkeys(queries))
    except Exception:
        return []

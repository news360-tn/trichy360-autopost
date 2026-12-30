"""The look of a news poster (owner 30 Dec: "look like a news poster, colour theme based on the news content, not a fixed design, not a fixed colour").
It looks like a news channel or a front page: one real picture, big letters, the headline on brush strokes (owner 30 Dec: "use brush type, good for news look") in the
colours of the news. No tape, stickers, sun rays, round or tilted photos, no cartoon icons. Inside that news look the CONTENT of the news makes the design:
  theme_of()    what the news is about gives the colours (THEMES): a protest red, a closure black and yellow, a court dark steel and gold, farming deep green, rain
                storm blue, a temple maroon and gold, politics a neutral slate (never a party's colours) ...
  TONES         paper (white page), ink (black page), deep (page in the colour of the news)
  layout_of()   the KIND of news: number, event, notice, steps, voice, list, photo -> LAYOUTS: "page frame, headline style, how the points stand"
  kicker_of()   the section word over the headline, as in a newspaper
  designs()     the designs for THIS news - by kind, colours, amount of text, with or without a photo - without the ones the page used last;
                newsposter.render takes the first that fits
  one_page()    a simple news on one page with its points in two columns
The header (red name, yellow date, white source, yellow place) is the one of the reels. newsposter.py has the text rules and the switch; here is only the drawing."""
import html
import random
import re

# page key -> (name on the poster, Instagram name)
PAGES = {
    "namakkal": ("நாமக்கல்", "namakkal360.official"), "rasipuram": ("ராசிபுரம்", "rasipuram360.official"), "coimbatore": ("கோவை", "coimbatore360.official"),
    "erode": ("ஈரோடு", "erode360.official"), "karur": ("கரூர்", "karur360.official"), "salem": ("சேலம்", "salem360.official"),
    "tirupur": ("திருப்பூர்", "tiruppur360.official"), "trichy": ("திருச்சி", "trichy360.official"), "madurai": ("மதுரை", "madurai360.official"),
    "ranipet": ("ராணிப்பேட்டை", "ranipet360.official"), "kallakurichi": ("கள்ளக்குறிச்சி", "kallakurichi360.official"),
    "news360tn": ("நியூஸ்", "news360.tn"),      # owner 29 Dec: the statewide page (poster/statewide.py in the Trichy repository)
}
FOLLOW = {"news360tn": "தமிழ்நாடு செய்திகளுக்கு"}      # what the page gives; every other page: உள்ளூர் செய்திகளுக்கு
R, Y, K, W_ = "#C8102E", "#FFD233", "#14161A", "#FFFFFF"


# ---------------------------------------------------------------- the colours
def _rgb(c):
    return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def _mix(a, b, k):
    """colour a with the share k of colour b"""
    return "#" + "".join(f"{round(x + (y - x) * k):02x}" for x, y in zip(_rgb(a), _rgb(b)))


def _shade(c, k):
    return _mix("#000000", c, k)


def _lum(c):
    v = [x / 255 for x in _rgb(c)]
    v = [x / 12.92 if x <= .04 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(a, b):
    a, b = _lum(a), _lum(b)
    return (max(a, b) + .05) / (min(a, b) + .05)


# what the news is about: (main colour, bright colour beside it)
THEMES = {
    "alert": ("#C4101F", Y), "warn": ("#1A1B1F", "#FFC61C"), "court": ("#2D3440", "#E8B955"), "politics": ("#2F4159", "#F5C445"), "govt": ("#0B2F66", Y),
    "farm": ("#17552F", "#FFD23F"), "market": ("#124039", "#FFC83A"), "money": ("#0D4F42", "#FFD24A"), "heat": ("#8F330A", "#FFD04D"), "water": ("#0A4A74", Y),
    "rain": ("#173A66", "#A8DDFF"), "health": ("#0B5B60", "#FFD54A"), "school": ("#1B3F91", "#FFC93C"), "jobs": ("#10406F", "#FFCB47"), "temple": ("#7A1220", "#F8BE45"),
    "culture": ("#5C1A3A", "#FFC94D"), "transport": ("#1D3A52", "#FFC533"), "sports": ("#143F8F", "#FFCF3F"), "nature": ("#2B4627", "#F3D34A"), "power": ("#24272F", "#FFD400"),
    "city": ("#243B53", Y),
}
TONES = ("paper", "ink", "deep")
# the subject of the picture words (newsposter.scene_of) -> its colours
SUBJECT = {"weather": "rain", "water": "water", "farm": "farm", "hospital": "health", "jobs": "jobs", "school": "school", "money": "money", "temple": "temple", "govt": "govt", "event": "culture",
           "train": "transport", "bus": "transport", "plane": "transport", "sports": "sports", "road": "transport", "bridge": "transport", "city": "city"}
PARTY = r"தி\.?மு\.?க|பா\.?ஜ\.?க|காங்கிரஸ்|த\.?வெ\.?க|நா\.?த\.?க|பா\.?ம\.?க|தே\.?மு\.?தி\.?க|வி\.?சி\.?க|ம\.?தி\.?மு\.?க|த\.?மா\.?கா|கம்யூனிஸ்ட்|கட்சி|இடைத்தேர்தல்|தேர்தல்|கூட்டணி"
# what the headline says decides before its subject; first match wins
MOOD = (
    ("court", r"நீதிமன்ற|ஐகோர்ட்|ஹைகோர்ட்|உயர்நீதி|தீர்ப்பு|நீதிபதி|முறைகேடு|லஞ்ச|ஊழல்"),
    ("alert", r"போராட்ட|ஆர்ப்பாட்ட|மறியல்|முற்றுகை|தர்ணா|வேலை\s?நிறுத்த|உண்ணாவிரத|கண்டன|ஆக்கிரமிப்பு|அட்டகாச|அச்ச(?:ம்|த்த)|அபாய|பீதி|பரபரப்பு|சர்ச்சை|மோதல்|தவிப்ப|அவதி|சீர்கேடு|ஆபத்து"),
    ("politics", PARTY),
    ("warn", r"மூடல்|மூடப்ப|ரத்து|தடை(?!ய)|எச்சரிக்கை|நிறுத்த(?:ம்|ப்ப)|தற்காலிக|பற்றாக்குறை|நோட்டீஸ்|சீல்|காலக்கெடு|கெடு(?![\u0b80-\u0bff])"),
    ("heat", r"வறட்சி|வெயில்|வெப்ப|கருகு|கருகி"),
    ("market", r"^(?!.*(?:திருவிழா|ராட்டின)).*(?:விலை|ஏலம்|ஏலத்த|கொள்முதல்|வியாபார|வர்த்தக|ஏற்றுமதி|ஜவுளி)"),
    ("nature", r"யானை|சிறுத்தை|புலி(?!ய)|கரடி|பாம்பு|கடமான்|மான்கள்|மயில்|குரங்கு|வனத்துறை|வனப்பகுதி|மரக்கன்று|பறவை|வண்ணத்துப்பூச்சி|தெருநாய்"),
    ("power", r"மின்\s?(?:வாரிய|இணைப்பு|கட்டண|கம்ப|மாற்றி)|மின்சார|ஸ்மார்ட் மீட்டர்|தெருவிளக்கு"),
)
FIRST_TONE = {"alert": "ink", "warn": "ink", "politics": "ink", "rain": "deep", "heat": "deep", "market": "ink", "temple": "deep", "sports": "deep", "nature": "deep", "power": "ink", "culture": "deep"}


def themes_of(head, scene=""):
    """the colours that suit this news, the best first: what the headline says, then its subject"""
    out = [t for t, w in MOOD if re.search(w, head or "")][:2] + [SUBJECT.get(scene, "city")]
    return list(dict.fromkeys(out))


def colours(head, scene, n):
    """["theme-tone", ...] for this news, the best first"""
    ts = themes_of(head, scene)
    out = []
    for t in ts:
        first = FIRST_TONE.get(t, "paper")
        rest = [x for x in TONES if x != first]
        out += [f"{t}-{x}" for x in ([first] + rest[:: 1 if n % 2 else -1])]
    return out


def vars_of(sc):
    """the CSS colours of one theme in one tone"""
    t, tone = sc.split("-")
    m, a = THEMES[t]
    dark = _lum(m) < .035      # a nearly black theme: its headline on a black page stands on the bright colour
    v = dict(m=m, a=a, bk=m, kb=a, kt=K, sb=a, st=K, cd=W_, ct=K, hl=m, fb=m, ft=W_, fa=a, fk=K, g=m)
    if tone == "paper":
        v.update(pg=_mix(m, W_, .95), tx=K, hb=m, ht=W_, hh=a, pl=K, ph=m, hp=m, ln=_mix(m, W_, .72), rb=m, kb=m, kt=W_)
    elif tone == "ink":
        v.update(pg="#121317", tx=W_, hb=a if dark else m, ht=K if dark else W_, hh="#A80D1C" if dark else a, pl=W_, ph=a, hp=a, ln="#4a4d55", rb=a, cd="#25282f", ct=W_, hl=a, g=_mix(m, W_, .1) if dark else m)
        v.update(sb=W_ if dark else a)
    else:
        v.update(pg=_shade(m, .62), tx=W_, hb=a, ht=K, hh=m, pl=W_, ph=a, hp=a, ln=_mix(m, W_, .35), rb=a, sb=W_, fb=a, ft=K, fa=m, fk=W_)
    return v


def _style(sc):
    return "".join(f"--{k}:{x};" for k, x in vars_of(sc).items())


# ---------------------------------------------------------------- the section word
TEMPLE = r"(?<!வெள்ளக்)(?<!நாகர்)(?<!சங்கரன்)(?<!மன்னார்)(?<!காளையார்)கோ[யவ]ில(?!ூர|்பட்ட|்பாளைய|ாங்குள)"      # கோவில், கோவிலில், கோயிலுக்கு - not the towns திருக்கோவிலூர், வெள்ளக்கோவில்


def forms(words):
    """the word list with its case endings (owner 30 Dec: 'கோவிலில்' was no temple news): 'ரயில்' also finds 'ரயிலில்', 'பாலம்' finds 'பாலத்தில்'.
    A word that would find others that way (பால் - பாலியல், நீர் - நீரிழிவு, நெல் - நெல்லை) stays as it is"""
    w = re.sub(r"(?<![\u0b80-\u0bff])(?:கோயில்\|கோவில்)", lambda m: TEMPLE, words)
    w = re.sub("(?<![\u0b80-\u0bff])(பால்|நீர்|நெல்|பஸ்|எண்)(?=[|)]|$)", "\\1(?:)", w)      # (?:) = the end of the word is kept
    w = re.sub("(?<=[கசடதபறஙஞணநமனயரலவழளஜஷஸஹ])(?<!ம)்(?=[|)]|$)", "[\u0bbe-\u0bc1\u0bc6-\u0bcd]", w)      # never ூ: பொங்கலூர் is a town
    return re.sub("ம்(?=[|)]|$)", "(?:ம்|த்த|ங்க)", w)


SECTIONS = (
    ("நீதிமன்றம்", r"நீதிமன்ற|(?<![\u0b80-\u0bff])கோர்ட்|ஐகோர்ட்|ஹைகோர்ட்|உயர்நீதி|தீர்ப்பு|நீதிபதி"), ("வேலை நிறுத்தம்", r"வேலை\s?நிறுத்த"), ("போராட்டம்", r"போராட்ட|ஆர்ப்பாட்ட|மறியல்|முற்றுகை|தர்ணா|உண்ணாவிரத"),
    ("அரசியல்", PARTY), ("வேலைவாய்ப்பு", r"வேலை\s?வாய்ப்பு|பணியிட|காலிப்\s?பணி|ஆட்சேர்ப்பு"), ("ரயில் சேவை", r"ரயில்|ரெயில்"), ("விமான சேவை", r"விமான (?:நிலைய|சேவை)|விமானங்கள்"),
    ("வனம்", r"யானை|சிறுத்தை|புலி(?!ய)|கரடி|வனத்துறை|வனப்பகுதி|கடமான்"), ("வறட்சி", "வறட்சி"), ("போக்குவரத்து", r"வேகத்தடை|போக்குவரத்து|வாகன ஓட்டி|டோல்கேட்|சுங்கச்சாவடி"), ("வானிலை", r"மழை(?! ?இல்ல|க்கால|யின்றி| ?இன்றி|யில்லா| ?பொய்)|புயல்|வானிலை|வெயில்|வெப்ப"),
    ("அரசு அறிவிப்பு", r"நிலம் கொடுத்த|நில எடுப்பு|இழப்பீடு வழங்க ஆவண"), ("ஆன்மிகம்", r"கோயில்|கோவில்|பக்தர்|தரிசன|உற்சவ|கும்பாபிஷேக|தேரோட்ட|ஏகாதசி|அம்மன்|சுவாமி|பெருமாள்|தேவாலய|மசூதி|தர்கா|கிறிஸ்துமஸ்"),
    ("சந்தை நிலவரம்", r"^(?!.*(?:திருவிழா|ராட்டின)).*(?:விலை|ஏலம்|ஏலத்த|(?<!புதன்)சந்தை|மார்க்கெட்)"), ("விவசாயம்", r"விவசாய|நெல்|நெற்|பயிர்|வேளாண்|உழவ|சாகுபடி|கரும்பு|கால்நடை|பால் "),
    ("குடிநீர்", r"குடிநீர்|தண்ணீர்"), ("நீர்நிலை", r"அணை|வாய்க்கால்|ஏரி|குளம்|பாசன|காவிரி"), ("போக்குவரத்து", r"பேருந்து|பஸ்|போக்குவரத்து|சாலை|மேம்பால|பாலம்|டோல்கேட்|சுங்கச்சாவடி"),
    ("சுகாதாரம்", r"மருத்துவ|சுகாதார|நோய்|காய்ச்சல்|தடுப்பூசி|ரத்ததான"), ("விளையாட்டு", r"கபடி|கிரிக்கெட்|போட்டி|விளையாட்டு|சாம்பியன்|கால்பந்து|மாரத்தான்|பதக்க|செஸ்"),
    ("கல்வி", r"பள்ளி|கல்லூரி|மாணவ|கல்வி|தேர்வு|பல்கலை|ஆசிரிய"), ("மின்சாரம்", r"மின்\s?வாரிய|மின்\s?இணைப்பு|மின்\s?கட்டண|மின்சார"), ("தொழில்", r"ஜவுளி|ஏற்றுமதி|தொழிற்சாலை|தொழில்|முதலீட்ட|ஆலை"),
    ("அரசு திட்டம்", r"திட்ட(?!ி)|உதவித்\s?தொகை|மானிய|கடன்|நலத்திட்ட"), ("மக்கள் கோரிக்கை", r"கோரிக்கை|மனு(?![\u0b80-\u0bff])|வலியுறுத்த"),
    ("நிகழ்ச்சி", r"விழா|நிகழ்ச்சி|மாநாடு|கண்காட்சி|கொண்டாட்ட|பிறந்த"), ("நிர்வாகம்", r"ஆட்சியர்|கலெக்டர்|மாநகராட்சி|நகராட்சி|ஊராட்சி|ஆணையர்|அமைச்சர்|அரசு"),
)


_SECTIONS = [(k, re.compile(forms(w))) for k, w in SECTIONS]


def kicker_of(head, page=""):
    """the newspaper section of this news (owner 30 Dec: a wrong section only to avoid a word of the headline was worse than the word twice)"""
    return next((k for k, w in _SECTIONS if w.search(head or "")), "தமிழ்நாடு" if page == "news360tn" else "உள்ளூர் செய்தி")


# ---------------------------------------------------------------- the layouts
# kind: designs = (page frame, headline style, how the points stand). "strip" = one_page(), only for a news that fits on one page
#   lead  the picture, the headline in a box over its lower edge (as on the reels)     band  the picture, the headline in one band over the full width
#   front a newspaper page: headline, picture, text                                    head  a coloured block with the headline, the picture below it
#   full  the picture fills the page                                                   split the picture beside THE number of the news
#   type  no picture: only letters
# headline styles: brush every line on its own brush stroke, stroke only the key line on one, paint the whole headline on one wide torn stroke, box a straight box
LAYOUTS = {
    "photo": ("lead brush rule", "band paint card", "front stroke dot", "full brush glass", "head stroke card", "lead box fill", "strip"),
    "number": ("split paint rule", "band brush fill", "front stroke rule", "lead paint card", "full stroke glass", "head stroke dot", "strip"),
    "event": ("head stroke card", "lead brush rule", "full brush glass", "front stroke dot", "band paint fill", "strip"),
    "notice": ("band paint rule", "head stroke card", "lead brush fill", "full stroke glass", "front brush card", "strip"),
    "steps": ("head stroke num", "band paint num", "front stroke num", "lead brush num", "full brush glass", "strip"),
    "voice": ("front stroke rule", "lead paint dot", "full brush glass", "head stroke card", "band brush fill", "strip"),
    "list": ("front stroke grid", "band paint grid", "lead brush dot", "head stroke grid", "full stroke glass", "strip"),
}
NO_PHOTO = {"steps": ("type stroke num", "type brush num", "type stroke card"), "list": ("type stroke grid", "type brush dot", "type stroke card")}      # every other kind: _TYPE
_TYPE = ("type stroke rule", "type brush card", "type stroke fill", "type brush dot")
# how much text (letters of all points, number of points): a short news shows a big picture, a long one gets the designs that hold much text in a calm way
SHORT, LONG = (260, 4), (760, 10)
BIG_PICTURE, MUCH_TEXT = ("full", "strip", "lead", "band", "head", "type"), ("front", "split", "band", "head", "lead", "type")


def size_of(points):
    letters = sum(map(len, points))
    return "short" if letters <= SHORT[0] and len(points) <= SHORT[1] else "long" if letters > LONG[0] or len(points) > LONG[1] else "middle"


def designs(kind, scene, n, points, tall=False, simple=False, recent=(), photo=True, head="", number=False):
    """[(frame, headline style, points style, "theme-tone")] for this news, the best first. tall: there is an upright photo (a full-page picture needs one); photo=False:
    no picture suits the news; number: it has ONE number with a meaning (the split page needs it); simple: it may stand on one page;
    recent: the designs of the page's last posters ("lead box rule farm-ink"), the newest first"""
    size = size_of(points)
    ways = [d for d in LAYOUTS[kind] if (tall or not d.startswith("full")) and (simple or d != "strip") and (number or not d.startswith("split"))] if photo else list(NO_PHOTO.get(kind, _TYPE))
    ways = ways[n % len(ways):] + ways[:n % len(ways)]
    first = BIG_PICTURE if size == "short" else MUCH_TEXT if size == "long" else ()
    old = [str(r).rsplit(" ", 1) for r in recent if r]
    used, tints = [x[0] for x in old[:4]], [x[-1] for x in old[:3]]
    frames = [x.split()[0] for x in used[:2]]
    # THE number of a number news stands big beside the picture, unless the last poster was made so; the sort keeps the turn of the page inside a group
    ways.sort(key=lambda d: (d in used, d.split()[0] in frames, not (kind == "number" and d.startswith("split")), bool(first) and d.split()[0] not in first))
    out = []
    age = lambda x: tints.index(x) if x in tints else 9      # 0 = the last poster's colours      # noqa: E731
    for i, d in enumerate(ways):      # another tone than the last poster; of these the colours not seen for the longest time, the best for this news first
        c = min(colours(head, scene, n + i), key=lambda x: (bool(tints) and x.split("-")[-1] == tints[0].split("-")[-1], -age(x)))
        out.append((*(d.split() if d != "strip" else ("strip", "", "")), c))
    return out


HELPFUL = ("steps", "event", "notice")      # people send these to others: a share line on the last page
_LOSS = re.compile(r"கருகி|சேதம்|கவலை|வேதனை|ஆக்கிரமிப்பு|சரிவு|நஷ்ட")      # news of a loss: no share line
_NOTICE = re.compile(r"ரத்து|தடை|மாற்றம்|எச்சரிக்கை|நிறுத்த|பாதிப்பு|தட்டுப்பாடு|பற்றாக்குறை|மூடல்|மூடப்ப|அபாய|நெரிசல்|சேதம்|பீதி|உலா|ஆக்கிரமிப்பு|காய்ச்சல்|கருகி|சரிவு")
_STEPS = re.compile(r"விண்ணப்ப|வேலைவாய்ப்பு|வேலை வாய்ப்பு|பணியிட|ஆட்சேர்ப்பு|உதவித்தொகை|மானிய|பயிற்சி|முகாம்|தகுதி|பதிவு|சேர்க்கை|கடன்|காப்பீ")
_EVENT = re.compile(r"விழா|உற்சவ|தொடக்கம்|தொடங்கு|நிகழ்ச்சி|போட்டி|மாநாடு|கச்சேரி|கண்காட்சி|தேரோட்ட|கும்பாபிஷேக|பூஜை|தரிசன|சிறப்பு ரயில்|நேரம்|பந்தய|வழிபாடு|ஊர்வல|திறப்பு")
_VOICE = re.compile(r"கோரிக்கை|வலியுறுத்த|மனு(?![\u0b80-\u0bff])|புகார்|கண்டன|தீர்மான|போராட்ட|ஆர்ப்பாட்ட|உத்தரவு|அறிவுறுத்த|அறிவிப்பு|பேச்சு|எதிர்ப்பு")


def layout_of(head, points, scene="", badge="", facts=(), figures=()):
    h = head or ""
    if len(figures) >= 2:      # the numbers are the news
        return "number"
    if _NOTICE.search(h) and scene not in ("temple",):
        return "notice"
    if _STEPS.search(h):
        return "steps"
    if _EVENT.search(h) or scene in ("temple", "sports", "event"):
        return "event"
    if _VOICE.search(h):
        return "voice"
    if badge:
        return "number"
    if len(points) >= 5 and max(map(len, points)) <= 74:
        return "list"
    return "photo"


# ---------------------------------------------------------------- the drawing
_PIN = '<svg viewBox="0 0 24 24"><path fill="currentColor" d="M12 1.6c-4.3 0-7.6 3.3-7.6 7.5 0 5.4 7.6 13.3 7.6 13.3s7.6-7.9 7.6-13.3c0-4.2-3.3-7.5-7.6-7.5zm0 10.4a2.9 2.9 0 1 1 0-5.8 2.9 2.9 0 0 1 0 5.8z"/></svg>'

CSS = """@font-face{font-family:Anek;src:url(%s);font-weight:100 800;font-stretch:75%% 125%%}
*{box-sizing:border-box;margin:0;padding:0}body{background:#222}
.p{width:1080px;height:1440px;position:relative;overflow:hidden;font-family:Anek;font-weight:650;font-stretch:80%%;color:var(--tx);background:var(--pg);display:flex;flex-direction:column}
/* picture */
.ph{position:absolute;left:0;top:0;width:1080px;height:var(--hero);overflow:hidden;background:#222}.ph img.pic,.shot img.pic,.band img.pic{width:100%%;height:100%%;object-fit:cover;object-position:50%% var(--oy,38%%);display:block}
.ph::after{content:"";position:absolute;inset:0;background:linear-gradient(#000a,#0000 30%%)}.low.ph::after{background:linear-gradient(#000a,#0000 30%%,#0000 70%%,#0007)}
.ph.full{height:1440px}.ph.full::after{background:linear-gradient(#000a,#0000 18%%,#0000 30%%,#000b 50%%,#000e 72%%,#000)}
.shot{position:relative;flex:none;margin:20px 44px 0;overflow:hidden;background:#222}.shot.w{margin:0}.gap{flex:none}
/* header, as on the reels */
.top{position:absolute;z-index:5;left:44px;right:44px;top:36px;display:flex;justify-content:space-between;align-items:flex-start}.top.st{position:relative;left:auto;right:auto;top:auto;flex:none;padding:34px 44px 0}
.nm{display:inline-block;background:#C8102E;color:#fff;font-weight:800;font-size:46px;line-height:1.06;padding:12px 18px 3px;white-space:nowrap}.nm b{color:#FFD233}
.meta{display:flex;margin-top:7px;font-size:28px;line-height:1.15;font-weight:700}.meta span{background:#fff;color:#14161A;padding:9px 13px 2px;white-space:nowrap}.meta .d{background:#FFD233}
.pl{display:inline-flex;align-items:center;gap:7px;margin-top:7px;background:#FFD233;color:#14161A;font-size:28px;line-height:1.15;font-weight:700;padding:8px 13px 2px 9px;white-space:nowrap}.pl svg{width:26px;height:26px;margin-top:-6px;color:#C8102E;flex:none}
.li .meta .s{box-shadow:inset 0 0 0 2px #14161A}.li .meta .d,.li .pl{box-shadow:inset 0 0 0 2px #FFD233}
.lg{text-align:right;flex:none}.lg img{height:104px;width:104px;border-radius:50%%;display:inline-block}
.ai{position:absolute;z-index:3;right:0;bottom:0;font-size:22px;line-height:1.15;font-weight:600;background:#000a;color:#fff;padding:7px 12px 2px}.lg .ai{position:static;display:inline-block;margin-top:8px}
/* section word */
.kk{position:relative;z-index:3;flex:none;align-self:flex-start;display:inline-block;margin-left:44px;background:var(--kb);color:var(--kt);font-weight:800;font-size:34px;line-height:1.15;padding:10px 18px 2px;white-space:nowrap}.on .kk{background:var(--a);color:#14161A}
/* headline */
.hd{position:relative;z-index:3;flex:none}.hd .l{white-space:nowrap;display:block;width:max-content;font-weight:800;line-height:1.17}
.hd.box{margin:0 44px;background:var(--hb);border-left:18px solid var(--a);padding:26px 26px 8px}.hd.box .l{color:var(--ht)}.hd.box .l.y{color:var(--hh)}.deep .hd.box{border-left-color:var(--m)}
.hd .br{position:absolute;z-index:-1;color:var(--hb);overflow:visible}.hd .l{position:relative;z-index:0}
.hd.paint{z-index:2;padding:26px 44px 10px}.hd.paint+.sub.st{z-index:1}.hd.paint>.br{left:-12px;top:-22px;width:1104px;height:calc(100%% + 40px);z-index:0}.hd.paint .l{color:var(--ht)}.hd.paint .l.y{color:var(--hh)}.hd.paint+.sub.st{padding-top:28px}.hd.paint~.rows,.hd.paint~.facts,.hd.paint~.figs{margin-top:32px}
.hd.stroke,.hd.brush{margin:14px 44px 0}.hd.stroke .l{color:var(--pl)}.hd .l.on{padding:15px 26px 3px;margin:0 0 7px -4px}.hd .l.on .br{left:-24px;top:-7px;width:calc(100%% + 92px);height:calc(100%% + 12px);transform:rotate(-.6deg)}
.hd.stroke .l.on{color:var(--ht);margin:9px 0 9px -4px}.hd.brush .l{color:var(--ht)}.hd.brush .l.y{color:var(--st)}.hd.brush .l.y .br{color:var(--sb)}
.fu .hd.brush .l{color:#fff}.fu .hd.brush .br{color:var(--g)}.fu .hd.stroke .l{color:#fff;text-shadow:0 3px 14px #000}.blk .hd.brush .l{color:#14161A}.blk .hd.brush .br{color:#fff}
.blk .hd .l.on.y,.fu .hd .l.on.y{color:#14161A;text-shadow:none}.blk .hd .l.on.y .br,.fu .hd .l.on.y .br{color:var(--a)}
/* the coloured block with header and headline */
.blk{position:relative;flex:none;background:var(--bk);color:#fff;border-bottom:12px solid var(--a);padding-bottom:20px}.blk .hd.stroke .l,.blk .hd.box .l{color:#fff}.blk .kk{background:var(--a);color:#14161A}.blk .kk,.front .kk{margin-top:26px}.blk .sub.de{color:#fff;opacity:1}
.bar{flex:none;height:8px;background:var(--m);margin:26px 44px 0}.ink .bar,.deep .bar{background:var(--a)}
/* the second fact */
.sub{position:relative;z-index:3;flex:none;font-weight:800;font-size:44px;line-height:1.15;white-space:nowrap}.sub span{display:inline-block}.sub .hot{color:inherit}
.sub.st{background:var(--sb);color:var(--st);padding:17px 44px 5px}.sub.in{margin:0 44px;padding-left:44px}.sub.de{margin:12px 44px 0;color:var(--tx);opacity:.86;font-weight:700}
/* date, last date, fee, phone: cells of a table */
.facts{flex:none;display:flex;margin:22px 44px 0;gap:3px}.fc{flex:1 1 auto;min-width:0;background:var(--cd);color:var(--ct);box-shadow:inset 0 0 0 2px var(--ln)}.fc small{display:block;font-size:27px;line-height:1.15;font-weight:700;background:var(--g);color:#fff;padding:8px 16px 1px}.fc b{display:block;font-size:39px;line-height:1.15;font-weight:800;padding:12px 16px 3px}
/* the numbers of the news */
.figs{flex:none;display:flex;gap:12px;margin:24px 44px 0}.fg{flex:1 1 0;min-width:0;background:var(--cd);color:var(--ct);border-top:9px solid var(--a);padding:16px 14px 8px;text-align:center}.fg b{display:inline-block;font-size:84px;line-height:1.1;font-weight:800;white-space:nowrap}.fg u{display:block;text-decoration:none;font-size:32px;line-height:1.16;font-weight:700}
.paper .fg{box-shadow:inset 0 0 0 2px var(--ln)}.fg.y{background:var(--g);color:#fff;box-shadow:none}.fg.y b{color:var(--a)}.figs.one .fg{display:flex;align-items:center;justify-content:center;gap:26px;padding:12px 20px 2px}.figs.one .fg u{font-size:42px}
/* picture and number side by side */
.sp{position:absolute;left:0;top:0;width:1080px;height:var(--hero);background:var(--bk)}.sp .ph{width:610px;height:100%%}.sp .pn{position:absolute;left:610px;right:0;top:150px;bottom:20px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;line-height:1.08;font-weight:800;border-left:12px solid var(--a);color:#fff}
.pn b{font-size:190px;white-space:nowrap;color:var(--a)}.pn i{font-style:normal;font-size:84px;white-space:nowrap;color:var(--a)}.pn u{text-decoration:none;font-size:42px;white-space:nowrap;margin-top:8px}
/* the points */
.rows{position:relative;z-index:2;flex:1;min-height:0;display:flex;flex-direction:column;justify-content:space-evenly;gap:12px;margin:20px 44px 14px}
.row{flex:none;display:flex;align-items:stretch}.tx{flex:1;min-width:0;font-size:var(--fs,40px);line-height:1.25;padding:9px 0 1px 24px;display:flex;align-items:center}.tx>div{width:100%%}.hot{color:var(--hp);font-weight:800;white-space:nowrap}
.ic{flex:none;width:9px;background:var(--rb)}.no{flex:none;width:76px;display:flex;align-items:center;justify-content:center;font-size:50px;font-weight:800;line-height:1;padding-top:8px;background:var(--hb);color:var(--ht)}
.rows.dot .row{border-bottom:2px solid var(--ln)}.rows.dot .row:last-child{border-bottom:0}.rows.dot .ic{width:20px;height:20px;margin-top:calc(var(--fs,40px)*.52)}.rows.dot .tx{padding:11px 0 9px 22px}
.rows.card .row,.rows.num .row,.rows.grid .row,.duo .row{background:var(--cd);color:var(--ct)}.rows.card .hot,.rows.num .hot,.rows.grid .hot,.duo .hot{color:var(--hl)}.paper .rows.card .row,.paper .rows.num .row,.paper .rows.grid .row,.paper .duo .row{box-shadow:inset 0 0 0 2px var(--ln)}
.rows.card .ic{width:14px}.rows.card .tx,.rows.num .tx,.rows.grid .tx{padding:15px 20px 6px 24px}
.rows.fill .row{background:var(--g);color:#fff}.rows.fill .row.alt{background:var(--g2)}.rows.fill .hot{color:var(--a)}.rows.fill .ic{width:14px;background:var(--a)}.rows.fill .tx{padding:15px 20px 6px 24px}
.rows.glass .row{background:#000a;color:#fff}.rows.glass .ic{background:var(--a)}.rows.glass .hot{color:var(--a)}.rows.glass .tx{padding:13px 18px 4px 24px}
.rows.grid{display:grid;grid-template-columns:1fr 1fr;grid-auto-rows:max-content;align-content:space-evenly;gap:16px}.rows.grid .row.wide{grid-column:1/3}
.rows.duo{display:grid;grid-template-columns:1fr 1fr;grid-auto-rows:max-content;align-content:space-evenly;gap:10px;margin:18px 36px 14px}.rows.duo .row.wide{grid-column:1/3}.duo .ic{width:10px}.duo .tx{padding:12px 14px 4px 18px;line-height:1.2}.duo .hot{white-space:normal}
/* foot */
.more{position:relative;z-index:3;flex:none;align-self:flex-end;margin:0 44px 14px 0;font-size:33px;line-height:1.15;font-weight:800;background:var(--kb);color:var(--kt);padding:11px 18px 2px;white-space:nowrap}.fu .more{background:var(--a);color:#14161A}
.ft{position:relative;z-index:3;flex:none;height:76px;display:flex;align-items:center;justify-content:center;gap:14px;background:var(--fb);color:var(--ft);font-size:31px;line-height:1;padding-top:7px;font-weight:700;white-space:nowrap}.ft span{background:var(--fa);color:var(--fk);padding:12px 14px 3px;font-weight:800}
/* the picture fills the page */
.p.fu{color:#fff;background:#000}.fu .kk{background:var(--a);color:#14161A}.fu .sub.de{color:#fff;opacity:1}.fu .fc{background:#000b;color:#fff;box-shadow:inset 0 0 0 2px #ffffff55}.fu .fg{background:#000b;color:#fff}.fu .fg.y{background:var(--g)}
/* pages 2 and 3 */
.h2{flex:none;display:flex;align-items:center;gap:16px;padding:26px 44px 20px}.h2 img{height:78px;width:78px;border-radius:50%%}.h2 .nm{font-size:40px}.h2 .pg{margin-left:auto;font-size:36px;line-height:1;font-weight:800;padding:12px 16px 3px;background:var(--kb);color:var(--kt)}
.band.ps{position:relative;flex:none;height:330px;overflow:hidden;background:#222}.k .hd.paint{padding:20px 44px 8px}.k .hd.box{padding:18px 24px 4px}.k .rows{margin-top:18px}
"""

# measures every page in the browser: letters get smaller until all fits; a page that would need too small letters is refused. A page with room left gets a taller picture
FIT = """()=>{const bad=[];for(const p of document.querySelectorAll('.p')){const first=p.dataset.k=='0';
for(const s of p.querySelectorAll('[data-w]')){const max=+s.dataset.w,min=s.classList.contains('l')?30:20;let f=parseFloat(getComputedStyle(s).fontSize);while(s.offsetWidth>max&&f>min){f-=1;s.style.fontSize=f+'px'}if(s.offsetWidth>max+6)bad.push('line too wide: '+s.className)}
const fc=p.querySelector('.facts');if(fc){const b=[...fc.querySelectorAll('b')];let k=39;while((fc.scrollWidth>fc.clientWidth+1||b.some(x=>x.offsetHeight>104))&&k>28){k-=1;b.forEach(x=>x.style.fontSize=k+'px')}if(fc.scrollWidth>fc.clientWidth+1||b.some(x=>x.offsetHeight>112))bad.push('facts too long')}
const r=p.querySelector('.rows'),duo=r.classList.contains('duo'),grid=duo||r.classList.contains('grid'),gap=duo?10:16;
const used=()=>{if(grid){let h=0,c=[...r.children],i=0;while(i<c.length){if(c[i].classList.contains('wide')||i+1>=c.length||c[i+1].classList.contains('wide')){h+=c[i].offsetHeight;i++}else{h+=Math.max(c[i].offsetHeight,c[i+1].offsetHeight);i+=2}h+=gap}return h-gap}return [...r.children].reduce((a,c)=>a+c.offsetHeight,0)+12*(r.children.length-1)};
const over=()=>used()>r.clientHeight+1||[...r.querySelectorAll('.tx')].some(t=>t.scrollWidth>t.clientWidth+1);
/* two columns: at every letter size the boxes are measured half and full width, and the order-keeping mix that needs the least height is taken */
const mix=()=>{if(!duo)return;const c=[...r.children],hs=w=>{c.forEach(x=>x.classList.toggle('wide',w));return c.map(x=>x.querySelector('.tx').scrollWidth>x.querySelector('.tx').clientWidth+1?9999:x.offsetHeight)},F=hs(true),A=hs(false),B=[[0,[]]];
for(let i=1;i<=c.length;i++){let b=[B[i-1][0]+F[i-1]+gap,[...B[i-1][1],1]];if(i>1){const v=B[i-2][0]+Math.max(A[i-2],A[i-1])+gap;if(v<=b[0])b=[v,[...B[i-2][1],0,0]]}B.push(b)}
B[c.length][1].forEach((w,i)=>c[i].classList.toggle('wide',!!w))};
let f=duo?46:p.querySelector('.blk')&&!p.querySelector('.shot')?58:first?52:54;p.style.setProperty('--fs',f+'px');mix();while(over()&&f>24){f-=1;p.style.setProperty('--fs',f+'px');mix()}
const hd=p.querySelector('.hd'),free=()=>r.clientHeight-used(),h=parseFloat(p.dataset.hero||0);
if(first&&h&&!over()&&free()>150){const more=Math.min(free()-70,880-h,p.classList.contains('low')?1e4:1000-(hd.offsetTop+hd.offsetHeight));if(more>0)p.style.setProperty('--hero',(h+more)+'px')}
if([...r.querySelectorAll('.row')].some(x=>{const a=x.getBoundingClientRect(),z=r.getBoundingClientRect(),t=(x.querySelector('.tx')||x).firstElementChild.getBoundingClientRect();return t.top<a.top-1||t.bottom>a.bottom+1||a.top<z.top-14||a.bottom>z.bottom+14}))bad.push('text cut off');
const need=+p.dataset.need;if(over()||f<need)bad.push('text too small: '+f);p.dataset.fs=f;p.dataset.free=free();
if(first&&hd.offsetTop+hd.offsetHeight>1010&&p.dataset.hero)bad.push('headline too low')}
return bad}"""


_KEY = re.compile("|".join([w for t, w in MOOD if t != "nature"] + [_NOTICE.pattern, _VOICE.pattern, r"திறப்பு|தொடக்க|துவக்க|தொடங்க|புதிய|இலவச|அசத்தல்|வெற்றி|சாதனை|மீட்பு|அகற்ற|சிரமம்|உயர்வு|குறைவு|அதிகரிப்பு|வாய்ப்பு"]))


def key_line(lines):
    """the line of the headline that stands in the second colour: the one with THE number (not a bare year), else the one that says what happened, else the last"""
    num = [i for i, x in enumerate(lines) if re.search(r"\d", re.sub(r"(?<!\d)(?:19|20)\d\d(?!\d)", "", x))]
    if num and len(num) < len(lines):
        return num[0]
    said = [i for i, x in enumerate(lines) if _KEY.search(x)]
    return said[-1] if said else len(lines) - 1


def brush(seed, wide=False):
    """a dry-brush stroke behind a line, or (wide) one torn band behind the whole headline. It takes the colour of the CSS class .br and stretches to the size of its line.
    Many thin bristles with uneven ends, roughened by noise; the dry part lies outside the letters, so they stand on solid paint"""
    r, n, o = random.Random(seed), f"{seed}{'w' if wide else ''}", ""
    if wide:      # waves of the upper and lower edge, long and short ones together
        def edge(y, sign):
            pts, x, slow = [], -20, 0
            while x < 1030:
                slow = max(-3, min(3, slow + r.uniform(-1.6, 1.6)))
                pts.append((x, y + sign * (slow + r.uniform(-1.4, 1.4))))
                x += r.choice((6, 9, 14, 30, 55))
            return pts
        up, down = edge(6, 1), edge(94, -1)
        o = '<path stroke="none" fill="currentColor" d="M' + "L".join(f"{x:.0f} {y:.1f}" for x, y in up + down[::-1]) + 'Z"/>'
        for y in (1.5, 3, 97, 98.5):      # single bristles beside the edge
            for _ in range(4):
                x = r.uniform(0, 860)
                o += f'<path d="M{x:.0f} {y:.1f}q60 {r.uniform(-1, 1):.1f} {r.uniform(70, 260):.0f} 0" stroke-width="{r.uniform(.6, 1.5):.1f}"/>'
        noise, size = ".006 .05", 9
    else:
        rows, a, b = 38, r.uniform(8, 26), r.uniform(12, 40)
        for i in range(rows):
            y, rim = 6 + i * 88 / (rows - 1), min(i, rows - 1 - i)
            a, b = min(34, max(0, a + r.uniform(-9, 9))), min(74, max(0, b + r.uniform(-24, 24)))      # neighbours end nearly together, as real bristles do
            x, z = a + (r.uniform(10, 70) if rim < 2 else 0), 1000 - b - (r.uniform(20, 160) if rim < 2 else 0)
            o += f'<path d="M{x:.0f} {y + 1.5:.1f}Q500 {y - 2.5:.1f} {z:.0f} {y:.1f}" stroke-width="{r.uniform(2.6, 4.4):.1f}"/>'
            if r.random() < .3:      # a loose hair behind the end
                o += f'<path d="M{z + 6:.0f} {y:.1f}h{r.uniform(8, 34):.0f}" stroke-width="{r.uniform(.8, 1.8):.1f}"/>'
        noise, size = ".01 .16", 12
    hair = "".join(f'<path d="M{r.uniform(0, 500):.0f} {r.uniform(10, 90):.1f}q200 -1 {r.uniform(250, 600):.0f} 0" stroke="{r.choice(("#fff", "#000"))}" stroke-width="{r.uniform(.4, 1.3):.1f}" opacity=".12"/>' for _ in range(16))
    return (f'<svg class="br" viewBox="0 0 1000 100" preserveAspectRatio="none"><filter id="n{n}" x="-4%" y="-12%" width="108%" height="124%"><feTurbulence type="fractalNoise" baseFrequency="{noise}" '
            f'numOctaves="3" seed="{seed % 97}"/><feDisplacementMap in="SourceGraphic" scale="{size}" xChannelSelector="R" yChannelSelector="G"/></filter>'
            f'<g filter="url(#n{n})" fill="none" stroke="currentColor" stroke-linecap="round">{o}{hair}</g></svg>')


def _headline(c, t, style, limit, sizes, k=0):
    """the headline in 2-4 lines, every line shrinks to its own width; its key line stands in the second colour"""
    lines = t["split_head"](c["head"], limit)
    hot = key_line(lines)
    size = round(sizes.get(len(lines), sizes[0]) * (1 if k else c.get("headsize", 1)))
    wide, seed = {"box": 926, "paint": 992, "brush": 980, "stroke": 992}[style], c.get("n", 0) * 100 + k * 10
    painted = lambda i: style == "brush" or (style == "stroke" and i == hot)      # noqa: E731
    out = "".join(f'<span class="l{" y" if i == hot else ""}{" on" if painted(i) else ""}" data-w="{980 if painted(i) else wide}" style="font-size:{size}px">{brush(seed + i) if painted(i) else ""}{html.escape(x)}</span>'
                  for i, x in enumerate(lines))
    return f'<div class="hd {style}">{brush(seed + 9, True) if style == "paint" else ""}{out}</div>'


def _top(c, t, still=False, ai=False):
    label = PAGES.get(c["page"], PAGES["trichy"])[0]
    meta = (f'<span class="d">{html.escape(c["date"])}</span>' if c.get("date") else "") + (f'<span class="s">செய்தி: {html.escape(c["paper"])}</span>' if c.get("paper") else "")
    place = f'<div class="pl">{_PIN}<span data-w="560">{html.escape(c["place"])}</span></div>' if c.get("place") else ""
    return (f'<div class="top{" st" if still else ""}"><div><div class="nm">{html.escape(label)} <b>360</b></div><div class="meta">{meta}</div>{place}</div>'
            f'<div class="lg"><img src="{t["logo"](c["page"])}">' + ('<br><span class="ai">AI Illustration</span>' if ai else "") + "</div></div>")


def _facts(facts):
    return '<div class="facts">' + "".join(f'<div class="fc"><small>{html.escape(a)}</small><b>{html.escape(v)}</b></div>' for _, a, v in facts) + "</div>"


def _figures(c, shown=False):
    """2-3 numbers with their meaning side by side; ONE number that the headline does not say (and the page does not show yet) stands alone"""
    figs = list(c.get("figures") or ())
    if len(figs) < 2:
        b = c.get("badge")
        num = re.sub(r"\D", "", b[0]) if b else ""
        if not b or shown or not b[1] or num in re.sub(r"[^\d ]", "", c["head"]).split():
            return ""
        figs = [b]
    w = (992 - 12 * (len(figs) - 1)) // len(figs) - 34
    one = len(figs) == 1
    return f'<div class="figs{" one" if one else ""}">' + "".join(f'<div class="fg{" y" if i == 0 else ""}"><b data-w="{520 if one else w}">{html.escape(v)}</b><u>{html.escape(l)}</u></div>' for i, (v, l) in enumerate(figs)) + "</div>"


def _rows(c, points, st, t):
    no, rows = c.get("_no", 0), ""
    for i, p in enumerate(points):
        lead = f'<div class="no">{no + i + 1}</div>' if st == "num" else '<div class="ic"></div>'
        wide = " wide" if st == "grid" and i == len(points) - 1 and len(points) % 2 else ""
        rows += f'<div class="row{" alt" if i % 2 else ""}{wide}">{lead}<div class="tx"><div>{t["hot"](p)}</div></div></div>'
    c["_no"] = no + len(points)
    return f'<div class="rows {st}">{rows}</div>'


def _foot(c):
    return f'<div class="ft">{FOLLOW.get(c["page"], "உள்ளூர் செய்திகளுக்கு")} <span>@{PAGES.get(c["page"], PAGES["trichy"])[1]}</span> Follow செய்யுங்கள்</div>'


def _page(cls, k, need, sc, hero=0):
    g = vars_of(sc)["g"]
    return f'<div class="p {cls} {sc.split("-")[1]}" data-k="{k}" data-need="{need}"{f" data-hero={hero}" if hero else ""} style="{_style(sc)}--g2:{_shade(g, .8)};--hero:{hero}px">'


def one_page(c, points, hero, need, t):
    """a simple news on ONE page (owner 29 Dec): picture, headline band, the second fact, date / time / phone, every point in two columns"""
    sc = c["design"][3]
    pic = f'<div class="ph" style="--oy:{c.get("oy", 38)}%"><img class="pic" src="{c["pic"]}"></div>' if c.get("pic") and not c.get("draft") else '<div class="ph"></div>'
    sub = f'<div class="sub st"><span data-w="992">{t["hot"](c["sub"])}</span></div>' if c.get("sub") else ""
    return (_page("on", 0, need, sc, hero) + pic + _top(c, t, ai=c.get("ai")) + f'<div class="gap" style="height:calc(var(--hero) - 51px)"></div><div class="kk">{html.escape(kicker_of(c["head"], c["page"]))}</div>'
            + _headline(c, t, "paint", 27, {0: 58, 1: 92, 2: 88, 3: 74, 4: 62}) + sub + (_facts(c["facts"]) if c.get("facts") else "") + _figures(c) + _rows(c, points, "duo", t) + _foot(c) + "</div>")


def page_html(c, points, k, total, hero, need, t):
    """one page. c = newsposter.content(); hero = height of the picture on page 1; t = helpers of newsposter (hot, split_head, logo)"""
    draft, lay = c.get("draft"), c["layout"]
    fr, hs, st, sc = c.get("design") or designs(lay, c["scene"], c["n"], c["points"], head=c["head"], photo=bool(c.get("pic")))[0]
    if st == "grid" and (total == 1 or len(points) < 4 or max(map(len, points)) > 80):
        st = "card"
    if st == "glass" and k:      # the pages behind a full picture
        st = "fill"
    more = '<div class="more">அடுத்த பக்கம் – முழு விவரம் ›</div>' if k + 1 < total else ('<div class="more">Share பண்ணுங்க – தேவைப்படுவோருக்கு உதவும்</div>' if lay in HELPFUL and not _LOSS.search(c["head"]) else "")
    rows = _rows(c, points, st, t)
    if k:
        top = f'<div class="h2"><img src="{t["logo"](c["page"])}"><div class="nm">{html.escape(PAGES.get(c["page"], PAGES["trichy"])[0])} <b>360</b></div><div class="pg">{k + 1} / {total}</div></div>'
        band = f'<div class="band ps" style="--oy:{c.get("oy_band", c.get("oy", 38))}%"><img class="pic" src="{c["pic"]}"></div>' if k in c.get("band", ()) and c.get("pic") else ""
        return _page("k", k, need, sc) + top + band + _headline(c, t, "box" if hs == "box" else "paint", 42, {0: 60, 2: 60, 3: 54, 4: 48}, k) + rows + more + _foot(c) + "</div>"
    pic = f'<img class="pic" src="{c["pic"]}">' if c.get("pic") and not draft else ""
    oy, ai = f'--oy:{c.get("oy", 38)}%', '<span class="ai">AI Illustration</span>' if c.get("ai") and c.get("pic") else ""
    kk = f'<div class="kk">{html.escape(kicker_of(c["head"], c["page"]))}</div>'
    hd = _headline(c, t, hs, 25, {0: 104, 2: 108, 3: 94, 4: 80})
    words = f'<span data-w="{ {"lead": 930}.get(fr, 992)}">{t["hot"](c["sub"])}</span>' if c.get("sub") else ""
    strip, deck = (f'<div class="sub st">{words}</div>', f'<div class="sub de">{words}</div>') if words else ("", "")
    tail = (_facts(c["facts"]) if c.get("facts") else "") + _figures(c, fr == "split") + rows + more + _foot(c) + "</div>"
    gap = lambda px: f'<div class="gap" style="height:calc(var(--hero) - {px}px)"></div>'      # noqa: E731
    if fr == "type":
        return _page("", 0, need, sc) + f'<div class="blk">{_top(c, t, still=True)}{kk}{hd}{deck}</div>' + tail
    if fr == "front":
        return (_page("front low li" if sc.endswith("paper") else "front low", 0, need, sc, hero) + _top(c, t, still=True) + '<div class="bar"></div>' + kk + hd + deck
                + f'<div class="shot" style="height:calc(var(--hero) - 230px);{oy}">{pic}{ai}</div>' + tail)
    if fr == "head":
        return _page("low", 0, need, sc, hero) + f'<div class="blk">{_top(c, t, still=True)}{kk}{hd}</div><div class="shot w" style="height:calc(var(--hero) - 210px);{oy}">{pic}{ai}</div>' + strip + tail
    if fr == "full":
        return _page("fu", 0, need, sc, hero) + f'<div class="ph full" style="{oy}">{pic}</div>' + _top(c, t, ai=ai) + gap(170) + kk + hd + deck + tail
    if fr == "split":
        v, l = c["badge"]
        m = re.match(r"^((?:ரூ\.?|₹)?\s?\d[\d,.\-–]*%?)\s*(.*)$", v)
        a, u = (m.group(1).strip(), m.group(2).strip()) if m else (v, "")
        num = f'<div class="pn"><b data-w="430">{html.escape(a)}</b>' + (f'<i data-w="430">{html.escape(u)}</i>' if u else "") + (f'<u data-w="430">{html.escape(l)}</u>' if l else "") + "</div>"
        return _page("", 0, need, sc, hero) + f'<div class="sp" style="{oy}"><div class="ph">{pic}{ai}</div>{num}</div>' + _top(c, t) + gap(51) + kk + hd + strip + tail
    if fr == "band":
        return _page("", 0, need, sc, hero) + f'<div class="ph" style="{oy}">{pic}</div>' + _top(c, t, ai=ai) + gap(51) + kk + hd + strip + tail
    over = strip.replace('class="sub st"', 'class="sub st in"')      # lead: the box stands over the lower edge of the picture
    return _page("on", 0, need, sc, hero) + f'<div class="ph" style="{oy}">{pic}</div>' + _top(c, t, ai=ai) + gap(210) + kk + hd + over + tail

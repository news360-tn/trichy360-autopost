"""owner 14 Dec: the news source on the video again (owner 13 Dec had taken the paper's name off; now wanted back, small and readable).
reel4.py shows one short line "செய்தி: தினமலர்" under the date in the header, for the whole news part (the header hides on the end card,
so the end card stays clean; it never covers the reader's face or the captions). The paper is taken from the row's source link
(spec "source_url"); with no link the paper name poster/post.py already found from the link (spec "source") is used; an unknown site
shows its cleaned site name (kovaitoday.in); owner-added news with no link (own content) gets no line.
Switch: poster/config.json "reel_source": false = no source line on the video (the caption keeps its 📰 Source line either way)."""
import json
import re
from pathlib import Path

# (part of the link, Tamil name) - the first match wins, so the more exact parts come first
NAMES = [
    ("tamil.indianexpress.com", "இந்தியன் எக்ஸ்பிரஸ் தமிழ்"), ("newindianexpress.com", "The New Indian Express"),
    ("dinamalar.com", "தினமலர்"), ("dailythanthi.com", "தினத்தந்தி"), ("maalaimalar.com", "மாலைமலர்"), ("dinamani.com", "தினமணி"),
    ("dinakaran.com", "தினகரன்"), ("hindutamil.in", "இந்து தமிழ்"), ("vikatan.com", "விகடன்"), ("polimernews.com", "பாலிமர் நியூஸ்"),
    ("news18.com", "நியூஸ்18 தமிழ்"), ("puthiyathalaimurai.com", "புதிய தலைமுறை"), ("oneindia.com", "ஒன்இந்தியா தமிழ்"),
    ("abplive.com", "ABP நாடு"), ("etvbharat.com", "ஈடிவி பாரத்"), ("tv9tamilnews.com", "டிவி9 தமிழ்"), ("tv9tamil", "டிவி9 தமிழ்"),
    ("covaimail.com", "கோவை மெயில்"), ("sunnews.in", "சன் நியூஸ்"), ("news7tamil.live", "நியூஸ்7 தமிழ்"),
    ("kalaignarseithigal.com", "கலைஞர் செய்திகள்"), ("thanthitv.com", "தந்தி டிவி"), ("samayam.com", "சமயம் தமிழ்"),
    ("malaimurasu.com", "மாலை முரசு"), ("tamilmurasu.com", "தமிழ் முரசு"), ("nakkheeran.in", "நக்கீரன்"), ("dinaboomi.com", "தினபூமி"),
    ("bbc.com/tamil", "பிபிசி தமிழ்"), ("asianetnews.com", "ஏசியாநெட் தமிழ்"), ("zeenews.india.com", "ஜீ தமிழ் நியூஸ்"),
    ("thehindu.com", "The Hindu"), ("timesofindia", "Times of India"), ("dtnext.in", "DT Next"), ("ndtv.com", "NDTV"),
    ("tnebltd", "மின்வாரியம்"), ("tangedco", "மின்வாரியம்"), ("tnpdcl", "மின்வாரியம்"), ("myeb.in", "மின்வாரியம்"),
]
# search pages / social sites are not a paper: no line rather than a wrong name
NOT_A_PAPER = ("google.", "bing.com", "msn.com", "yahoo.", "youtube.com", "youtu.be", "facebook.com", "instagram.com", "x.com", "twitter.com",
               "t.me", "whatsapp", "drive.", "docs.", "cloudinary.com", "github")


def on(cfg=None):
    """config.json "reel_source" (default on)"""
    if cfg is None:
        try:
            cfg = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text(encoding="utf-8"))
        except Exception:
            cfg = {}
    return cfg.get("reel_source", True) is not False


def site(url):
    """the site of a link without http / www / m. / amp. ('https://www.kovaitoday.in/news/1' -> 'kovaitoday.in'); '' when not a link"""
    u = str(url or "").strip().lower()
    m = re.match(r"^(?:https?://)?([a-z0-9.-]+\.[a-z]{2,})(?:[:/?#]|$)", u)
    if not m:
        return ""
    return re.sub(r"^(?:www\d?|m|amp|mobile)\.", "", m.group(1))


def name_for(url):
    """the paper's name for a source link: a known paper in Tamil, else the cleaned site name; '' for no link / a search or social site"""
    u = str(url or "").strip().lower()
    host = site(u)
    if not host or any(host.startswith(x) or ("." + x) in ("." + host) for x in NOT_A_PAPER):
        return ""
    for part, name in NAMES:
        if part in u:
            return name
    return host


def line(spec, cfg=None):
    """the on-screen source line ("செய்தி: தினமலர்"), or '' (switched off / no source)"""
    if not on(cfg):
        return ""
    spec = spec or {}
    name = name_for(spec.get("source_url")) if spec.get("source_url") else ""
    if not name:
        name = re.sub(r"<[^>]+>", "", str(spec.get("source") or "")).strip()
    name = name.split(",")[0].strip()[:40]
    return f"செய்தி: {name}" if name else ""

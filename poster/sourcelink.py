"""owner 11 Dec (source-link audit of 658 posts): how a news's source link is shown. The same file on all 7 pages.

  is_aggregator   an app / aggregator page (Lokal, Dailyhunt ...) is never shown as the source: the news is held until the paper's own
                  article link is in the source column (it is not written from such a page either)
  summary_page    a paper's 'news in a few lines' / crime round-up page carries many news - the link is marked so a viewer knows to
                  look for this news on that page: (சுருக்கச் செய்திகள் பக்கம்)
  site_name       the site of a link ('maalaimalar.com') - the caption's Source line names it when the paper is not in our list
                  (3 captions had no Source line at all: getlokalapp, tamilmaninewstoday, dhinasari)"""
import re
from urllib.parse import unquote, urlparse

AGGREGATORS = ("getlokalapp.com", "dailyhunt.in", "newspoint", "inshorts.com", "way2news", "public.app", "publicvibe", "newsdog",
               "tamilmaninewstoday.com", "news.google.", "msn.com", "flipboard.com")
SUMMARY_MARK = "(சுருக்கச் செய்திகள் பக்கம்)"
SUMMARY_URL = re.compile(r"/(?:news-in-a-few-lines|some-news[a-z-]*|some-line-news[a-z-]*|crime-news[a-z-]*|news-in-brief[a-z-]*|"
                         r"brief-news[a-z-]*|short-news[a-z-]*|seithi-saral[a-z-]*|news-saral[a-z-]*|source-[a-z]+)/\d{6,}", re.I)
SUMMARY_TITLE = re.compile(r"செய்திகள்\s*சில\s*வரிகளில்|சில\s*வரிகளில்|செய்தி\s*சாரல்|க்ரைம்\s*செய்திகள்|கிரைம்\s*செய்திகள்|செய்திச்\s*சுருக்கம்")


def is_aggregator(url):
    u = str(url or "").lower()
    return any(a in u for a in AGGREGATORS)


def summary_page(url, title=""):
    return bool(SUMMARY_URL.search(str(url or "")) or SUMMARY_TITLE.search(str(title or "")))


def site_name(url):
    try:
        h = urlparse(str(url or "").strip()).netloc.lower()
    except ValueError:
        return ""
    for p in ("www.", "m.", "amp.", "l-www.", "tamil."):
        if h.startswith(p) and h.count(".") > 1:
            h = h[len(p):]
    return h


def bare(url):
    """owner 13 Dec: a link without its '#fragment' - Instagram read '...cms#district-section' as the hashtag #district"""
    return str(url or "").strip().split("#", 1)[0]


def shown(url, title=""):
    """the link as shown to viewers: the link itself, marked when it is a summary page"""
    u = bare(url)
    if u and "%" in u:      # owner 23 Dec: a Tamil link (Dinamani) shows as Tamil words, not as a long run of %E0%AE.. codes
        try:
            d = unquote(u, errors="strict")
            u = d if not re.search(r"[\s\x00-\x1f]", d) else u
        except UnicodeDecodeError:
            pass
    return f"{u} {SUMMARY_MARK}" if u and summary_page(u, title) else u

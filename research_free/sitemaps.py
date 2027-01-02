"""owner 28 Dec (30 news a day): the Tamil papers' own NEWS SITEMAPS - the list every paper names in its robots.txt for news readers. One small
read per paper gives every news of its last two days with headline, time and keywords, so the district's news is found without a Google link to
decode and without opening an article. Used beside the earlier sources (district pages, Google / Bing searches), never instead of them.

  items(wanted)   the news whose headline / link wanted(title, url) accepts, in the shape of allnews.from_listing"""
import html
import os
import re
from concurrent.futures import ThreadPoolExecutor

MAPS = (("தினத்தந்தி", "https://www.dailythanthi.com/news_sitemap.xml"),
        ("மாலைமலர்", "https://www.maalaimalar.com/news_sitemap.xml"),
        ("தினமணி", "https://www.dinamani.com/news_sitemap.xml"),
        ("தினகரன்", "https://www.dinakaran.com/sitemap-news.xml"),
        ("இந்து தமிழ்", "https://www.hindutamil.in/news_sitemap.xml"),
        ("ஒன்இந்தியா", "https://tamil.oneindia.com/sitemap_news.xml"),
        ("பாலிமர்", "https://www.polimernews.com/news-sitemap.xml"),
        ("நியூஸ்18 தமிழ்", "https://tamil.news18.com/commonfeeds/v1/tam/sitemap/google-news.xml"),
        ("புதிய தலைமுறை", "https://www.puthiyathalaimurai.com/news_sitemap.xml"),
        ("சமயம் தமிழ்", "https://tamil.samayam.com/staticsitemap/tamil/news/sitemap-48hours.xml"),
        ("விகடன்", "https://www.vikatan.com/news_sitemap.xml"))
NOT_NEWS = re.compile(r"/(?:videos?|photogallery|photos?|photo-story|web-stor(?:y|ies)|astrology|cinema|sports|devotional|spiritual|movies?|entertainment|lifestyle)/", re.I)
_READ = {}      # one read per program run


def parse(xml, name=""):
    """[item] of one sitemap; an entry without a Tamil headline is left out"""
    out = []
    for block in re.findall(r"<url>(.*?)</url>", xml or "", re.S):
        def tag(t):
            m = re.search(rf"<{t}>(.*?)</{t}>", block, re.S)
            return re.sub(r"\s+", " ", html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", m.group(1)))).strip() if m else ""
        url, title = tag("loc"), tag("news:title")
        if not url.startswith("http") or not re.search(r"[\u0b80-\u0bff]", title) or NOT_NEWS.search(url):
            continue
        out.append({"key": url, "url": url, "title": title, "source": name, "published": tag("news:publication_date"), "via": "sitemap",
                    "query": "news sitemap", "snippet": tag("news:keywords")})
    return out


def _fetch(url):
    import allnews
    return allnews._get(url, timeout=15).content.decode("utf-8", "replace")


DROPPED = []      # owner 2 Jan 2027: the political news of our places left out in this run - the 4 PM mail shows it with a warning


def _politics(title):
    """party news is not written (topicmix, owner 21 Dec) - not opened either"""
    try:
        import topicmix
        return bool(topicmix.dropped(title, ""))
    except Exception:
        return False


def items(wanted, log=None, fetch=None, limit=60):
    """every paper is read once a run, all at the same time; a paper that does not answer is left out (the other sources go on)"""
    if os.environ.get("NEWS_SITEMAPS", "1") == "0" and not fetch:      # off (the tests never read the live lists)
        return []
    def one(m):
        name, url = m
        if url not in _READ or fetch:
            try:
                _READ[url] = parse((fetch or _fetch)(url), name)
            except Exception as e:
                _READ[url] = []
                if log is not None:
                    log.append(f"news sitemap {name} not read: {str(e)[:80]}")
        return _READ[url]
    with ThreadPoolExecutor(6) as ex:
        found = [x for part in ex.map(one, MAPS) for x in part]
    out = []
    for x in found:
        try:
            if wanted(x["title"], x["url"]) and _politics(x["title"]):
                DROPPED.append(x)
            elif wanted(x["title"], x["url"]):
                out.append(dict(x))
        except Exception:
            continue
    out.sort(key=lambda x: x["published"], reverse=True)
    if log is not None:
        log.append(f"news sitemaps: {len(found)} news of {sum(bool(_READ.get(u)) for _, u in MAPS)} papers, {len(out)} of this district")
    return out[:limit]

"""Fetch Trichy district news candidates. Free sources only; polite 1.5 s gaps. Used inside GitHub Actions."""
import re, time, html, json
import requests
from pathlib import Path as _Here      # noqa: E402
from sys import path as _path      # noqa: E402
_path.append(str(_Here(__file__).resolve().parent.parent / "poster"))
import safeerr      # noqa: E402,F401 - errors without the token (public logs)
UA = {"User-Agent": "Mozilla/5.0 (compatible; Trichy360-research/1.0)"}
DISTRICT = "tamil-nadu-district-news-trichirappalli"      # Dinamalar's Trichy district page
LIST_URL = "https://www.dinamalar.com/news/" + DISTRICT


def _get(u):
    time.sleep(1.5)
    r = requests.get(u, headers=UA, timeout=40)
    r.raise_for_status()
    return r.text


def candidate_links(limit=15):
    h = _get(LIST_URL)
    links = []
    for m in re.finditer(r'href="(/news/[^"#?]+?/\d{6,})"', h):
        u = "https://www.dinamalar.com" + m.group(1)
        if u not in links:
            links.append(u)
    # 27 Oct: only the first 8 stories are <a href> links; the rest of the district list sits in the page data as
    # '/news/tamil-nadu-district-news-trichirappalli/<id>/<slug>'
    for m in re.finditer(r'/news/(' + DISTRICT + r')/(?:(\d{6,})/([a-z0-9-]+)|([a-z0-9-]+)/(\d{6,}))', h):
        slug, nid = (m.group(3), m.group(2)) if m.group(2) else (m.group(4), m.group(5))
        u = f"https://www.dinamalar.com/news/{m.group(1)}/{slug}/{nid}"
        if u not in links:
            links.append(u)
    return links[:limit]


def news_id(url):
    """Dinamalar's number for a news item: the last number of its link ('.../call-to-apply-for-a-home-garden/4395880' -> '4395880')"""
    m = re.search(r"/(\d{6,})/?(?:[?#].*)?$", url or "")
    return m.group(1) if m else ""


def own_body(h):
    """owner 6 Dec: the article's OWN text - every 'allow-copy' text block of the page's main column (id="detleft"), up to the
    related-news heading / comment box. An article page also carries the NEXT stories in its page data ("newsdescription"):
    Namakkal RN-1061 was written from a Kolar story and RN-1052 from a Pakistan story, while their link was the page's own
    home-garden / organ-donation news."""
    i = h.find('id="detleft"')
    if i < 0:
        return ""
    ends = [x for x in (h.find('id="commentbox"', i), RELATED.search(h, i).start() if RELATED.search(h, i) else -1) if x > i]
    region = h[i:min(ends) if ends else i + 60000]
    out = []
    for m in re.finditer(r'<div[^>]+class="[^"]*\ballow-copy\b[^"]*"[^>]*>', region):
        seg, depth = region[m.end():], 1
        for t in re.finditer(r"<(/?)div\b[^>]*>", seg):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                seg = seg[:t.start()]
                break
        txt = clean_body(re.sub(r"<(style|script|noscript|svg)[^>]*>.*?</\1>", " ", seg, flags=re.S | re.I))
        if txt and txt not in out:
            out.append(txt)
    return "\n".join(out)


def own_field(h, key, nid, least=40):
    """a page-data field only when it belongs to THIS news: the "newsid" nearest to it is the page's own number"""
    if not nid:
        return ""
    for m in re.finditer(r'"%s"\s*:\s*"((?:[^"\\]|\\.){%d,})"' % (key, least), h):
        lo = max(0, m.start() - 6000)
        ids = [(abs(lo + x.start() - m.start()), x.group(1)) for x in re.finditer(r'"newsid"\s*:\s*"?(\d{6,})', h[lo:m.start() + 6000])]
        if ids and min(ids)[1] == nid:
            try:
                v = json.loads('"' + m.group(1) + '"')
            except ValueError:
                continue
            return clean_body(v) if least else html.unescape(v).strip()
    return ""


def own_story(h, nid):
    """owner 12 Dec (Kovai Minnal's 4 Dec fix): Dinamalar since 3 Dec keeps a story in {"detailpage":[{"newsid":<id>,"newstitle":...,
    "descriptions":[paragraphs]}]} - the title and whole text of THIS story ({} when the page has no such block). Our reader got no
    text from such pages (the news was dropped as 'only a headline'), and the other stories of the page must never be taken."""
    if not nid:
        return {}
    m = re.search(r'"detailpage"\s*:\s*\[\s*\{\s*"newsid"\s*:\s*"?%s\b' % re.escape(nid), h)
    if not m:
        return {}
    seg = h[m.start():m.start() + 300000]
    nxt = re.search(r'\}\s*,\s*\{\s*"newsid"\s*:', seg)      # never read into the next story of the list
    seg = seg[:nxt.start()] if nxt else seg
    out = {}
    t = re.search(r'"newstitle"\s*:\s*"((?:[^"\\]|\\.)*)"', seg)
    if t:
        try:
            out["title"] = html.unescape(json.loads('"' + t.group(1) + '"')).strip()
        except ValueError:
            pass
    d = re.search(r'"descriptions"\s*:\s*(?=\[)', seg)
    if d:
        try:
            paras, _ = json.JSONDecoder().raw_decode(seg, d.end())
            if isinstance(paras, list):
                out["text"] = clean_body("<br><br>".join(str(p) for p in paras))
        except ValueError:
            pass
    return out


def _stems(s):
    return {w[:4] for w in re.findall(r"[஀-௿]{4,}", s or "")}


def same_story(text, title, desc):
    """True when the text tells THIS page's news: it shares words with the page's own headline and summary"""
    ref = _stems(title + " " + desc)
    if not ref:
        return True
    return len(ref & _stems(text[:2000])) >= min(3, len(ref))


def article(url):
    """returns dict(title, published, text) parsed from the page - only THIS news, never the next stories the page also carries"""
    h = _get(url)
    def g(pat):
        m = re.search(pat, h)
        return html.unescape(m.group(1)).strip() if m else ""
    nid = news_id(url)
    title = (g(r'property="og:title"\s+content="([^"]+)"') or g(r"<title>([^<]+)</title>")
             or own_field(h, "newstitle", nid, 0) or g(r'"newstitle"\s*:\s*"([^"]+)"'))
    desc = g(r'property="og:description"\s+content="([^"]+)"') or g(r'name="description"\s+content="([^"]+)"')
    pub = own_field(h, "publisheddate", nid, 0) or g(r'"publisheddate"\s*:\s*"([^"]+)"')
    # owner 31 Oct (Namakkal RN-241): the WHOLE article, not only its long lines. owner 6 Dec: and only THIS article - its own text block or
    # its own page-data field; any other text is used only when it shares words with this page's headline and summary
    text = ""
    own = own_story(h, nid)      # owner 12 Dec: Dinamalar's own block for this newsid first
    if own.get("text"):      # owner 14 Dec (Coimbatore RN-1208): the block carried the page's 'இதையும் படிங்க' data ({'title': ..., 'slug': ...}) -
        own["text"] = drop_page_data(own["text"])      # longer than the real body, so the area list was lost and '14ம் தேதி' of another notice read
    if own.get("text") and same_story(own["text"], own.get("title") or title, ""):
        text = own["text"]
        title = title or own.get("title", "")
    for cand in (own_body(h), own_field(h, "newsdescription", nid), own_field(h, "articleBody", nid)):
        if len(cand) > len(text) and same_story(cand, title, desc):
            text = cand
    if len(text) < 200:
        for cand in (article_paragraphs(h), long_lines(h)):
            if len(cand) > len(text) and len(cand) < 20000 and same_story(cand, title, desc):
                text = cand
    if not text:
        text = desc      # only the summary: the writer drops it as 'no text beyond its headline' - better no story than another story
    return {"url": url, "title": title, "published": pub, "text": text.strip()}


def drop_page_data(t):
    """owner 14 Dec: lines of the page's own data (related-news records such as "{'title': 'இதையும் படிங்க', 'slug': ...}") are not
    article text"""
    keep = [l for l in str(t or "").split("\n")
            if not (re.match(r"\s*[\[{]\s*['\"]", l) or re.search(r"['\"](?:slug|catslug|reacturl|maincatid|newstitle)['\"]\s*:", l))]
    return "\n".join(keep).strip()


def clean_body(s):
    """article HTML / text -> plain paragraphs. <br> and </p> start a new paragraph; the paper's own line breaks inside a paragraph are joined
    (Dinamalar: 'அரசு பஸ்சை\nசிறைபிடித்தனர்' is one sentence)"""
    s = re.sub(r"(?i)<\s*br\s*/?\s*>|<\s*/?\s*p(?:\s[^>]*)?>", "\n\n", html.unescape(s or "").replace("\r", ""))
    s = re.sub(r"<[^>]+>", " ", s).replace("\u00a0", " ")
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n[ \t]*\n", s)]
    return "\n".join(p for p in paras if p)


def json_field(h, key):
    """a text field of the page's own data ("newsdescription", "articleBody") as clean paragraphs, '' if missing"""
    for m in re.finditer(r'"%s"\s*:\s*"((?:[^"\\]|\\.){40,})"' % key, h):
        try:
            return clean_body(json.loads('"' + m.group(1) + '"'))
        except ValueError:
            continue
    return ""


BODY_TAG = re.compile(r'<(?:div|section)[^>]+(?:itemprop="articleBody"|class="[^"]*(?:article[-_ ]?(?:body|content|desc)|story[-_ ]?(?:body|content|details)|'
                      r'news[-_ ]?(?:body|content|detail)|entry-content|post-content|td-post-content)[^"]*")[^>]*>|<article[^>]*>', re.I)


# owner 31 Oct (Trichy RN-102, a Thanthi TV 'breaking' page with only a headline, a video and hashtags): the 'Also Read' /
# related-story cards (other stories' headlines) were taken as the article's text. Everything from that heading on is not the story.
RELATED = re.compile(r">\s*(?:Also Read|Related (?:News|Stories|Articles)|Read More|இதையும் படிக்க|இதையும் படியுங்கள்|"
                     r"தொடர்புடைய செய்திகள்|மேலும் படிக்க)\s*<")


def article_paragraphs(h):
    """every paragraph INSIDE the article body (short ones too) - never the page's side columns or other stories"""
    h2 = re.sub(r"<(style|script|noscript|svg|aside|figure|nav|footer)[^>]*>.*?</\1>", " ", h, flags=re.S | re.I)
    m = BODY_TAG.search(h2)
    if not m:
        return ""
    seg = RELATED.split(h2[m.start():m.start() + 80000], maxsplit=1)[0]
    paras = [clean_body(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", seg, re.S)]
    seen, out = set(), []
    for p in paras:
        if p and re.search(r"[\u0B80-\u0BFF]", p) and p not in seen:
            seen.add(p); out.append(p)
    return "\n".join(out)


def long_lines(h):
    """last resort for a page without article data or body: its long Tamil lines - never the related-story cards, headings or links"""
    h2 = re.sub(r"<(style|script|noscript|svg)[^>]*>.*?</\1>", " ", h, flags=re.S)
    h2 = RELATED.split(h2, maxsplit=1)[0]
    h2 = re.sub(r"<(h[1-6]|a|figcaption|time|button|nav|header|footer)\b[^>]*>.*?</\1>", " ", h2, flags=re.S | re.I)
    paras = [html.unescape(x).strip() for x in re.sub(r"<[^>]+>", "\n", h2).split("\n")]
    paras = [re.sub(r"\s+", " ", x) for x in paras if len(x) > 60 and re.search(r"[\u0B80-\u0BFF]", x) and "{" not in x and "css-" not in x]
    seen, out = set(), []
    for x in paras:
        if x not in seen:
            seen.add(x); out.append(x)
    return "\n".join(out)

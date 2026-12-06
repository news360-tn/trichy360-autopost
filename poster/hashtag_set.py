"""owner 6 Dec: the 5 hashtags on every page (config.json reach.hashtag_rule = "district_tamil_local", reach.hashtag_set).
1 district in English, 2 district in Tamil, 3 district news, 4 #TamilNadu (Rasipuram news: #Namakkal), 5 topic:
#PowerCut for power cut / shutdown news, #TNRain for rain / flood news, otherwise #TamilNews.
Instagram (post.py), Facebook (facebook.py) and YouTube (yt_hashtags.py) all use this one function, so the tags match everywhere.
Rasipuram news (the 📍 line names Rasipuram) uses the page's "rasipuram" set when config has one."""
import re

RULE = "district_tamil_local"
POWER = re.compile(r"மின்\s*தடை|மின்\s*நிறுத்த|\bpower\s*cut|\bpower\s*outage|\bshutdown", re.I)
RAIN = re.compile(r"மழை|வெள்ள|புயல்|\brain\b|\bflood", re.I)
RASIPURAM = re.compile(r"ராசிபுரம்|இராசிபுரம்|rasipuram", re.I)
PLACE_LINE = re.compile(r"📍[^\n]*")


def topic_tag(text):
    if POWER.search(text or ""):
        return "#PowerCut"
    if RAIN.search(text or ""):
        return "#TNRain"
    return "#TamilNews"


def owner_set(reach, cap=""):
    """the 5 tags for one caption; None when this page does not use the rule (or its set is incomplete)"""
    if (reach or {}).get("hashtag_rule") != RULE:
        return None
    s = reach.get("hashtag_set") or {}
    place = " ".join(PLACE_LINE.findall(cap or ""))
    if isinstance(s.get("rasipuram"), dict) and RASIPURAM.search(place):
        s = s["rasipuram"]
    en, ta, news = s.get("en"), s.get("ta"), s.get("news")
    if not (en and ta and news):
        return None
    return [en, ta, news, s.get("extra") or "#TamilNadu", topic_tag(cap)]

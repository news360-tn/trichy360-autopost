"""owner 27 Dec (909 paid rewrites in 4 days, 23 of them clean): a draft with a few problems is REPAIRED, not written again.

The whole writing prompt (rules + examples) is about 14,000-26,000 tokens: Groq's free models refuse it, Gemini's best free models allow 20
calls a day, and a full rewrite puts one thing right and breaks another. Here the model gets only the article, the draft and the exact
problems and sends back ONLY the fields it changed. The result goes through the same checks as every draft (validate, the day words,
the fact check): nothing is relaxed. Used by research_free/run.py write(). The same file on all 7 pages."""
import copy
import json
import re

FIELDS = ("tamil_headline", "english_headline", "location", "reel_script", "slides_spec", "caption")
MORE = ("category", "importance", "post_to", "scope", "scenes")      # sent only when a problem names them

SYSTEM = """You are a senior Tamil news editor. You get an ARTICLE, a DRAFT (JSON) of a short news reel made from it, and the PROBLEMS a checker found in the draft.
Repair EVERY listed problem and change nothing else.
RULES
1. Facts only from the ARTICLE: never add a name, place, number, date, age, cause or result it does not state; copy every number, amount, time and place name exactly as the ARTICLE writes it. A number, place or claim the checker calls wrong or not in the article is removed, or replaced by what the ARTICLE says.
2. The place is where the event HAPPENED, not where the people live or were going. "only the district" = name the town / village / area the ARTICLE names.
3. reel_script is one flowing Tamil news script for a voice: Tamil letters only (no English letters; ESI = இ.எஸ்.ஐ), sentence 1 = place + what happened in 6-9 words, then who, how, and how it ended. Its last sentence (the follow line) stays word for word.
4. When a word count is asked, COUNT the words of the new reel_script (split at spaces, the last sentence included) and stay inside the range: to lengthen, tell more facts of the ARTICLE; to shorten, drop side details, never the place, the numbers of the headline or the ending.
5. hl1 (at most 40 characters) and hl2 (at most 28) are complete short phrases that end with the key word; slide titles at most 18, slide lines at most 60 characters, 2-3 lines each, never cut off in the middle.
6. caption: keep its layout (first lines, the block 📰 முழு விவரம், the 📍 line, the Follow line, the hashtags); a missing fact is added inside 📰 முழு விவரம்.
7. Never name a child, a victim of a sexual offence, a newspaper or a channel; never call a person guilty before a verdict; never write about "the article" / "கட்டுரை".
Return ONLY a JSON object with the fields you changed, each complete, with the same names and structure as in the DRAFT (slides_spec always whole). No other text."""

# problems of form only: the news goes out with them (post.news_hold holds facts, never these)
FORMAT = re.compile(r"hl[12] is \d|hl1 \(the first|hl2 ends in|sentence 1 \(|reel_script sentence 1 |slide \d+ |slides must have|caption (?:needs|misses|must)|"
                    r"reel_script (?:leaves out|must tell how|has numbers without)|importance must|known issue card_cut")
WORDS = re.compile(r"reel_script has (\d+) words; need (\d+)-")
SCREEN = "first screen:"      # owner 2 Jan: hooktext.py - asked once, never a reason for a whole new draft or a paid call
SHORT_OK = 0.9      # the same share as poster/post.py news_hold


def serious(errs):
    """the problems that would hold the news or tell something wrong; a voice that is only too LONG, or at most 10% short (owner 29 Dec - posting
    lets it out, 4,072 reels: 54-59 words are watched like 60-66), is a problem of form"""
    out = []
    for e in errs or []:
        m = WORDS.match(str(e))
        if str(e).startswith(SCREEN) or FORMAT.match(str(e)) or (m and int(m.group(1)) >= SHORT_OK * int(m.group(2))):
            continue
        out.append(e)
    return out


def weight(errs):
    """drafts are compared by their serious problems first, then by all - the words of the first screen (hooktext.py) never count against a draft"""
    return len(serious(errs)), sum(1 for e in errs or [] if not str(e).startswith(SCREEN))


def request(d, errs, art):
    said = " ".join(map(str, errs))
    part = {k: d[k] for k in FIELDS + tuple(k for k in MORE if k in said) if d.get(k) not in (None, "")}
    lines = "\n".join(f"- {str(e)[:420]}" for e in errs[:14])
    note = f"\n\nNOTE FOR THIS NEWS: {str(art['instruction'])[:800]}" if art.get("instruction") else ""
    return (f"ARTICLE (published {art.get('published') or '?'}):\n{art.get('title') or ''}\n{str(art.get('text') or '')[:6000]}{note}\n\nDRAFT:\n"
            f"{json.dumps(part, ensure_ascii=False)}\n\nPROBLEMS:\n{lines}")


def merge(d, got):
    """a copy of the draft with the returned fields in it; a field of another shape (or an emptied one) is not taken"""
    new, changed = copy.deepcopy(d), []
    for k in FIELDS + MORE:
        v = got.get(k)
        if not v or v == d.get(k) or (d.get(k) is not None and type(v) is not type(d[k])):
            continue
        if k == "slides_spec":
            if isinstance(v, dict) and isinstance(d.get(k), dict):
                v = dict(d[k], **{x: y for x, y in v.items() if y not in (None, "", [])})
            if len(v.get("slides") or []) != len((d.get(k) or {}).get("slides") or []) and 3 <= len((d.get(k) or {}).get("slides") or []) <= 4:
                continue      # the number of slides belongs to the pictures
            if v == d.get(k):
                continue
        new[k] = v
        changed.append(k)
    return new, changed


def mend(d, errs, art, ask):
    """(repaired copy, model) - `ask(system, user)` is llm.ask_json or llm.ask_claude; raises when nothing usable came back"""
    got, model = ask(SYSTEM, request(d, errs, art))
    if isinstance(got, list) and got and isinstance(got[0], dict):
        got = got[0]
    if isinstance(got, dict) and isinstance(got.get("DRAFT"), dict):
        got = got["DRAFT"]
    if not isinstance(got, dict):
        raise ValueError("the repair was not a JSON object")
    new, changed = merge(d, got)
    if not changed:
        raise ValueError("the repair changed nothing")
    return new, model

"""owner 31 Dec: Facebook and YouTube get only power cuts and general news that is useful to people. A sensitive news - someone accused or arrested, a theft
(also in a temple), ganja, an accident, a death, a court case, a sexual offence, politics - goes to Instagram only: the owner does not look at Facebook
and YouTube every day, so a news that must be taken down again would stay there.
Switched by poster/config.json "calm_only" ["facebook", "youtube"]. Same file on all 7 pages."""
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
_BODY = re.compile(r"கைது|கஞ்சா|குட்கா|போதை\s*(?:மாத்திரை|பொருள்|ஊசி)|உயிரிழந்த|பலியா(?:ன|கி|னா)|சடல|வழக்குப்?\s*பதிவு|கொலை|திருடிய|திருடி|திருட்டு|கொள்ளை|"
                   r"பாலியல்|போக்சோ|குற்றம்\s*சாட்ட|மோசடி|லஞ்சம்\s*(?:வாங்கிய|கேட்ட)|(?:பஸ்|பேருந்து|டிரைவர்|ஓட்டுநர்|நடத்துநர்|கண்டக்டர்)\S*\s*(?:மீது\s*)?(?:நடவடிக்கை|சஸ்பெண்ட்|பணியிடை)|"
                   r"\b(?:arrested|accused|ganja|murder|theft|pocso)\b", re.I)
_POLITICIAN = re.compile(r"எம்\.?\s*எல்\.?\s*ஏ|எம்\.?\s*பி(?![஀-௿])|\b(?:MLA|MP)\b")      # a politician in the headline: politics, not a useful news
# the headline alone: an accident, a missing person, a body, a raid, someone blamed
_HEAD = re.compile(r"விபத்தில்|விபத்து\s*(?:[:;,!|\-–—]|$)|மோதி(?!\s*ரம்)|கவிழ்ந்|மாயம்|மாயமா|காணவில்லை|உடல்\s*(?:மீட்பு|கிணற்|ஆற்றில்)|திருட|உடைத்து|முறைகேடு|ஊழல்|(?<![஀-௿])கடத்த(?!ூர)|பறிமுதல்|"
                   r"தாக்கி|தாக்குதல்|தாக்கப்பட்ட|மிரட்ட|சீல்|சூதாட|சூதாடி|சஸ்பெண்ட்|பணியிடை\s*நீக்க|போலீசில்|கள்ளச்ச|கள்ளக்|தகராறு|தலைமறைவ|ரவுடி|சிறை|நீதிமன்ற|கோர்ட்|வழக்கு|குற்ற|அலட்சிய|தவறான\s*சிகிச்சை|மீது\s*புகார்|"
                   r"போலீ(?:ஸ்|சார்|ஸார்)\s*(?:வலை|குறி|விசாரணை)|தீவிர\s*விசாரணை|(?:க்கு|மீது)\s*(?:ரூ\.?|₹)\s*[\d,.]+\s*(?:ஆயிரம்|லட்சம்)?\s*அபராதம்|உட்கொண்ட|விஷம்|போதை|கண்ணாடி\s*உடை|தாக்க\s*முய|"
                   r"(?:பேர்|பெண்|சிறுவன்|சிறுமி|முதியவர்|மாணவ[^\s]*)\s*(?:பலத்த\s*)?காயம்|கண்டித்து")


def on(where):
    if os.environ.get("CALM_ONLY_OFF") == "1":      # the older tests
        return False
    try:
        return where in (json.loads((HERE / "config.json").read_text(encoding="utf-8")).get("calm_only") or [])
    except Exception:
        return True


def sensitive(caption):
    """'' or why this news stays on Instagram (its headline is the caption's first line)"""
    text = str(caption or "").strip()
    head = text.split("\n")[0].strip()
    import post
    row = {"headline_ta": head}
    k = post.comment_kind(row)
    if k["kind"] == "power_cut":
        return ""
    if post.end_card(row):
        return "a sensitive news (" + k["kind"] + ")"
    m = _HEAD.search(head)
    if m and not re.search(r"குற்றாலம்|குறைதீர்|விழிப்புணர்வு|சிறைச்சாலை\s*அருங்காட்சி", head):
        return f"a sensitive news ({m.group(0)})"
    m = _POLITICIAN.search(head)
    if m and not re.search(r"இலவச|மானிய|உதவித்தொகை|கடைசி\s*(?:நாள்|தேதி)", head):
        return f"politics ({m.group(0)})"
    m = _BODY.search(text.split("📩")[0].split("📰 Source")[0])
    return f"a sensitive news ({m.group(0)})" if m else ""


def keep_off(where, caption):
    """'' = may go to `where` ('facebook' / 'youtube'), else why not. An error counts as sensitive: nothing goes out unchecked"""
    if not on(where):
        return ""
    try:
        return sensitive(caption)
    except Exception as e:
        return "not checked: " + str(e)[:80]

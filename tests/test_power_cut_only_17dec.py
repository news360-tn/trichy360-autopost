"""owner 17 Dec: Facebook and YouTube get only power cut news, the daily rasipalan and the morning gold rate (config "power_cut_only").
owner 24 Dec: the switch is off - important news goes too (tests/test_posting_limits_24dec.py); the rule still works when it is on."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "poster"))
import expired  # noqa: E402
import facebook  # noqa: E402
import ytupload  # noqa: E402

PC = "திருச்சி ஸ்ரீரங்கம் பகுதியில் நாளை (டிசம்பர் 18) மின்தடை"
PC_CANCEL = "நாளை அறிவிக்கப்பட்ட மின் தடை ரத்து"
OTHER = "திருச்சியில் புதிய விமான சேவை தொடக்கம்"
TRAIN = "திருச்சி - சென்னை ரயில் ரத்து"


def test_strict_check():
    assert expired.power_cut_strict(PC)
    assert expired.power_cut_strict(PC_CANCEL)
    assert expired.power_cut_strict("Power cut in Srirangam tomorrow")
    assert not expired.power_cut_strict(OTHER)
    assert not expired.power_cut_strict(TRAIN)      # a plain "cancelled" news is not a power cut
    assert not expired.power_cut_strict("இன்றைய ராசிபலன்")
    assert not expired.power_cut_strict("இன்றைய தங்கம் விலை")


def test_facebook_gate(monkeypatch):
    monkeypatch.delenv("FB_POWER_ONLY_OFF", raising=False)
    monkeypatch.setattr(facebook, "power_only", lambda: True)
    assert facebook.power_only_gate("RN-1", PC) == ""
    assert facebook.power_only_gate("RN-2", OTHER)
    assert facebook.power_only_gate("RN-3", TRAIN)
    assert facebook.power_only_gate("RN-4", OTHER, {"power_cut": True}) == ""
    assert facebook.power_only_gate("rasipalan-2026-12-17", "ராசிபலன்", always=True) == ""
    assert facebook.power_only_gate("goldrate-reel-2026-12-17", "தங்கம் விலை", always=True) == ""
    assert facebook.power_only_gate("goldrate-pm-reel-2026-12-17", "தங்கம் விலை", always=True)      # no afternoon update
    assert facebook.power_only_gate("lowcar-1", PC, always=True)      # a carousel never goes, even with a power cut in it


def test_facebook_off(monkeypatch):
    monkeypatch.setattr(facebook, "power_only", lambda: False)
    assert facebook.power_only_gate("RN-2", OTHER) == ""


def test_config_off(monkeypatch):
    monkeypatch.delenv("YT_POWER_ONLY_OFF", raising=False)
    import json
    c = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text(encoding="utf-8"))
    assert c["power_cut_only"]["facebook"] is False and c["power_cut_only"]["youtube"] is False      # owner 24 Dec
    assert ytupload.settings(c)["power_cut_only"] is False
    assert ytupload.settings(dict(c, power_cut_only={"youtube": True}))["power_cut_only"] is True


def test_youtube_choose():
    s = {"per_day": 5, "daily_videos": True, "power_cut_always": True, "power_cut_only": True}
    pc = {"id": "p", "caption": PC, "timestamp": "2026-12-17T05:00:00+0000"}
    other = {"id": "o", "caption": OTHER, "timestamp": "2026-12-17T05:00:00+0000"}
    gold = {"id": "g", "caption": "இன்றைய தங்கம் விலை", "timestamp": "2026-12-17T05:00:00+0000"}
    assert [x["id"] for x in ytupload.choose([other, pc], [], [gold], s)] == ["g"]      # rasipalan / gold rate first, as before
    assert [x["id"] for x in ytupload.choose([other, pc], [], [], s)] == ["p"]
    assert not ytupload.choose([other], [], [], s)      # other news never
    assert [x["id"] for x in ytupload.choose([other], [], [gold], s, daily_only=True)] == ["g"]
    assert [x["id"] for x in ytupload.choose([pc], [], [gold], s, power_only=True)] == ["p"]


def test_gold_once_a_day():
    src = (Path(__file__).resolve().parent.parent / "goldrate" / "gold_daily.py").read_text(encoding="utf-8")
    assert 'PM_UPDATE = os.environ.get("GOLD_PM_UPDATE", "0") == "1"' in src
    wf = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "goldrate.yml").read_text(encoding="utf-8")
    assert '- cron: "5 10 * * *"' not in wf

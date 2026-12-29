"""owner 29 Dec: his older AI pictures by topic are the photo of a poster whose news got no picture (never for reels)"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import newsposter as np      # noqa: E402


class Answer:
    content = b"\xff\xd8\xff picture"

    def raise_for_status(self):
        pass


def test_the_picture_suits_the_headline(monkeypatch, tmp_path):
    import requests
    monkeypatch.setattr(requests, "get", lambda u, timeout=0: Answer())
    name = lambda t, sid="RN-1": Path(np.topic_picture(t, sid, tmp_path)).name.replace("topic_", "")
    for t, k in (("ரயில்வேயில் 35,600 காலிப்பணியிடங்கள்", "jobs_"), ("சென்னை - மதுரை சிறப்பு ரயில்", "transport_03"), ("புதிய மின் இணைப்புகளுக்கு ஸ்மார்ட் மீட்டர்", "power_"),
                 ("22 மாவட்டங்களில் கனமழை", "weather_"), ("ரேஷன் கடைகளில் கூடுதல் பச்சரிசி", "welfare_01"), ("அரசுப் பள்ளிகளில் முன்னாள் மாணவர் தினம்", "education_")):
        assert name(t).startswith(k), (t, name(t))
    assert len({name("டிஎன்பிஎஸ்சி அறிவிப்பு", f"RN-{i}") for i in range(4)}) == 4      # by turns
    assert np.topic_picture("இளைஞர் பலி", "RN-1", tmp_path) is None


def test_no_picture_never_stops_the_poster(monkeypatch, tmp_path):
    import requests

    def down(u, timeout=0):
        raise OSError("no network")
    monkeypatch.setattr(requests, "get", down)
    monkeypatch.setattr(np, "HERE", tmp_path)
    assert np.topic_picture("கனமழை எச்சரிக்கை", "RN-1", tmp_path) is None


def test_every_listed_picture_is_there():
    folder = ROOT / "poster" / "topic"
    if folder.exists():      # only in the Trichy repository
        assert {n + ".jpg" for _, v in np.TOPIC_PICS for n in v.split()} == {f.name for f in folder.glob("*.jpg")}

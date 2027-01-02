"""owner 21 Dec (insights of all 7 pages): (1) politics is dropped completely - judged on the headline by research_free/topicmix.py, a real crime /
accident / weather / civic / scheme story is judged by its real topic; (2) crime / accident / civic / weather get more of the day's places (shares 25 /
10 / 15 / 7 %), the weak topics keep a minimum; the count of a round and of the day never change; power cuts are outside the mix."""
import datetime
import json
import sys
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_free"))
sys.path.insert(0, str(ROOT / "poster"))
import learned       # noqa: E402
import topicmix      # noqa: E402

POLITICS = [
    "திமுக பொதுக்குழு கூட்டத்தில் ஸ்டாலின் பேச்சு",
    "அதிமுக ஆர்ப்பாட்டம்: 50 பேர் கைது",
    "தவெக வேட்பாளர் அறிவிப்பு: தேர்தல் பிரசாரம் தொடக்கம்",
    "உதயநிதி பேட்டி: கூட்டணி குறித்து கருத்து",
    "அமைச்சர் கண்டனம்: எதிர்க்கட்சி குற்றச்சாட்டுக்கு பதிலடி",
    "பாஜக நிர்வாகிகள் கூட்டம்: தொகுதிப் பங்கீடு",
    "எடப்பாடி பழனிசாமி கேள்வி: அரசு எப்போது பதில் சொல்லும்?",
]
NOT_POLITICS = [
    "அதிமுக நிர்வாகி சாலை விபத்தில் பலி",                    # real topic: accident
    "திமுக பிரமுகர் வெட்டிக்கொலை: 3 பேர் கைது",               # real topic: crime
    "அமைச்சர் திருச்சியில் புதிய பாலத்தை திறந்து வைத்தார்",      # civic / government work
    "எம்எல்ஏ குடிநீர் பணிகளை ஆய்வு செய்தார்",                   # civic
    "முதல்வர் புதிய திட்டத்தை தொடங்கி வைத்தார்",                # scheme
    "ஆட்சியர் தலைமையில் குறைதீர் கூட்டம்: 120 மனுக்கள்",         # collector
    "வாக்காளர் பட்டியல் சிறப்பு முகாம் நாளை",                  # government notice
    "திருச்சியில் கனமழை: பள்ளிகளுக்கு விடுமுறை",               # weather
    "திருச்சியில் நாளை மின்தடை: திமுக அலுவலக பகுதி",             # power cut
    "எடப்பாடி அருகே புதிய பேருந்து நிலையம் திறப்பு",             # a town called Edappadi
    "நகை பறிப்பு: வீடு புகுந்து மூதாட்டியை தாக்கிய கும்பல்",
]


SHARES = dict(topicmix.DEFAULTS, boost=dict(topicmix.DEFAULTS["boost"], crime=.10), day_total=15)      # the shares of 21 December to 2 January 2027; the config has none any more
DROP = dict(topicmix.DEFAULTS, drop=["politics"])      # the setting of 21-29 Dec, and again since 2 Jan 2027


@mock.patch.object(topicmix, "cfg", lambda: DROP)
class Politics(unittest.TestCase):
    def test_political_headlines_are_dropped(self):
        for t in POLITICS:
            self.assertTrue(topicmix.is_politics(t), t)
            self.assertTrue(topicmix.dropped(t), t)

    def test_real_topic_decides(self):
        for t in NOT_POLITICS:
            self.assertFalse(topicmix.is_politics(t), t)
            self.assertFalse(topicmix.dropped(t), t)

    def test_topic_label(self):
        self.assertEqual(learned.topic("அதிமுக நிர்வாகி சாலை விபத்தில் பலி"), "accident")
        self.assertEqual(learned.topic("திமுக பிரமுகர் வெட்டிக்கொலை: 3 பேர் கைது"), "crime")
        self.assertEqual(learned.topic("திமுக பொதுக்குழு கூட்டத்தில் ஸ்டாலின் பேச்சு"), "politics")
        self.assertEqual(learned.topic("எம்எல்ஏ குடிநீர் பணிகளை ஆய்வு செய்தார்"), "civic")
        self.assertEqual(learned.topic("திருச்சியில் நாளை மின்தடை: திமுக அலுவலக பகுதி"), "power_cut")

    def test_off_switch(self):
        with mock.patch.object(topicmix, "cfg", lambda: dict(topicmix.DEFAULTS, on=False)):
            self.assertFalse(topicmix.dropped(POLITICS[0]))
            self.assertEqual(topicmix.weight_adj("civic"), 0.0)

    def test_politics_is_never_a_must_topic(self):
        with mock.patch.object(learned, "load", lambda: {"must_topics": {"topics": ["politics", "crime"]}}):
            got = learned.must_topics()
        self.assertNotIn("politics", got)
        self.assertIn("crime", got)
        self.assertIn("power_cut", got)

    def test_config_keys(self):
        c = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))["topic_mix"]
        self.assertTrue(c["on"])
        self.assertEqual(c["drop"], ["politics"])      # owner 29 Dec: posted again; 2 Jan 2027: dropped again (Instagram blocked six in India)
        self.assertEqual((c["boost"], c["weak"], c["weak_min"], c["weight_adj"]), ({}, [], 0, {}))      # owner 2 Jan 2027: no share and no points for a kind of news


def pool(counts, day=datetime.datetime(2026, 12, 20, 6), spread_h=18):
    """the news waiting on a day: {topic: n} published over the 18 hours before midnight; scores fall with the index (a weak-topic news scores a little higher: the old order put it first)"""
    out, i = [], 0
    for t, n in counts.items():
        for k in range(n):
            out.append({"id": f"{t}{k}", "t": t, "score": 10 - k * 0.1 + (1.5 if t in topicmix.cfg()["weak"] else 0),
                        "published": day + datetime.timedelta(minutes=(i * 37) % (spread_h * 60))})
            i += 1
    return out


ROUNDS = ((0, 3), (4, 5), (8, 3), (12, 3), (16, 3), (20, 2))


def run_day(items, use_mix=True, adj=True):
    taken, chosen = set(), Counter()
    for rh, n in ROUNDS:
        at = datetime.datetime(2026, 12, 21) + datetime.timedelta(hours=rh)
        avail = [x for x in items if x["id"] not in taken and x["published"] <= at + datetime.timedelta(minutes=30)]
        w = lambda x: topicmix.weight_adj(x["t"]) if adj else 0.0
        avail.sort(key=lambda x: -(x["score"] + 3 * w(x)))
        if use_mix:
            avail, _ = topicmix.arrange(avail, n, chosen, lambda x: x["t"], lambda x: x["published"], sum(c for h, c in ROUNDS if h >= rh))
        for x in avail[:n]:
            taken.add(x["id"])
            chosen[x["t"]] += 1
    return chosen


@mock.patch.object(topicmix, "cfg", lambda: SHARES)
class Mix(unittest.TestCase):
    def test_places_never_change(self):
        items = pool({"crime": 12, "accident": 6, "civic": 9, "weather": 4, "other": 25, "temple": 6})
        for use_mix in (False, True):
            self.assertEqual(sum(run_day(items, use_mix).values()), 19)

    def test_ample_news_reaches_the_shares(self):
        items = pool({"crime": 12, "accident": 6, "civic": 9, "weather": 4, "other": 25, "poultry_agri": 5, "education": 5, "temple": 6, "jobs": 3})
        old = run_day(items, use_mix=False, adj=False)
        new = run_day(items)
        n = sum(new.values())
        sh = {t: new[t] / n for t in ("crime", "accident", "civic", "weather")}
        self.assertTrue(0.10 - 0.05 <= sh["crime"] <= 0.25)      # owner 31 Dec: crime news 2 a day at most (news_poster.crime_max)
        self.assertGreaterEqual(sh["accident"], 0.10 - 0.05)
        self.assertGreaterEqual(sh["civic"], 0.15 - 0.05)
        self.assertGreaterEqual(sh["weather"], 0.07 - 0.04)
        boost_new = sum(new[t] for t in ("crime", "accident", "civic", "weather"))
        boost_old = sum(old[t] for t in ("crime", "accident", "civic", "weather"))
        self.assertGreater(boost_new, boost_old)
        weak = sum(new[t] for t in topicmix.cfg()["weak"])
        self.assertGreaterEqual(weak, topicmix.cfg()["weak_min"])     # variety stays
        self.assertLess(weak, n * 0.5)                               # the weak topics no longer fill most places

    def test_ceiling(self):
        items = pool({"crime": 40, "other": 20})
        new = run_day(items)
        n = sum(new.values())
        self.assertLessEqual(new["crime"], int(0.25 * 1.5 * n) + 2)
        self.assertGreaterEqual(sum(new[t] for t in topicmix.cfg()["weak"]), topicmix.cfg()["weak_min"])

    def test_weak_minimum_even_when_boost_news_floods(self):
        items = pool({"crime": 15, "accident": 10, "civic": 15, "weather": 8, "temple": 2, "other": 2})
        new = run_day(items)
        self.assertGreaterEqual(sum(new[t] for t in topicmix.cfg()["weak"]), 2)

    def test_no_boost_news_the_weak_fill_the_places(self):
        items = pool({"other": 25, "temple": 5})
        new = run_day(items)
        self.assertEqual(sum(new.values()), 19)

    def test_boost_news_beats_weak_news_of_similar_freshness_but_not_a_much_older_one(self):
        now = datetime.datetime(2026, 12, 21, 12)
        weak = {"id": "w", "t": "other", "score": 20.0, "published": now}
        fresh = {"id": "c1", "t": "crime", "score": 1.0, "published": now - datetime.timedelta(hours=3)}
        old = {"id": "c2", "t": "crime", "score": 1.0, "published": now - datetime.timedelta(hours=14)}
        with mock.patch.object(topicmix, "cfg", lambda: dict(topicmix.DEFAULTS, weak_min=0)):
            out, _ = topicmix.arrange([weak, fresh], 1, Counter(), lambda x: x["t"], lambda x: x["published"], 20)
            self.assertEqual(out[0]["id"], "c1")      # a crime news wins the place although the weak one ranked far higher
            out, _ = topicmix.arrange([weak, old], 1, Counter(), lambda x: x["t"], lambda x: x["published"], 20)
            self.assertEqual(out[0]["id"], "w")       # but not when it is 14 hours older than the weak one

    def test_power_cuts_are_outside_the_mix(self):
        items = pool({"crime": 8, "other": 20})
        taken = Counter({"power_cut": 6})
        out, _ = topicmix.arrange(sorted(items, key=lambda x: -x["score"]), 3, taken, lambda x: x["t"], None, 19)
        self.assertEqual(len(out), len(items))
        self.assertEqual(out[0]["t"], "crime")

    def test_day_topics_from_rounds(self):
        rounds = {"2026-12-21_00": {"decided": {"ids": ["a", "b"], "topics": {"a": "crime", "b": "power_cut"}}},
                  "2026-12-20_20": {"decided": {"ids": ["c"], "topics": {"c": "civic"}}}}
        self.assertEqual(topicmix.day_topics_from_rounds(rounds, "2026-12-21"), Counter({"crime": 1}))

    def test_off_switch_keeps_the_given_order(self):
        items = pool({"crime": 5, "other": 10})
        order = sorted(items, key=lambda x: -x["score"])
        with mock.patch.object(topicmix, "cfg", lambda: dict(topicmix.DEFAULTS, on=False)):
            out, _ = topicmix.arrange(order, 5, Counter(), lambda x: x["t"])
        self.assertEqual([x["id"] for x in out], [x["id"] for x in order])


class Pipeline(unittest.TestCase):
    @mock.patch.object(topicmix, "cfg", lambda: DROP)
    def test_pick_drops_political_articles_before_anything_is_written(self):
        pick = __import__("pick") if (ROOT / "research_free" / "pick.py").exists() else None
        if pick is None:
            self.skipTest("no pick flow on this page")
        art = {"title": POLITICS[0], "text": "திருச்சி " * 80, "published": "", "url": "https://x.test/a"}
        with mock.patch.object(pick.allnews, "article_any", lambda u: dict(art)):
            item, why = pick.check_article({"url": "https://x.test/a"}, [])
        self.assertIsNone(item)
        self.assertTrue(why)      # 2 Jan 2027: politics is looked at last, so that only a real district news is shown in the 4 PM mail (test_politics_out_2jan.py)
        self.assertIn("politics", pick.auto_ok({"title": POLITICS[1], "url": ""}))
        self.assertNotIn("politics", pick.auto_ok({"title": NOT_POLITICS[0], "url": ""}))

    @mock.patch.object(topicmix, "cfg", lambda: DROP)
    def test_post_holds_political_rows_and_keeps_boost_news_out_of_the_carousel(self):
        import post
        self.assertIn("political", post.politics_hold({"headline_ta": POLITICS[0], "caption": ""}))
        self.assertEqual(post.politics_hold({"headline_ta": NOT_POLITICS[0]}), "")
        self.assertIn("political", post.politics_hold({"headline_ta": POLITICS[0], "notes": "manual link (started by hand)"}))      # 2 Jan 2027: a manual link is no way round
        self.assertTrue(post.is_boost_topic({"headline_ta": "சாலை விபத்தில் 2 பேர் பலி"}))
        self.assertTrue(post.is_boost_topic({"headline_ta": "குடிநீர் குழாய் உடைப்பு: மக்கள் அவதி"}))
        self.assertFalse(post.is_boost_topic({"headline_ta": "கோயிலில் திருவிழா தொடக்கம்"}))

    @mock.patch.object(topicmix, "cfg", lambda: DROP)
    def test_news_queue_page_never_writes_politics(self):
        import collect
        if not hasattr(collect, "never_written"):
            self.skipTest("this page's collector has no never_written (pick flow)")
        self.assertIn("politics", collect.never_written(POLITICS[0], ""))
        self.assertEqual(collect.never_written(NOT_POLITICS[0], ""), "")

    @mock.patch.object(topicmix, "cfg", lambda: SHARES)
    def test_weights_lift_civic_and_weather_and_lower_the_weak(self):
        for t_head, tp in (("குடிநீர் குழாய் உடைப்பு", "civic"), ("கனமழை எச்சரிக்கை", "weather")):
            self.assertEqual(learned.topic(t_head), tp)
            self.assertGreater(learned.mix_adj(tp), 0)
        self.assertLess(learned.mix_adj("temple"), 0)
        self.assertLess(learned.mix_adj("poultry_agri"), 0)

    def test_pick_order_inside_a_round_follows_the_mix(self):
        if not (ROOT / "research_free" / "pick.py").exists():
            self.skipTest("no pick flow on this page")
        import pick
        at = datetime.datetime(2026, 12, 21, 9, tzinfo=pick.IST)
        temple = {"id": "t", "title": "கோயிலில் திருவிழா தொடக்கம்", "score": 6.0, "published": at.isoformat()}
        civic = {"id": "c", "title": "குடிநீர் குழாய் உடைப்பு: மக்கள் அவதி", "score": 6.0, "published": at.isoformat()}
        self.assertGreater(pick.reach_score(civic, at)[0], pick.reach_score(temple, at)[0])
        with mock.patch.object(topicmix, "cfg", lambda: dict(topicmix.DEFAULTS, on=False)):
            self.assertLessEqual(pick.reach_score(civic, at)[0], pick.reach_score(temple, at)[0] + 3 * 0.8)      # without the mix the two were about level

    def test_extra_news_beyond_the_count_is_not_widened_by_the_mix(self):
        """the round's COUNT and the day's total must not grow: the mix weight is not part of the 'well-watched' test (EXTRA_WEIGHT)"""
        if not (ROOT / "research_free" / "pick.py").exists():
            self.skipTest("no pick flow on this page")
        d = {"topic_weight": {"civic": 0.2}, "topic_n": {"civic": 9}}
        self.assertEqual(learned.reach_weight("குடிநீர் குழாய் உடைப்பு", d)[0], 0.2)      # the measured insight weight, no mix added


if __name__ == "__main__":
    unittest.main()

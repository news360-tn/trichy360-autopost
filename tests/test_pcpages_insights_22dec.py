"""22 Dec: poster/insights.py also reads the per-reel insights of the power-cut pages (madurai / ranipet / kallakurichi) through the
Instagram-login API (pcpages._ig) into history.json with page = the page key. No network (HTTP is mocked), nothing real is written.
The engine / topic learning stays on the Trichy page only."""
import datetime
import importlib.util
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UTC = datetime.timezone.utc
NOW = datetime.datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
TOK = {"madurai": "tok-m", "ranipet": "tok-r", "kallakurichi": "tok-k"}


def media(prefix, n, hours_old, cap="செய்தி"):
    t = (NOW - datetime.timedelta(hours=hours_old)).strftime("%Y-%m-%dT%H:%M:%S+0000")
    return {"id": f"{prefix}{n}", "timestamp": t, "media_product_type": "REELS", "caption": cap}


def insights_answer(metric, views):
    return {"data": [{"name": m, "values": [{"value": views}]} for m in metric.split(",")]}


class Base(unittest.TestCase):
    def setUp(self):
        self.calls = []      # (host, path, token)
        self.learn_rows = []
        fake_post = types.ModuleType("post")
        fake_learned = types.ModuleType("learned")
        fake_learned.topic = lambda cap: "other"
        fake_learned.ENGINE_MIN_AGE_H = 48

        def learn(rows):
            self.learn_rows.extend(rows)
            return {"reels": len(rows)}
        fake_learned.learn = learn
        fake_learned.compute_must = lambda rows: {"topics": ["power_cut"], "n_rows": len(rows)}
        fake_learned.load = lambda: {}
        fake_pc = types.ModuleType("pcpages")
        fake_pc.ig_token = lambda key: os.environ.get("IG_TOKEN_" + key.upper(), "").strip()
        fake_pc.page_state = lambda key, c=None: ("live", "") if fake_pc.ig_token(key) else ("no secrets", "no token")
        self.pc_media = {}      # token -> media list
        self.pc_fail = set()

        def pc_ig(method, path, tok, **p):
            self.calls.append(("ig", path, tok))
            if tok in self.pc_fail:
                raise RuntimeError("Instagram media: token expired")
            if path == "me/media":
                return {"data": self.pc_media.get(tok, [])}
            if path.endswith("/insights"):
                return insights_answer(p["metric"], 700)
            raise RuntimeError("unexpected " + path)
        fake_pc._ig = pc_ig
        self.fake_pc = fake_pc
        self.tr_media = [media("T", i, 60 + i) for i in range(14)]

        def tr_ig(method, path, tok, **p):
            self.calls.append(("trichy", path, tok))
            if path == "U/media":
                return {"data": self.tr_media}
            if path == "U":
                return {"followers_count": 10, "media_count": 19}
            if path.endswith("/insights") and path.startswith("U/"):
                raise RuntimeError("no account insights in this test")
            return insights_answer(p["metric"], 500)
        fake_post.ig = tr_ig
        fake_post.bridge_get = lambda *a, **k: {"token": "tok-t"}
        fake_post.ig_account = lambda tok: ("U", "trichy")
        self.saved = {k: sys.modules.get(k) for k in ("post", "learned", "pcpages")}
        sys.modules.update(post=fake_post, learned=fake_learned, pcpages=fake_pc)
        spec = importlib.util.spec_from_file_location("insights_22dec", ROOT / "poster" / "insights.py")
        self.ins = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.ins)
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        (base / "poster" / "insights").mkdir(parents=True)
        (base / "research_free").mkdir()
        self.base = base
        self.ins.HERE = str(base / "poster")
        self.ins.HIST = str(base / "poster" / "insights" / "history.json")
        self.ins.ACCOUNT = str(base / "poster" / "insights" / "account.json")
        self.env = {k: os.environ.pop("IG_TOKEN_" + k.upper(), None) for k in TOK}

    def tearDown(self):
        for k, v in self.saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
        for k, v in self.env.items():
            os.environ.pop("IG_TOKEN_" + k.upper(), None)
            if v is not None:
                os.environ["IG_TOKEN_" + k.upper()] = v
        self.tmp.cleanup()

    def set_tokens(self, *pages):
        for p in pages:
            os.environ["IG_TOKEN_" + p.upper()] = TOK[p]
            self.pc_media[TOK[p]] = [media(p[0].upper(), i, 60 + i) for i in range(3)]

    def run_main(self):
        self.ins.main()
        hist = json.load(open(self.ins.HIST, encoding="utf-8"))
        learned = json.load(open(self.base / "research_free" / "learned.json", encoding="utf-8"))
        return hist, learned


class PcPagesInsights(Base):
    def test_pages_with_tokens_collected_with_their_page_key(self):
        self.set_tokens("madurai", "kallakurichi")
        hist, learned = self.run_main()
        pages = {}
        for h in hist.values():
            pages.setdefault(h["page"], []).append(h)
        self.assertEqual(len(pages["trichy"]), 14)
        self.assertEqual(len(pages["madurai"]), 3)
        self.assertEqual(len(pages["kallakurichi"]), 3)
        self.assertNotIn("ranipet", pages)
        row = pages["madurai"][0]
        for k in ("page", "t", "caption", "topic", "reach", "views", "saved", "shares", "total_interactions",
                  "ig_reels_avg_watch_time", "final", "read", "spr"):
            self.assertIn(k, row)
        self.assertEqual(row["views"], 700)
        # Instagram-login token of each page was used for its own reels only
        self.assertEqual({c[2] for c in self.calls if c[0] == "ig"}, {"tok-m", "tok-k"})
        self.assertTrue(all(c[2] == "tok-t" for c in self.calls if c[0] == "trichy"))

    def test_missing_token_is_skipped_silently(self):
        self.set_tokens("ranipet")
        hist, _ = self.run_main()
        self.assertEqual({h["page"] for h in hist.values()}, {"trichy", "ranipet"})
        self.assertFalse([c for c in self.calls if c[0] == "ig" and c[2] not in ("tok-r",)])

    def test_no_tokens_means_trichy_only(self):
        hist, _ = self.run_main()
        self.assertEqual({h["page"] for h in hist.values()}, {"trichy"})
        self.assertFalse([c for c in self.calls if c[0] == "ig"])

    def test_one_page_error_does_not_stop_trichy_or_other_pages(self):
        self.set_tokens("madurai", "ranipet", "kallakurichi")
        self.pc_fail.add("tok-m")
        hist, learned = self.run_main()
        pages = {h["page"] for h in hist.values()}
        self.assertEqual(pages, {"trichy", "ranipet", "kallakurichi"})
        self.assertEqual(learned["posts_measured"], 14)

    def test_collect_never_raises_even_if_pcpages_import_breaks(self):
        sys.modules["pcpages"] = None      # import raises ImportError
        hist = {}
        self.ins.collect_pcpages(hist)
        self.assertEqual(hist, {})


class EngineLearnsTrichyOnly(Base):
    def test_engine_and_weights_ignore_other_pages(self):
        self.set_tokens("madurai", "ranipet", "kallakurichi")
        for tok in TOK.values():      # plenty of pc reels, all old enough for the engine
            self.pc_media[tok] = [media("X" + tok, i, 100 + i) for i in range(5)]
        hist, learned = self.run_main()
        self.assertGreater(sum(1 for h in hist.values() if h["page"] != "trichy"), 0)
        self.assertTrue(self.learn_rows)
        self.assertEqual({r["page"] for r in self.learn_rows}, {"trichy"})
        self.assertEqual(learned["posts_measured"], 14)
        self.assertEqual(learned["must_topics"]["n_rows"], 14)


if __name__ == "__main__":
    unittest.main()

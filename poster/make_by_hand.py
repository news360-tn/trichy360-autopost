"""owner 31 Dec: a news the owner posts himself, in this page's own poster design and under the same rules as the automatic posts.
    python poster/make_by_hand.py story.json [picture.jpg]
story.json: page, headline, headline_en, place, category, source (the report's link), published, caption (headline, empty line, the whole news).
It checks the rules, draws 1 to 3 pages (1080x1440) and writes them with caption.txt and first_comment.txt into a folder beside the story file.
Nothing is posted and nothing is sent anywhere."""
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "research_free"), str(HERE.parent / "reel")]
os.environ.setdefault("DRY_RUN", "1")


def row_of(s):
    head = " ".join(str(s.get("headline") or "").split())
    cap = str(s.get("caption") or "").strip()
    body = cap[len(head):].strip() if cap.startswith(head) else cap
    if "📰 முழு விவரம்:" not in cap:      # the poster takes its points from this part
        cap = f"{head}\n\n📰 முழு விவரம்:\n{body}"
    return {"story_id": "HAND-" + str(s.get("no") or "1"), "headline_ta": head, "headline_en": str(s.get("headline_en") or ""), "category": str(s.get("category") or ""),
            "location": str(s.get("place") or ""), "source": str(s.get("source") or "").strip(), "published": str(s.get("published") or ""),
            "caption": cap if cap.startswith(head) else head + "\n\n" + cap, "reel_script": "", "slides_spec": json.dumps({"loc": str(s.get("place") or "")}, ensure_ascii=False)}


def problems(row, article=""):
    """[why this news must not go out like this]"""
    import known_issues
    import legal
    import pocso
    out = []
    body = row["caption"].partition("\n")[2].strip()
    if not row["source"].startswith("http"):
        out.append("source: the link of the paper's report is missing")
    if len(body) < 120:
        out.append("caption: the whole news is missing (only a headline is not enough)")
    if (legal.suicide_article(row["headline_ta"], body, row["source"]) or legal.suicide_article("", article)) and not legal.police_told(f"{body}\n{article}"):
        out.append("a suicide news is posted only when the report tells of the police (a case, an information or an inquiry)")
    if "தற்கொலை" in row["headline_ta"] and legal.neutral_suicide({"headline_ta": row["headline_ta"]})["headline_ta"] != row["headline_ta"]:
        out.append("headline: write உயிரிழப்பு, not தற்கொலை, and never how it happened")
    d = {"tamil_headline": row["headline_ta"], "caption": row["caption"], "reel_script": body, "category": row["category"], "location": row["location"], "slides_spec": {}}
    out += pocso.problems(d, article)
    out += [f"{i}: {w}" if isinstance(w, str) else str(i) for i, w in known_issues.problems(dict(row, reel_script=body))]
    import rulegate      # owner 2 Jan 2027: the same last check as the automatic posts
    same = rulegate.copied(dict(row, reel_script=body), article)
    if same:
        out.append(f"the paper's own sentence, write it in your own words: {same[:120]}")
    got = rulegate.of(post_politics(row))
    if got:
        out.append("politics: " + got["ta"])
    return list(dict.fromkeys(out))


def post_politics(row):
    import post
    return post.politics_hold(row)


def main(argv):
    if not argv:
        sys.exit(__doc__)
    f = Path(argv[0]).expanduser().resolve()
    s = json.loads(f.read_text(encoding="utf-8"))
    import newsposter
    import post
    page = str(s.get("page") or post.PAGE)
    if page != post.PAGE and page in getattr(post, "PAGES", ()):
        post.PAGE = page
    row = row_of(s)
    try:
        import allnews
        article = allnews.article_any(row["source"]).get("text") or ""
    except Exception:
        article = ""
    bad = problems(row, article)
    if bad:
        print("NOT MADE - correct this first:")
        for b in bad:
            print(" -", b)
        return 1
    import learned
    out = f.with_suffix("")
    out.mkdir(exist_ok=True)
    cap = post.final_caption(row)
    c = newsposter.content(row["headline_ta"], cap, row["location"], newsposter.date_of(cap, "") or post.news_day(row), row["story_id"], row["category"],
                           learned.topic(row["headline_ta"]), None, page=page, paper=post.poster_paper(row))
    pic, own = (Path(argv[1]).expanduser(), True) if len(argv) > 1 else (newsposter.topic_picture(row["headline_ta"], row["story_id"] + row["headline_ta"], out), False)
    if pic:
        c["pic"], c["oy"] = newsposter.photo(pic)
        c["ai"] = not own
    with tempfile.TemporaryDirectory() as tmp:
        for i, j in enumerate(newsposter.render(c, Path(tmp) / "poster"), 1):
            (out / f"page{i}.jpg").write_bytes(Path(j).read_bytes())
    (out / "caption.txt").write_text(cap, encoding="utf-8")
    import daylist
    com = post.source_comment(row)
    if com and post.link_known(row):      # owner 31 Dec, evening: who comments LINK under a post made by hand gets its link too (poster/linkdm.py finds it by this number)
        com += f"\n\nRef: {daylist.key_of(row['source'])[:8]}"
    (out / "first_comment.txt").write_text(com, encoding="utf-8")
    for p in out.glob("topic_*"):      # the picture is already on page 1
        p.unlink()
    print("made:", out)
    for p in sorted(out.glob("*")):
        print("  ", p.name)
    print("Post it with the AI label ON, at least 15 minutes after the page's last post.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

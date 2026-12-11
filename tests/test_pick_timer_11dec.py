"""owner 11 Dec (GitHub safety): with the posting timer on, a pick round does not wait up to 2.5 hours on a GitHub machine for its
news to be posted; the next round checks it (and still fails loudly). Without the timer the old 2.5-hour check runs as before."""
import os, sys, pathlib, datetime as dt
ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = (ROOT / ".github/workflows/pick.yml").read_text(encoding="utf-8")


def test_verify_step_skips_the_wait_when_the_timer_is_on():
    step = WF[WF.index("Check that EVERY picked news"):WF.index("- name: Save logs and state")]
    assert step.index('if [ "$TIMER_ON" = "1" ]') < step.index("sleep 300")
    assert 'display_title == \\"Post (timer)\\"' in step


def test_next_round_checks_the_last_one_and_fails_loudly():
    first = WF.index("Did the last round post every picked news?")
    assert first < WF.index("Collect and e-mail the list")
    assert "VERIFY_MIN_AGE_MIN=100" in WF and "PREV_UNPOSTED=1" in WF
    assert 'if [ "${PREV_UNPOSTED:-}" = "1" ]' in WF[WF.index("Fail loudly if the writer crashed"):]


def test_a_new_round_is_not_judged(monkeypatch):
    sys.path.insert(0, str(ROOT / "research_free"))
    import pick
    t = pick.now()
    st = {"rounds": {"r1": {"decided": {"ids": ["a"], "at": (t - dt.timedelta(minutes=30)).isoformat()}}}}
    monkeypatch.setattr(pick, "load_state", lambda: st)
    monkeypatch.setattr(pick, "current_round", lambda s: ("r1", st["rounds"]["r1"]))
    monkeypatch.setattr(pick, "bridge_get", lambda a: (_ for _ in ()).throw(AssertionError("must not ask the bridge")))
    monkeypatch.setenv("VERIFY_MIN_AGE_MIN", "100")
    assert pick.cmd_verify() == 0

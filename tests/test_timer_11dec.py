"""owner 11 Dec (GitHub safety): a posting run started by the Apps Script timer never waits on a GitHub machine and never
starts the next run; without a live timer run in 20 minutes the old self-starting chain runs exactly as before"""
from pathlib import Path
import yaml

WF = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "post.yml"


def test_timer_input_and_run_name():
    y = yaml.safe_load(WF.read_text(encoding="utf-8"))
    assert "timer" in y[True]["workflow_dispatch"]["inputs"]
    rn = y["run-name"]
    assert "'Post (timer)'" in rn and "inputs.dry_run == false" in rn and "inputs.prebuild == false" in rn


def test_again_job_timer_mode_first_then_the_old_chain():
    s = WF.read_text(encoding="utf-8")
    again = s[s.index("\n  again:"):]
    t = again.index('if [ "$TIMER_ON" = "1" ]; then python3 poster/watchdog.py')
    assert t < again.index("sleep 420") < again.index("dispatches")
    assert 'display_title == \\"Post (timer)\\"' in again and '-20 min' in again


def test_continue_job_skips_its_wait_when_the_timer_is_on():
    s = WF.read_text(encoding="utf-8")
    if "\n  continue:" not in s:
        return
    cont = s[s.index("\n  continue:"):s.index("\n  post:")]
    assert cont.index('if [ "$TIMER_ON" = "1" ]') < cont.index("sleep 240")

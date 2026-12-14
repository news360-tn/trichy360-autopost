"""owner 14 Dec: saved state is never silently lost.
Two runs saving the same JSON state file at once: `git pull --rebase -X theirs` kept only the replayed (local) hunk, so
the other run's record (a Facebook / YouTube post, a queued news) vanished, and a failed push still looked green.
tools/json_merge.py merges such files key by key; tools/push_state.sh retries and reports '::error::state not saved'.
Also: workflow inputs never go straight into a script, and .env / keys are never committed."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import json_merge      # noqa: E402

M = json_merge._MISSING
WF = ROOT / ".github" / "workflows"


class Merge(unittest.TestCase):
    def test_both_sides_added_keys_are_kept(self):
        o = {"sent": {"x": 1}}
        self.assertEqual(json_merge.merge(o, {"sent": {"x": 1, "r": 2}}, {"sent": {"x": 1, "l": 3}}),
                         {"sent": {"x": 1, "r": 2, "l": 3}})

    def test_delete_on_one_side_is_kept_when_other_did_not_change_it(self):
        o = {"a": 1, "b": 2}
        self.assertEqual(json_merge.merge(o, {"a": 1, "b": 2, "c": 3}, {"a": 1}), {"a": 1, "c": 3})
        self.assertEqual(json_merge.merge(o, {"b": 2}, {"a": 1, "b": 2, "d": 4}), {"b": 2, "d": 4})

    def test_delete_against_change_keeps_the_data(self):
        self.assertEqual(json_merge.merge({"a": 1}, {"a": 5}, {}), {"a": 5})

    def test_id_lists_are_a_union_in_order(self):
        o = ["RN-1", "RN-2"]
        self.assertEqual(json_merge.merge(o, ["RN-1", "RN-2", "RN-3"], ["RN-1", "RN-2", "RN-4"]),
                         ["RN-1", "RN-2", "RN-3", "RN-4"])
        self.assertEqual(json_merge.merge(o, ["RN-2", "RN-3"], ["RN-1", "RN-2", "RN-4"]), ["RN-2", "RN-3", "RN-4"])

    def test_record_lists_union(self):
        o = {"uploads": [{"ig": "1"}]}
        r = json_merge.merge(o, {"uploads": [{"ig": "1"}, {"ig": "2"}]}, {"uploads": [{"ig": "1"}, {"ig": "3"}]})
        self.assertEqual(r, {"uploads": [{"ig": "1"}, {"ig": "2"}, {"ig": "3"}]})

    def test_true_clash_newer_time_else_local(self):
        o = {"write": "2026-12-14T10:00:00+00:00", "n": 1}
        a = {"write": "2026-12-14T11:11:20+00:00", "n": 2}
        b = {"write": "2026-12-14T11:05:00+00:00", "n": 3}
        self.assertEqual(json_merge.merge(o, a, b), {"write": "2026-12-14T11:11:20+00:00", "n": 3})

    def test_no_base_both_added(self):
        self.assertEqual(json_merge.merge(M, {"a": 1}, {"b": 2}), {"a": 1, "b": 2})

    def test_layout_kept(self):
        t = '{\n "a": "\\u0b95"\n}\n'
        self.assertEqual(json_merge.dumps_like({"a": "\u0b95", "b": 1}, t), '{\n "a": "\\u0b95",\n "b": 1\n}\n')
        self.assertEqual(json_merge.dumps_like({"a": "\u0b95"}, '{"a": "\u0b95"}'), '{"a": "\u0b95"}')


GITENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@x"}


def git(cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env={**os.environ, **GITENV})
    if check and r.returncode:
        raise AssertionError(f"git {' '.join(args)}: {r.stdout}{r.stderr}")
    return r


@unittest.skipUnless(shutil.which("git"), "git needed")
class ConcurrentSave(unittest.TestCase):
    """A scratch remote and two runs: run 1 saves first, run 2 saves the same file from the older commit."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.env = {**os.environ, **GITENV, "RUNNER_TEMP": str(self.tmp), "GITHUB_ENV": str(self.tmp / "env")}
        self.remote = self.tmp / "remote.git"
        git(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.remote))
        seed = self.tmp / "seed"
        git(self.tmp, "clone", "-q", str(self.remote), str(seed))
        git(seed, "symbolic-ref", "HEAD", "refs/heads/main")
        (seed / "tools").mkdir()
        for f in ("json_merge.py", "push_state.sh"):
            shutil.copy(ROOT / "tools" / f, seed / "tools" / f)
        shutil.copy(ROOT / ".gitattributes", seed / ".gitattributes")
        (seed / "poster" / "fb_posted").mkdir(parents=True)
        self.state = "poster/fb_posted/_combined_email.json"
        (seed / self.state).write_text('{"sent": {"coimbatore:RN-1": {"fb": true}}}\n')
        git(seed, "add", "-A")
        git(seed, "commit", "-qm", "seed")
        git(seed, "push", "-q", "origin", "main")
        self.run1, self.run2 = self.tmp / "run1", self.tmp / "run2"
        for d in (self.run1, self.run2):
            git(self.tmp, "clone", "-q", str(self.remote), str(d))

    def save(self, d, key, script=True, tries="2"):
        p = d / self.state
        data = json.loads(p.read_text())
        data["sent"][key] = {"fb": True}
        p.write_text(json.dumps(data) + "\n")
        git(d, "add", self.state)
        git(d, "commit", "-qm", f"facebook {key}")
        if script:
            return subprocess.run(["bash", "tools/push_state.sh", tries], cwd=d, capture_output=True, text=True,
                                  env=self.env)
        old = ("for i in 1 2 3; do git pull -q --rebase -X theirs --autostash && git push -q && break; "
               "git rebase --abort 2>/dev/null || true; sleep 1; done")
        return subprocess.run(["bash", "-c", old], cwd=d, capture_output=True, text=True, env=self.env)

    def remote_state(self):
        return json.loads(git(self.run1, "show", f"origin/main:{self.state}").stdout)["sent"]

    def test_old_loop_lost_the_other_runs_record(self):
        self.save(self.run1, "coimbatore:RN-2", script=False)
        self.save(self.run2, "coimbatore:RN-3", script=False)
        git(self.run1, "fetch", "-q")
        self.assertNotIn("coimbatore:RN-2", self.remote_state())      # the bug: run 1's record was dropped

    def test_both_runs_records_survive(self):
        r1 = self.save(self.run1, "coimbatore:RN-2")
        self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
        r2 = self.save(self.run2, "coimbatore:RN-3")
        self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
        git(self.run1, "fetch", "-q")
        self.assertEqual(set(self.remote_state()), {"coimbatore:RN-1", "coimbatore:RN-2", "coimbatore:RN-3"})

    def test_failed_save_is_loud(self):
        hook = self.remote / "hooks" / "pre-receive"
        hook.write_text("#!/bin/sh\necho \"cannot lock ref 'refs/heads/main'\" >&2\nexit 1\n")
        hook.chmod(0o755)
        r = self.save(self.run2, "coimbatore:RN-3", tries="1")
        self.assertEqual(r.returncode, 1)
        self.assertIn(f"::error::state not saved: {self.state}", r.stdout)
        self.assertIn("STATE_NOT_SAVED=", (self.tmp / "env").read_text())

    def test_nothing_committed_is_fine(self):
        r = subprocess.run(["bash", "tools/push_state.sh"], cwd=self.run1, capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode, 0)


def run_blocks(text):
    """Every run: script body of a workflow file."""
    lines, out, i = text.splitlines(), [], 0
    while i < len(lines):
        m = re.match(r"^(\s*)(?:- )?run:\s*(.*)$", lines[i])
        if m:
            ind, rest = len(m.group(1)), m.group(2)
            if rest.startswith("|") or rest.startswith(">"):
                body, i = [], i + 1
                while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > ind):
                    body.append(lines[i])
                    i += 1
                out.append("\n".join(body))
                continue
            out.append(rest)
        i += 1
    return out


class Workflows(unittest.TestCase):
    def test_no_bare_rebase_loops_left(self):
        for f in WF.glob("*.yml"):
            for b in run_blocks(f.read_text()):
                self.assertNotRegex(b, r"git pull[^\n]*--rebase", f"{f.name}: save with bash tools/push_state.sh")

    def test_a_failed_save_fails_the_job_at_its_end(self):
        for f in WF.glob("*.yml"):
            t = f.read_text()
            if "tools/push_state.sh" in t:
                jobs = re.split(r"\n  (?=[A-Za-z_][\w-]*:\s*(?:#.*)?\n)", t.split("\njobs:\n", 1)[1])
                for j in jobs:
                    if "tools/push_state.sh" in j:
                        self.assertIn("env.STATE_NOT_SAVED != ''", j, f"{f.name}: {j.split(':')[0]}")

    def test_inputs_never_inside_a_script(self):
        for f in WF.glob("*.yml"):
            for b in run_blocks(f.read_text()):
                self.assertNotRegex(b, r"\$\{\{\s*(inputs\.|github\.event\.inputs)", f"{f.name}: pass inputs via env:")

    def test_every_workflow_has_permissions(self):
        for f in WF.glob("*.yml"):
            self.assertRegex(f.read_text(), r"(?m)^\s*permissions:", f.name)

    def test_post_records_saved_even_after_a_slow_check(self):
        t = (WF / "post.yml").read_text()
        check = t.split("\n  check:\n", 1)[1].split("\n  continue:", 1)[0].split("\n  post:", 1)[0]
        self.assertIn("Save the posting records", check)
        save = check.split("Save the posting records", 1)[1]
        self.assertIn("if: always()", save.split("run:", 1)[0])
        self.assertIn("poster/fb_posted", save)
        self.assertIn("poster/yt_uploaded", save)
        job = int(re.search(r"timeout-minutes: (\d+)", check).group(1))
        steps = sum(int(x) for x in re.findall(r"\n        timeout-minutes: (\d+)", check))
        self.assertLessEqual(steps, job, "the steps' own limits must fit inside the job limit")


class Secrets(unittest.TestCase):
    def test_env_and_keys_ignored(self):
        lines = (ROOT / ".gitignore").read_text().split()
        for p in (".env", ".env.*", "*.pem", "credentials*.json"):
            self.assertIn(p, lines)


if __name__ == "__main__":
    unittest.main()

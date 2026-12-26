"""26 Dec: tools/commit_names.py - only the project's own names on the commits of a push"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("commit_names", ROOT / "tools" / "commit_names.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


def commit(author, committer=None, **kw):
    return dict({"id": "a" * 40, "author": {"name": author}, "committer": {"name": committer or author}}, **kw)


def test_our_names_pass():
    assert M.wrong({"commits": [commit("news360-tn"), commit("news360-bot"), commit("autopost"), commit("news360-tn", "GitHub")]}) == []


def test_another_name_is_reported():
    assert M.wrong({"commits": [commit("news360-tn"), commit("someone")]}) == [("a" * 10, "author", "someone"), ("a" * 10, "committer", "someone")]
    assert M.wrong({"commits": [commit("GitHub")]}) == [("a" * 10, "author", "GitHub")]


def test_manual_run_pull_request_and_old_commits():
    assert M.wrong({}) == [] and M.wrong(None) == [] and M.wrong({"commits": None}) == []
    assert M.wrong({"commits": [commit("someone", distinct=False)]}) == []


def test_the_workflow_runs_it():
    assert "python tools/commit_names.py" in (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")

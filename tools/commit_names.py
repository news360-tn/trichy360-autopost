"""26 Dec: every commit pushed to this repository carries only the project's own names (PROJECT_CONTEXT.md, row Privacy). Run by tests.yml: it
reads the commits of THIS push from GitHub's event file (no history is downloaded), so older commits are never checked again.
A manual run or a pull request has no commit list - then there is nothing to check."""
import json
import os
import sys

ALLOWED = {"news360-tn", "news360-bot", "autopost"}
COMMITTERS = ALLOWED | {"GitHub"}      # "GitHub" = a merge / edit made on the website by one of the names above


def wrong(event):
    """[(short id, role, name)] of the new commits whose author or committer is not one of our names"""
    out = []
    for c in (event or {}).get("commits") or []:
        if c.get("distinct") is False:      # already in the repository on another branch
            continue
        for role, names in (("author", ALLOWED), ("committer", COMMITTERS)):
            name = str((c.get(role) or {}).get("name") or "")
            if name not in names:
                out.append((str(c.get("id") or "")[:10], role, name or "(empty)"))
    return out


def main():
    path = os.environ.get("GITHUB_EVENT_PATH", "")
    if not path or not os.path.exists(path):
        print("no event file - nothing to check")
        return 0
    with open(path, encoding="utf-8") as f:
        bad = wrong(json.load(f))
    for sha, role, name in bad:
        print(f"::error::commit {sha}: {role} is '{name}' - set git user.name to the project account before committing")
    print(f"commit names: {len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

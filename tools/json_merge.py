#!/usr/bin/env python3
"""Git merge driver for the bot's JSON state files (owner 14 Dec).

Two workflow runs often save the same state file (queue.json, fb_posted records, _tries_*.json ...) at the same moment.
`git pull --rebase -X theirs` then kept only one side of a clashing hunk, so the other run's records were lost
(and a post could go out twice). This driver merges the two versions key by key instead:

- objects: union of keys, merged recursively; a key added on either side is kept; a key removed on one side is
  removed only when the other side did not change it
- lists: union in order (the lists are sets of ids / records); an item removed on one side stays removed
- a real clash of two plain values: the newer ISO time if both are times, else the replayed (local) commit's value

Registered by tools/push_state.sh:  git config merge.jsonmerge.driver "python3 json_merge.py %O %A %B"
and used for the state paths listed in .gitattributes. In a rebase %A is the remote (upstream) version and %B is the
local commit being replayed; the result is written to %A. A file that is not valid JSON falls back to the old
behaviour (git merge-file --theirs), so a save never stops on it.
"""
import json
import re
import subprocess
import sys

_MISSING = object()
_ISO = re.compile(r"^\d{4}-\d\d-\d\d[T ]\d\d:\d\d")


def _key(v):
    """Hashable identity of a list item (records are compared by their whole content)."""
    try:
        return json.dumps(v, sort_keys=True, ensure_ascii=False)
    except (TypeError, ValueError):
        return repr(v)


def _pick(a, b):
    """True clash of two values: the newer time, else the local (replayed) one."""
    if isinstance(a, str) and isinstance(b, str) and _ISO.match(a) and _ISO.match(b):
        return max(a, b)
    return b


def _merge_lists(o, a, b):
    o = o if isinstance(o, list) else []
    ko, ka, kb = {_key(x) for x in o}, {_key(x) for x in a}, {_key(x) for x in b}
    out, seen = [], set()
    for x in a:                      # remote order first, minus what the local side removed
        k = _key(x)
        if k in ko and k not in kb:
            continue
        if k not in seen:
            seen.add(k)
            out.append(x)
    for x in b:                      # then the local side's additions, unless the remote side removed them
        k = _key(x)
        if k in seen or (k in ko and k not in ka):
            continue
        seen.add(k)
        out.append(x)
    return out


def merge(o, a, b):
    """3-way merge: o = common ancestor (or _MISSING), a = remote side, b = local side."""
    if a == b:
        return a
    if o is not _MISSING and a == o:
        return b
    if o is not _MISSING and b == o:
        return a
    if isinstance(a, dict) and isinstance(b, dict):
        base = o if isinstance(o, dict) else {}
        out = {}
        for k in list(a) + [k for k in b if k not in a]:
            ina, inb, ino = k in a, k in b, k in base
            if ina and inb:
                out[k] = merge(base.get(k, _MISSING), a[k], b[k])
            elif ina:                # missing on the local side
                if ino and a[k] == base[k]:
                    continue         # the local side removed it, the remote side did not touch it
                out[k] = a[k]        # added on the remote side (or changed there - keep the data)
            else:
                if ino and b[k] == base[k]:
                    continue         # the remote side removed it
                out[k] = b[k]
        return out
    if isinstance(a, list) and isinstance(b, list):
        return _merge_lists(o, a, b)
    return _pick(a, b)


def _load(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if not text.strip():
        return _MISSING, text
    return json.loads(text), text


def _style(text):
    """Keep the file's own layout (indent, escaped or plain Tamil, final newline)."""
    indent = None
    for line in text.splitlines()[1:]:
        m = re.match(r"^( +|\t+)\S", line)
        if m:
            indent = m.group(1) if m.group(1).startswith("\t") else len(m.group(1))
            break
    ascii_only = all(ord(c) < 128 for c in text)
    return indent, ascii_only, text.endswith("\n")


def dumps_like(value, text):
    indent, ascii_only, nl = _style(text)
    out = json.dumps(value, indent=indent, ensure_ascii=ascii_only)
    return out + ("\n" if nl else "")


def main(argv):
    if len(argv) != 4:
        print("usage: json_merge.py BASE CURRENT OTHER", file=sys.stderr)
        return 2
    po, pa, pb = argv[1:]
    try:
        o, _ = _load(po)
        a, ta = _load(pa)
        b, tb = _load(pb)
        if a is _MISSING or b is _MISSING:
            raise ValueError("empty side")
        result = merge(o, a, b)
        with open(pa, "w", encoding="utf-8") as f:
            f.write(dumps_like(result, ta if ta.strip() else tb))
        return 0
    except Exception as e:  # not JSON (or a broken file): the old text merge, local hunks win
        print(f"json_merge: {pa}: {e} - text merge instead", file=sys.stderr)
        return 0 if subprocess.call(["git", "merge-file", "-q", "--theirs", pa, po, pb]) == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

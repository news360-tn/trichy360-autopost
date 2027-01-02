"""owner 2 Jan 2027 (review): the repository and its logs are public, so an error is printed and saved without the query of an address and without any key.
Importing this module cleans every error of `requests` at its source: whatever prints or saves str(error), or a traceback, is safe. `clean` does the same for any
other text (an answer of a server that repeats what it was sent). Every file that imports requests imports this one too (tests/test_link_review_2jan.py)."""
import functools
import re

import requests

_QUERY = re.compile(r"((?:https?://|url: /)[^\s?'\"<>]*)\?[^\s'\"<>]*")      # the address stays, everything after the ? goes
_PAIR = re.compile(r"\b((?:access_|refresh_|id_|page_)?token|api_?key|client_secret|app_secret|appsecret_proof|secret|signature|password|key)=[^\s&'\"<>)]+", re.I)
_QUOTED = re.compile(r"(['\"](?:access_|refresh_|id_)?token['\"]\s*:\s*['\"])[^'\"]+", re.I)
_LOGIN = re.compile(r"(https?://)[^\s/@'\"]+@")
# the forms of the keys we use: Instagram / Facebook, Google, GitHub, and 'Bearer ...'
_TOKEN = re.compile(r"(?<![A-Za-z0-9])(?:IG[A-Z]{2}|EAA)[A-Za-z0-9_%.\-]{8,}|ya29\.[A-Za-z0-9_\-]+|AIza[A-Za-z0-9_\-]{8,}|gh[opsu]_[A-Za-z0-9]{8,}|github_pat_\w+|(?<=Bearer )[A-Za-z0-9_\-.]{8,}")


def clean(text):
    """the text without the query of an address, a token or a key"""
    t = _LOGIN.sub(r"\1", str(text))
    t = _QUERY.sub(r"\1", t)
    t = _PAIR.sub(r"\1=#", t)
    return _TOKEN.sub("#", _QUOTED.sub(r"\1#", t))


def _cleaned(fn):
    @functools.wraps(fn)
    def call(*a, **k):
        try:
            return fn(*a, **k)
        except requests.exceptions.RequestException as e:
            e.args = (clean(e),)
            raise e from None      # the error below it has the whole address too
    call.cleaned = True
    return call


def install():
    for owner, name in ((requests.sessions.Session, "request"), (requests.models.Response, "raise_for_status")):
        if not getattr(getattr(owner, name), "cleaned", False):
            setattr(owner, name, _cleaned(getattr(owner, name)))


install()

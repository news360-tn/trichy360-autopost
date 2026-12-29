"""owner 27 Dec (paid AI credit used up in days: 88% of the paid calls were power cuts, 823 paid rewrites and only 23 of them came back clean):
a problem that OUR OWN CODE puts right is never sent back to the paid writer. settle() repairs the draft and returns the problems that are
really left - facts, numbers, missing keys, legal / POCSO, other-script letters, 'talks about the article' are never touched here, they are
rewritten and fact-checked as before."""
import copy
import re

# what cutshare.apply writes itself for a power cut: the headline / cover lines, the place on the cover, the whole voice
CUT_FORMAT = re.compile(r"sentence 1 \(one-line story\)|reel_script sentence 1 |slides_spec\.loc '|hl[12] is \d+ characters|hl1 \(the first headline|place opening:")
CUT_VOICE = re.compile(r"sentence 1 \(one-line story\)|reel_script sentence 1 ")


def _day_of(art):
    """the day the article's day words are counted from (daynote.base)"""
    try:
        import daynote
        return daynote.base(art)
    except Exception:
        return art.get("published")


def _kind(e):
    m = CUT_FORMAT.match(str(e))
    return m.group(0) if m else ""


def _is_cut(d):
    try:
        import cutshare
        return bool(cutshare.is_cut(d))
    except Exception:
        return False


def cut_left(d, errs, article, published=None):
    """the problems of a power-cut draft that are still there after our own power-cut form (tried on a copy; the draft is not changed)"""
    if not any(_kind(e) for e in errs):
        return errs
    try:
        import cutshare
        from validate import validate
        probe = copy.deepcopy(d)
        done = cutshare.apply(probe) or []
        if not done:
            return errs      # the code changed nothing: every problem stays
        after = {_kind(x) for x in validate(probe, article, published=published)}
    except Exception as e:
        print("power-cut form not tried on the draft:", str(e)[:120])
        return errs
    voice = "voice (owner form)" in done      # the owner's own voice form (14 Dec): its first sentence is the owner's, whatever its length
    return [e for e in errs if not _kind(e) or not (_kind(e) not in after or (voice and CUT_VOICE.match(str(e))))]


def settle(d, errs, art):
    """repair in place what code can repair; returns the problems left for the writer. Any failure here = the problems unchanged"""
    errs = list(errs or [])
    if not errs or not isinstance(d, dict):
        return errs
    try:
        import run
        import validate as V
        errs = run.hl1_finished((d, "", errs, 0))[2]
        if any(str(e).startswith(V.LEAD_PREFIX) for e in errs):
            print("place opening fixed:", V.fix_lead_places(d))
            errs = [e for e in errs if not str(e).startswith(V.LEAD_PREFIX)]
        if _is_cut(d):
            errs = cut_left(d, errs, f"{art.get('text') or ''} {art.get('title') or ''}", _day_of(art))
    except Exception as e:
        print("draft not repaired by code:", str(e)[:120])
    return errs

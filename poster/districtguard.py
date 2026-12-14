"""owner 11 Dec (source audit: Tirupur RN-609 was a Tenkasi camp, Erode RN-640 an Ulundurpet crash): the last district check before
posting, also for picked / manual-link news. The same file on all 7 pages.

  1. the paper filed the article under ANOTHER district (dinakaran.com/district/tirunelveli-...) and the headline / location names none of
     our places as a whole word ('கடையநல்லூர்' contains 'நல்லூர்', a Tirupur town - that is not our place) -> held
  2. the article is not on our district's own page, the headline names none of our places, and the caption's first line / the location
     names a town of another district -> held (the story's main place is elsewhere)

Only a SPECIFIC other district holds a story: news with no place at all (state-wide news the owner picks) is not held here."""
import re
import sys
from pathlib import Path

TAMIL = re.compile(r"[஀-௿]")


def _allnews():
    p = str(Path(__file__).resolve().parent.parent / "research_free")
    if p not in sys.path:
        sys.path.insert(0, p)
    import allnews
    return allnews


PREFIX = re.compile(r"(?:கீழ்|மேல்|கீழ|மேல|புது|பழைய|தென்|வட|சின்ன|பெரிய)\s*$")      # கீழ்பவானி (Lower Bhavani) is still Bhavani's


def _whole(p, t):
    for m in re.finditer(re.escape(p), t):
        if m.start() == 0 or not TAMIL.match(t[m.start() - 1]) or PREFIX.search(t[max(0, m.start() - 6):m.start()]):
            return True
    return False


def own_place(t, A=None):
    """the text names one of OUR district's places as a whole word (or the district / city name itself)"""
    A = A or _allnews()
    t = str(t or "")
    if not t or not A.has_place(t):
        return False
    ps = list(A.places_in(t))
    if not ps:
        return True      # the district / city name itself
    return any(_whole(p, t) or p not in t for p in ps)      # a short form (ப.வேலூர்) is trusted


def other_place(t, A=None):
    """the text names a town / district of ANOTHER district (state-wide words alone are not enough)"""
    A = A or _allnews()
    t = str(t or "")
    if not t:
        return False
    t = A._no_city_roads(t) if hasattr(A, "_no_city_roads") else t
    if any(f in t for w in getattr(A, "OTHER_PLACES", ()) for f in A._forms(w)):
        return True
    low = t.lower()
    return any(re.search(r"(?<![a-z])" + re.escape(w.lower()) + r"(?![a-z])", low)
               for w in getattr(A, "OTHER_EN", ()))


def wrong_district(row, ours):
    """'' or why this story is another district's news.

    The article's actual dateline/location outranks a newspaper section and a road name
    in the headline. A city road named after another town is not the event location.
    """
    try:
        A = _allnews()
        src = str(row.get("source") or "").strip()
        head, loc = str(row.get("headline_ta") or ""), str(row.get("location") or "")
        cap0 = next((l for l in str(row.get("caption") or "").split("\n") if l.strip()), "")
        d = (A.url_district(src) or "").lower() if src.startswith("http") else ""

        spec_loc = ""
        try:
            import json
            spec_loc = str((json.loads(row.get("slides_spec") or "{}") or {}).get("loc") or "")
        except Exception:
            pass

        # Only treat explicit event-location fields as authoritative when a headline
        # also names our district. The generic row.location can be a source/default
        # location (for example "Chennai") and is not enough by itself.
        cap_lines = [x.strip() for x in str(row.get("caption") or "").splitlines() if x.strip()]
        caption_loc = next((re.sub(r"^\W*(?:📍\s*)?(?:இடம்|location)\s*:\s*", "", x, flags=re.I)
                            for x in cap_lines if re.match(r"^\W*(?:📍\s*)?(?:இடம்|location)\s*:", x, re.I)), "")

        # The reel's own location (slides_spec.loc) and an explicit caption location
        # outrank a district label or a road name in the headline.
        for t in (spec_loc, caption_loc):
            if t and other_place(t, A) and not own_place(t, A):
                return f"not this district's news (its place is in another district: {t.strip()[:50]})"

        if d and d not in ours and not own_place(head, A) and not own_place(loc, A):
            return f"not this district's news (the source is filed under {d})"

        if d in ours or own_place(head, A) or own_place(loc, A):
            # If the headline itself does not name our district, the generic location
            # field remains a useful fallback; otherwise rely on explicit event fields.
            if d in ours and not own_place(head, A):
                for t in (loc, spec_loc, caption_loc):
                    if t and not own_place(t, A) and other_place(t, A):
                        return f"not this district's news (its place is in another district: {t.strip()[:50]})"
            return ""

        cap0 = re.sub(r"^\W*[\u0B80-\u0BFF]+\s*:\s*", "", cap0)
        for t in (cap0, loc, spec_loc):
            if not t:
                continue
            if own_place(t, A):
                return ""
            if other_place(t, A):
                return f"not this district's news (its place is in another district: {t.strip()[:50]})"
    except Exception as e:
        # Fail closed: a validation failure must not silently allow a potentially
        # wrong-district story through to Instagram.
        return f"held: district validation could not complete ({type(e).__name__})"
    return ""

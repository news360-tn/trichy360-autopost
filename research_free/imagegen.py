"""AI image generation for Trichy 360 - ONE realistic 9:16 news photo per story, FREE FIRST:
Cloudflare Workers AI FLUX schnell (free daily allowance) -> NVIDIA NIM FLUX (free credits) -> only if both fail: FAL flux/schnell (cheapest paid)
-> FAL flux/dev. generate(prompt, seed) -> JPEG bytes, or raises. A model that answers 401/403/404 (not in the plan / bad key) is skipped for the
rest of the run, 402/429 (credits / rate limit) switches to the next model."""
import base64, json, os, re, sys, time, requests
from pathlib import Path as _Here      # noqa: E402
from sys import path as _path      # noqa: E402
_path.append(str(_Here(__file__).resolve().parent.parent / "poster"))
import safeerr      # noqa: E402,F401 - errors without the token (public logs)

GEN = "https://ai.api.nvidia.com/v1/genai/"
# (model path, request body builder). FLUX only accepts sizes that are multiples of 64 inside 768..1344 -> 768x1344 is 9:16.
MODELS = [      # owner 17 Nov: no 'seed' - NVIDIA answers 422 'Extra inputs are not permitted' since mid-Nov
         # Trichy 29 Oct: schnell first (dev timed out at 100 s); SDXL-lightning / SD3-medium answered 404 and were removed
    # owner 28 Dec: NVIDIA closed flux.1-schnell and flux.1-dev on 6 Dec 2026 (410 Gone); FLUX.2 klein is its free picture model now
    # (steps 1-4, sizes 768-1344, docs.api.nvidia.com/nim/reference/black-forest-labs-flux_2-klein-4b-infer)
    ("black-forest-labs/flux.2-klein-4b", lambda p, s: {"prompt": p, **_wh(768, 1344), "steps": 4}),
]
DEAD = set()
USED = {}


def _one(model, body, key):
    r = requests.post(GEN + model, json=body, timeout=150,
                      headers={"Authorization": "Bearer " + key, "Accept": "application/json"})
    if r.status_code == 422 and "string_too_long" not in r.text and re.search("width|height", r.text) and (body.get("width"), body.get("height")) != (1024, 1024):      # a size it does not take: the square one, cut to shape after
        return _one(model, dict(body, width=1024, height=1024), key)
    if r.status_code != 200:
        raise RuntimeError(f"{model} {r.status_code}: {r.text[:300]}")
    j = r.json()
    art = (j.get("artifacts") or [{}])[0]
    b64 = art.get("base64") or j.get("image")
    if not b64 or art.get("finishReason") not in (None, "SUCCESS"):
        raise RuntimeError(f"{model} no image ({art.get('finishReason')}): {str(j)[:200]}")
    return base64.b64decode(b64)


FAL_URL = "https://fal.run/"
# fal.ai (paid): used ONLY when Cloudflare and NVIDIA both fail. FAL_MODEL (the last backup) can be switched without code changes,
# e.g. fal-ai/bytedance/seedream/v4/text-to-image
FAL_MODEL = os.environ.get("FAL_MODEL") or "fal-ai/flux/dev"
# fal bills per megapixel rounded UP: 720x1280 = 0.92 MP -> billed as 1 MP (768x1344 = 1.03 MP would be billed as 2 MP)
FAL_W, FAL_H = 720, 1280
# the first paid model: FLUX schnell ($0.003, cheapest); FLUX dev ($0.025) only if schnell fails too
FAL_SCENE_MODEL = os.environ.get("FAL_SCENE_MODEL") or "fal-ai/flux/schnell"


def _fal(prompt, seed, key, model=None):
    model = model or FAL_MODEL
    body = {"prompt": prompt, "image_size": _wh(FAL_W, FAL_H, fal=True), "num_images": 1, "seed": seed,
            "enable_safety_checker": True}
    if "schnell" in model:
        body["num_inference_steps"] = 4
    r = requests.post(FAL_URL + model, json=body, timeout=120,
                      headers={"Authorization": "Key " + key, "Content-Type": "application/json"})
    if r.status_code != 200:
        raise RuntimeError(f"fal {model} {r.status_code}: {r.text[:300]}")
    imgs = r.json().get("images") or []
    if not imgs or not imgs[0].get("url"):
        raise RuntimeError(f"fal {model} no image: {r.text[:200]}")
    d = requests.get(imgs[0]["url"], timeout=120)
    d.raise_for_status()
    return d.content


CF = "https://api.cloudflare.com/client/v4/accounts/{}/ai/run/@cf/"
CF_MODELS = [
    ("black-forest-labs/flux-1-schnell", lambda p, s: {"prompt": p, "steps": int(os.environ.get("CF_IMAGE_STEPS", "4"))}),      # 30 Oct: 4 (was 8) = ~230 free pictures/day
]


def _cf(model, body, token, acct):
    r = requests.post(CF.format(acct) + model, json=body, timeout=100, headers={"Authorization": "Bearer " + token})
    if r.status_code != 200:
        raise RuntimeError(f"cloudflare {model} {r.status_code}: {r.text[:300]}")
    if r.headers.get("content-type", "").startswith("image/"):
        return r.content
    j = r.json()
    b64 = (j.get("result") or {}).get("image")
    if not b64:
        raise RuntimeError(f"cloudflare {model} no image: {str(j)[:200]}")
    return base64.b64decode(b64)


_VISION = []
# owner 26 Dec: the big flash models' free daily quota was used up (429) and most pictures went out unchecked; the lite models have a quota of their own
LITE = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]


def _vision_models(key):
    """flash models that exist for this key right now (same list as the writer), asked once per run"""
    if not _VISION:
        env = os.environ.get("GEMINI_VISION_MODEL")
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import llm
            found = llm.gemini_models(key)
        except Exception:
            found = []
        stable = [m for m in found if "preview" not in m]      # a stable, answering model first (3.6 / 3.5 answered on 28 Oct; 3.8 / 3.7 timed out)
        # owner 27 Dec: lite FIRST (by day they did nearly every check already): each picture check took one of the 20 free calls a day the writer needs
        _VISION.extend(dict.fromkeys(([env] if env else []) + LITE + stable[2:] + stable[:2] + llm.GEMINI_MODELS))
    return list(_VISION)


PICTURE_CHECK = (
    'This is an ILLUSTRATION made for the local news story "{headline}" (Tamil Nadu, India). It is not a photo of the real event, so never ask for proof of the '
    'exact place, person, date or event. Two questions. (1) match: does the scene suit the story - the right kind of place, thing or people? A plain scene of '
    'the subject is true (a police jeep for an arrest, a road for an accident, a court for a verdict). false only when it shows another subject, the opposite '
    'of the story, clearly another country, or badly deformed people. (2) bad_text: true only when a LARGE board, banner or sign that a viewer reads at once '
    'carries misspelt, garbled or meaningless words; small or blurred letters are false. '
    'Answer only JSON: {{"match": true or false, "bad_text": true or false, "why": "short reason"}}')


# owner 30 Dec: a poster stands still and its picture is looked at longer than a reel's
POSTER_CHECK = (' It is the ONE still picture of a news poster, so match is also false when: a person smiles, poses, dances or looks cheerful in news of trouble, '
                'illness, loss, shortage, protest or danger; or it is a portrait or a general view that shows nothing of what the headline is about; or the shrine or idol is '
                'of another faith or region than the news (for a Tamil Hindu temple: a Buddha, a church, a mosque or a North Indian temple).')


def matches(data, headline, poster=False):
    """a vision model checks the picture. True when it fits the news or the check is not available.
    owner 29 Dec: asked "does this photo show the news story?" it refused 3 of 4 good pictures ("no specific evidence of this event") - each was made
    twice for nothing - and passed shop boards with garbled letters. It is now told what the picture is, and looks at the boards."""
    key = os.environ.get("GEMINI_API_KEY")
    if not key or not headline:
        return True
    try:
        body = {"contents": [{"parts": [
                    {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(data).decode()}},
                    {"text": PICTURE_CHECK.format(headline=headline) + (POSTER_CHECK if poster else "")}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}
        j, last = None, None
        for model in _vision_models(key):      # 28 Oct: gemini-2.5-flash was retired (404) and every picture went out unchecked
            try:      # the newest models often time out or are busy (503): the next one answers
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                  headers={"x-goog-api-key": key, "Content-Type": "application/json"}, json=body, timeout=30)
                if r.status_code == 404:
                    _VISION.remove(model)
                r.raise_for_status()
                j = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
                break
            except Exception as e:
                last = f"{model}: {e}"
        if j is None:
            raise RuntimeError(last or "no vision model")
        print("image match:", j.get("match"), str(j.get("why", ""))[:120], flush=True)
        if j.get("bad_text") is True:
            print("image match: refused - garbled letters on a board", flush=True)
            return False
        return bool(j.get("match"))
    except Exception as e:
        print("image match check unavailable:", str(e)[:120], flush=True)
        return True


def to_story_size(data):
    """owner 3 Dec: a square answer (FLUX schnell) is KEPT square (1536x1536) - the new designs show the whole square and the full-screen
    design crops its 9:16 column at render time (object-fit: cover); a tall answer is made 1152x2048 as before. Every picture gets a light
    colour polish (the AI pictures looked dull): auto contrast, a little more colour, contrast and sharpness."""
    from io import BytesIO
    from PIL import Image, ImageEnhance, ImageOps
    im = Image.open(BytesIO(data)).convert("RGB")
    w, h = im.size
    if 0.9 <= w / h <= 1.1:
        im = im.resize((1536, 1536), Image.LANCZOS)
    else:
        if w / h > 0.5625:
            nw = round(h * 9 / 16)
            im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        im = im.resize((1152, 2048), Image.LANCZOS)
    try:
        im = ImageOps.autocontrast(im, cutoff=0.6)
        im = ImageEnhance.Color(im).enhance(1.18)
        im = ImageEnhance.Contrast(im).enhance(1.07)
        im = ImageEnhance.Sharpness(im).enhance(1.25)
    except Exception:
        pass
    out = BytesIO()
    im.save(out, "JPEG", quality=95, subsampling=0)
    return out.getvalue()


GEMINI_IMAGE_MODELS = [m for m in os.environ.get("GEMINI_IMAGE_MODELS", "gemini-3.1-flash-lite-image,gemini-3.1-flash-image,gemini-2.5-flash-image").split(",") if m]
CLEAN = " Realistic news photograph. No text, no letters, no signboards with writing, no logos, no watermark."
CLEAN_ART = " A painted illustration, not a photo. No text, no letters, no signboards with writing, no logos, no watermark."      # 31 Dec: sensitive news (collect.ART_TEMPLATE)


def clean_of(prompt):
    return CLEAN_ART if "clearly a drawing" in str(prompt or "") else CLEAN


def _gemini_image(prompt, key):
    """owner 29 Oct: every free image source before paid FAL. Gemini image models on the Trichy project's FREE tier
    (keep that Google project without billing: then a model outside the free tier answers 429 and costs nothing)."""
    last = None
    for model in GEMINI_IMAGE_MODELS:
        if model in DEAD:
            continue
        body = {"contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "9:16"}}}
        try:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                              headers={"x-goog-api-key": key, "Content-Type": "application/json"}, json=body, timeout=90)
            if r.status_code != 200:
                raise RuntimeError(f"gemini {model} {r.status_code}: {r.text[:200]}")
            for part in r.json()["candidates"][0]["content"]["parts"]:
                data = (part.get("inlineData") or part.get("inline_data") or {}).get("data")
                if data:
                    USED[model] = USED.get(model, 0) + 1
                    return base64.b64decode(data)
            raise RuntimeError(f"gemini {model} no image")
        except Exception as e:
            last = e
            print("imagegen:", str(e)[:220], file=sys.stderr)
            DEAD.add(model)      # quota 0 / busy / not served: the next source for the rest of this run
    raise RuntimeError(f"gemini image: {last}")


def _wh(w, h, fal=False):
    """the width / height asked from a service"""
    return {"width": w, "height": h}


def generate(prompt, seed=0, key=None, cheap=False, free_only=False):
    """ONE picture for the story. free_only=True (the second try after a failed picture check): Cloudflare / NVIDIA only, never FAL.
    `cheap` is kept for callers of the Namakkal code; the order is the same for every picture (free first)."""
    return to_story_size(_generate(prompt, seed, key, cheap, free_only))


# ---- owner 30 Oct: more FREE picture services, tried after Cloudflare and before NVIDIA / paid FAL.
# Each is skipped when its key (GitHub secret) is not set, so nothing changes until the owner adds the key.
# Request shapes from the official API docs (Together images/generations, Pollinations gen API).
def _together(prompt, seed, key):
    body = {"model": os.environ.get("TOGETHER_IMAGE_MODEL", "black-forest-labs/FLUX.1-schnell-Free"), "prompt": prompt[:1800],
            **_wh(768, 1344), "steps": 4, "n": 1, "seed": seed, "response_format": "base64"}
    r = requests.post("https://api.together.ai/v1/images/generations", json=body, timeout=60, headers={"Authorization": "Bearer " + key})
    if r.status_code == 400 and "height" in r.text.lower():      # a size the free model does not take: the 9:16 size it does
        body.update(width=576, height=1024)
        r = requests.post("https://api.together.ai/v1/images/generations", json=body, timeout=60, headers={"Authorization": "Bearer " + key})
    if r.status_code != 200:
        raise RuntimeError(f"together {r.status_code}: {r.text[:200]}")
    item = (r.json().get("data") or [{}])[0]
    if item.get("b64_json"):
        return base64.b64decode(item["b64_json"])
    if item.get("url"):
        d = requests.get(item["url"], timeout=60)
        d.raise_for_status()
        return d.content
    raise RuntimeError(f"together no image: {r.text[:200]}")


def _pollinations(prompt, seed, key):
    import urllib.parse
    r = requests.get("https://gen.pollinations.ai/image/" + urllib.parse.quote(prompt[:1500]), timeout=90,
                     params={**_wh(768, 1344), "seed": seed, "model": os.environ.get("POLLINATIONS_MODEL", "flux"), "nologo": "true"},
                     headers={"Authorization": "Bearer " + key})
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
        raise RuntimeError(f"pollinations {r.status_code}: {r.text[:200] if not r.headers.get('content-type','').startswith('image/') else ''}")
    return r.content


EXTRA_FREE = [("together", "TOGETHER_API_KEY", _together),      # owner 30 Oct: SiliconFlow removed (not free: "balance insufficient"); Together only with a key (not set)
              ("pollinations", "POLLINATIONS_API_KEY", _pollinations)]


def _extra_free(prompt, seed):
    """the free services after Cloudflare; a service that refuses the key, is out of its free limit or keeps failing is not tried again this run"""
    last = None
    for name, env, fn in EXTRA_FREE:
        key = os.environ.get(env)
        if not key or name in DEAD:
            continue
        for k in range(2):
            try:
                img = fn(prompt, seed + k, key)
                USED[name] = USED.get(name, 0) + 1
                return img, None
            except Exception as e:
                last = e
                m = str(e)
                print("imagegen:", m[:220], file=sys.stderr)
                if any(c in m for c in (" 401", " 402", " 403", " 404", " 410")) or (" 429" in m and k == 1):
                    DEAD.add(name)      # no access / out of the free limit: the next service for the rest of this run
                    break
                time.sleep(8 if " 429" in m else 2)
        else:
            DEAD.add(name)      # failed twice: the next service
    return None, last


def _generate(prompt, seed=0, key=None, cheap=False, free_only=False):
    """FREE first: Cloudflare Workers AI FLUX schnell -> Gemini image (free tier) -> NVIDIA FLUX (free credits);
    only when every free source fails: FAL flux/schnell (~Rs 0.26) -> FAL flux/dev; if FAL fails too, the reel uses the plain branded
    background (owner 29 Oct). Cloudinary only stores the picture."""
    if "No text" not in prompt:
        prompt = prompt.rstrip(". ") + "." + clean_of(prompt)
    tok, acct = os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    last = None
    if tok and acct:
        for model, build in CF_MODELS:
            if model in DEAD:
                continue
            try:
                img = _cf(model, build(prompt, seed), tok, acct)
                USED[model] = USED.get(model, 0) + 1
                return img
            except Exception as e:
                last = e
                m = str(e)
                print("imagegen:", m[:220], file=sys.stderr)
                if any(c in m for c in (" 401", " 403", " 404", " 410", " 400", " 422", "no image", "daily free allocation")) or "Timeout" in type(e).__name__:
                    DEAD.add(model)      # 29 Oct: the shared account's 10,000 free neurons were used up - no retry for every picture
    gkey = os.environ.get("GEMINI_API_KEY")
    if gkey and os.environ.get("GEMINI_IMAGE", "0") == "1":      # 29 Oct: free tier answered 429 (quota 0) for every image model
        try:
            return _gemini_image(prompt, gkey)
        except Exception as e:
            last = e
    img, err = _extra_free(prompt, seed)      # owner 30 Oct: Pollinations (free) before NVIDIA and paid FAL
    if img:
        return img
    last = err or last
    nkey = key or os.environ.get("NVIDIA_API_KEY")
    if nkey:
        try:
            return generate_nvidia(prompt, seed, nkey)
        except Exception as e:
            last = e
    fkey = os.environ.get("FAL_KEY")
    if not free_only and os.environ.get("FAL_ENABLE", "1") == "1":      # owner 29 Oct (final): FAL only when NO free source made a picture
        for fm in dict.fromkeys([FAL_SCENE_MODEL, FAL_MODEL]):
            if not fkey or fm in DEAD:
                continue
            for k in range(2):
                try:
                    img = _fal(prompt, seed + k, fkey, fm)
                    USED[fm] = USED.get(fm, 0) + 1
                    return img
                except Exception as e:
                    last = e
                    m = str(e)
                    print("imagegen:", m[:220], file=sys.stderr)
                    if any(c in m for c in (" 401", " 403", " 404", " 422")):
                        DEAD.add(fm)     # bad key / no balance / wrong model id: use the backups for the rest of this run
                        break
                    time.sleep(3)
    raise RuntimeError(f"all image models failed: {last or 'no image service configured'}")


# ---- owner 10 Dec: the news carousel (poster/lowcar.py, 12:30 and 19:30) - ONE clear picture per news in the WIDE shape of the owner's
# templates (news slide photo box 1050x326, cover boxes about 965x410). The same free-first order; every service is asked for its
# widest size and the picture is cut to 5:2 (1600x640) around the centre, so the prompt keeps the subject in the middle band.
WIDE_W, WIDE_H = 1600, 640
WIDE_SIZES = {"pollinations": (1536, 640), "nvidia": (1344, 768), "fal": (1344, 576)}


def to_wide_size(data):
    """any picture -> the centre 5:2 band, 1600x640 JPEG"""
    from io import BytesIO
    from PIL import Image
    im = Image.open(BytesIO(data)).convert("RGB")
    w, h = im.size
    r = WIDE_W / WIDE_H
    if w / h > r:
        nw = round(h * r)
        im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = round(w / r)
        top = max(0, round((h - nh) * 0.45))      # a touch above the centre: heads and boards are rarely at the very bottom
        im = im.crop((0, top, w, top + nh))
    im = im.resize((WIDE_W, WIDE_H), Image.LANCZOS)
    out = BytesIO()
    im.save(out, "JPEG", quality=93)
    return out.getvalue()


def wide_prompt(prompt):
    """the story's reel picture prompt (research_free/collect.py IMG_TEMPLATE: tall 9:16) rewritten for the carousel's wide photo box:
    the same news scene, a wide 5:2 banner with the whole subject in the middle band (the top and bottom edges are cut off)."""
    p = str(prompt or "")
    p = re.sub(r"tall vertical 9:16 composition", "wide horizontal panoramic 5:2 banner composition", p)
    p = p.replace("fills the whole tall 9:16 picture", "fills the whole wide panoramic 5:2 picture")
    p = re.sub(r"Keep the lower third visually simple[^.]*\.", "The whole subject inside the middle band of the frame, nothing important "
               "near the top or bottom edge; clear, uncluttered and instantly readable at a small size.", p)
    if "panoramic" not in p:
        p = p.rstrip(". ") + ". Wide horizontal panoramic 5:2 banner composition, the whole subject inside the middle band of the frame."
    return p[:1800]


def generate_wide(prompt, seed=0, free_only=False):
    """ONE wide news picture for the carousel (free first: Cloudflare -> Pollinations -> NVIDIA; paid FAL only when every free one
    fails and free_only is False). Returns 1600x640 JPEG bytes or raises."""
    if "No text" not in prompt:
        prompt = prompt.rstrip(". ") + "." + clean_of(prompt)
    last = None
    tok, acct = os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    if tok and acct:
        for model, build in CF_MODELS:      # Cloudflare's FLUX answers a square - its middle band is used
            if model in DEAD:
                continue
            try:
                img = _cf(model, build(prompt, seed), tok, acct)
                USED[model] = USED.get(model, 0) + 1
                return to_wide_size(img)
            except Exception as e:
                last = e
                m = str(e)
                print("imagegen (wide):", m[:220], file=sys.stderr)
                if any(c in m for c in (" 401", " 403", " 404", " 410", " 400", " 422", "no image", "daily free allocation")) or "Timeout" in type(e).__name__:
                    DEAD.add(model)
    pkey = os.environ.get("POLLINATIONS_API_KEY")
    if pkey and "pollinations" not in DEAD:
        try:
            import urllib.parse
            w, h = WIDE_SIZES["pollinations"]
            r = requests.get("https://gen.pollinations.ai/image/" + urllib.parse.quote(prompt[:1500]), timeout=90,
                             params={"width": w, "height": h, "seed": seed, "model": os.environ.get("POLLINATIONS_MODEL", "flux"), "nologo": "true"},
                             headers={"Authorization": "Bearer " + pkey})
            if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
                raise RuntimeError(f"pollinations {r.status_code}")
            USED["pollinations"] = USED.get("pollinations", 0) + 1
            return to_wide_size(r.content)
        except Exception as e:
            last = e
            print("imagegen (wide):", str(e)[:220], file=sys.stderr)
    nkey = os.environ.get("NVIDIA_API_KEY")
    if nkey:
        try:
            return to_wide_size(_nvidia(prompt, seed, nkey, WIDE_SIZES["nvidia"]))
        except Exception as e:
            last = e
            print("imagegen (wide):", str(e)[:220], file=sys.stderr)
    fkey = os.environ.get("FAL_KEY")
    if fkey and not free_only and os.environ.get("FAL_ENABLE", "1") == "1" and FAL_SCENE_MODEL not in DEAD:
        try:
            w, h = WIDE_SIZES["fal"]      # 0.77 MP: billed as 1 MP (about Rs 0.26 with FLUX schnell)
            r = requests.post(FAL_URL + FAL_SCENE_MODEL, timeout=120, headers={"Authorization": "Key " + fkey, "Content-Type": "application/json"},
                              json={"prompt": prompt, "image_size": {"width": w, "height": h}, "num_images": 1, "seed": seed,
                                    "enable_safety_checker": True, "num_inference_steps": 4})
            if r.status_code != 200:
                raise RuntimeError(f"fal {r.status_code}: {r.text[:200]}")
            d = requests.get(r.json()["images"][0]["url"], timeout=120)
            d.raise_for_status()
            USED[FAL_SCENE_MODEL] = USED.get(FAL_SCENE_MODEL, 0) + 1
            return to_wide_size(d.content)
        except Exception as e:
            last = e
            print("imagegen (wide):", str(e)[:220], file=sys.stderr)
    raise RuntimeError(f"no wide picture made: {last or 'no image service configured'}")


# owner 29 Dec: this model takes at most 800 characters of prompt (422 string_too_long); the news prompts have up to 1,800
NVIDIA_CHARS = 800
SLOW = {}      # model -> timeouts one after the other in this run


def short_prompt(prompt, limit=NVIDIA_CHARS, plain=False):
    """the prompt within `limit` characters: the scene (it stands first) and the 'No text ...' line stay, the style words between them are cut
    at a sentence end, else at a word end. plain=True (the second try after the content filter): only the first sentence of the scene."""
    p = " ".join(str(prompt or "").split())
    if len(p) <= limit and not plain:
        return p
    tail = clean_of(p).strip()
    head = re.sub(r"\s*No text\b[^.]*\.?", "", p.replace(tail, "")).strip()
    room = max(0, min(limit, 300 if plain else limit) - len(tail) - 1)
    if plain:
        head = " ".join(re.split(r"(?<=[.!?])\s+", head)[:2 if "clearly a drawing" in head else 1])      # a drawn picture: its style sentence + the scene's first
    if len(head) > room:
        cut = head[:room + 1]
        ends = [m.end() for m in re.finditer(r"[.!?](?=\s)", cut)]
        head = cut[:ends[-1]] if ends and ends[-1] >= room * 0.5 else cut.rsplit(" ", 1)[0][:room].rstrip(" ,;:-(")
    if head and head[-1] not in ".!?":
        head += "." if len(head) < room else ""
    return (head + " " + tail).strip()


def _nvidia(prompt, seed, key, size=None):
    """one picture from NVIDIA's models. A closed model or a refused key (401 / 403 / 404 / 410) is not asked again in this run, and neither is one
    that timed out twice running. owner 29 Dec: a prompt that is too long, ONE timeout and the content filter say nothing about the next
    picture - they put the model away for the whole run, and the reels after it went out without a picture (Madurai 4 of 10)."""
    last = None
    for model, build in MODELS:
        if model in DEAD:
            continue
        limit, plain = NVIDIA_CHARS, False
        for k in range(2):
            try:
                body = build(short_prompt(prompt, limit, plain), seed + k)
                if size:
                    body.update(width=size[0], height=size[1])
                img = _one(model, body, key)
                USED[model] = USED.get(model, 0) + 1
                SLOW.pop(model, None)
                return img
            except Exception as e:
                last = e
                m = str(e)
                print("imagegen:", re.sub(r"'base64': '[^']*'?", "'base64': ...", m)[:220], file=sys.stderr)
                if "Timeout" in type(e).__name__ or "timed out" in m or f"{model} 504" in m:
                    SLOW[model] = SLOW.get(model, 0) + 1
                    if SLOW[model] >= 2:
                        DEAD.add(model)
                        break
                elif "CONTENT_FILTERED" in m:
                    plain = True      # the same words are refused again: the second try says only what is in the picture
                elif "string_too_long" in m:
                    n = re.search(r"at most (\d+) char", m)
                    limit = min(int(n.group(1)) if n else limit // 2, limit - 100)
                elif any(c in m for c in (" 401", " 403", " 404", " 410", " 422")):
                    DEAD.add(model)
                    break
                elif " 402" in m:
                    break
                elif " 429" in m and k == 0:
                    time.sleep(8)
                if k == 0:
                    time.sleep(3)
    raise RuntimeError(f"all image models failed: {str(last)[:300] if last else 'not asked again in this run'}")


def generate_nvidia(prompt, seed=0, key=None):
    key = key or os.environ.get("NVIDIA_API_KEY")
    if not key:
        raise RuntimeError("NVIDIA_API_KEY missing")
    return _nvidia(prompt, seed, key)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "test.jpg"
    data = generate(sys.argv[2] if len(sys.argv) > 2 else "Photorealistic news photo, tall vertical, a city road in Trichy, Tamil Nadu at dawn, police jeep parked, mist, sharp detail")
    open(out, "wb").write(data)
    print("saved", out, len(data), "bytes", USED)

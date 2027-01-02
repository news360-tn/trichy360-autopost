"""Free-model chain (owner 30 Oct: only free models that really work, in this order - poster/config.json "writers"):
 - Google Gemini (AI Studio key; 3.6 / 3.5 flash first)      GEMINI_API_KEY     (20 calls a day per model: kept for WRITING a news)
 - Google Gemini Flash-Lite (same key, a far bigger quota)    GEMINI_API_KEY     (27 Dec: writes when flash is used up; first for repairs / checks)
 - Sarvam AI (Indian, built for Tamil)                        SARVAM_API_KEY     (skipped until the key is set)
 - Google Gemma 4 (same Gemini key, its own quota)            GEMINI_API_KEY
 - Groq (free tier; shorter prompt when ours is too large)    GROQ_API_KEY
Removed 30 Oct (never answered usefully): GitHub Models, Mistral, OpenRouter, NVIDIA text. Claude (paid) is only the last backup (ask_claude).
Every call goes through ask_json(); a model is tried in order, the next one is used when a limit/error is hit.
"""
import json, os, re, threading, time
import requests
from pathlib import Path as _Here      # noqa: E402
from sys import path as _path      # noqa: E402
_path.append(str(_Here(__file__).resolve().parent.parent / "poster"))
import safeerr      # noqa: E402,F401 - errors without the token (public logs)

GEMINI_MODELS = ["gemini-3.6-flash", "gemini-3.5-flash"]      # only used when the model list cannot be read (2.5 retired 28 Oct)
LITE_MODELS = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite"]
GROQ_MODELS = ["openai/gpt-oss-120b"]
OR_BLOCK = ["flint", "recursive", "lite", "tiny", "mini", "1b", "3b", "7b", "8b"]   # weak models write broken Tamil
LOG = []
GROQ_FIT = {}      # owner 14 Dec: groq model -> most tokens one request may carry (context window from the model list, or the
                   # per-minute limit a 413 named) - a prompt that cannot fit is not sent (allam-2-7b 400, qwen 413 in the logs)
GROQ_ANSWER = 1500      # tokens kept free for the answer


class TooLong(RuntimeError):
    """the prompt does not fit this model - skipped before calling, the model stays usable for shorter prompts"""


def _tokens(*texts):
    """rough token count of a prompt (Tamil is about one token per letter): UTF-8 bytes / 3"""
    return sum(len((t or "").encode("utf-8")) for t in texts) // 3 + 1


def _groq_learn(model, text, sent):
    """remember a size refusal: 'Limit 8000, Requested 12000' (413) or 'reduce the length' (400) for the next prompts"""
    m = re.search(r"Limit (\d+), Requested (\d+)", text or "")
    lim = int(m.group(1)) if m else (sent - 1 if "reduce the length" in (text or "").lower() else 0)
    if lim > 0:
        GROQ_FIT[model] = min(GROQ_FIT.get(model, lim), lim)


def _log(msg):
    LOG.append(msg)
    print(msg, flush=True)


def _json_from(text):
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.S)
    try:
        return json.loads(text, strict=False)
    except Exception:
        i = text.find("{")
        if i >= 0:
            try:
                return json.JSONDecoder(strict=False).raw_decode(text[i:])[0]
            except Exception:
                m = re.search(r"\{.*\}", text, flags=re.S)
                if m:
                    return json.loads(m.group(0), strict=False)
        raise


def _gemini(model, system, user, key):
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": key, "Content-Type": "application/json"},
        json={"systemInstruction": {"parts": [{"text": system}]},
              "contents": [{"role": "user", "parts": [{"text": user}]}],
              "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"}}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"gemini {model} {r.status_code}: {r.text[:700]}")
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def _groq(model, system, user, key):
    lim = GROQ_FIT.get(model)
    if lim and _tokens(system, user) + GROQ_ANSWER > lim:      # owner 14 Dec: too long for this model - the short prompt, or not sent
        cut = user.find("\n\nTODAY (IST):")
        if cut > 0 and _tokens(system, user[cut:]) + GROQ_ANSWER <= lim:
            user = user[cut:].lstrip()
        else:
            raise TooLong(f"groq {model}: prompt ~{_tokens(system, user)} tokens, model takes {lim} - not sent")
    r = requests.post("https://api.groq.com/openai/v1/chat/completions",
                      headers={"Authorization": f"Bearer {key}"},
                      json={"model": model, "temperature": 0.3, "response_format": {"type": "json_object"},
                            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}, timeout=60)
    if r.status_code in (400, 413, 429) and ("too large" in r.text.lower() or "reduce the length" in r.text.lower()):
        _groq_learn(model, r.text, _tokens(system, user))
    if r.status_code == 413 or (r.status_code == 429 and "request too large" in r.text.lower()):
        cut = user.find("\n\nTODAY (IST):")      # owner 30 Oct: Groq rejects our long prompt - the same rules and article, without the examples
        if cut > 0:
            r = requests.post("https://api.groq.com/openai/v1/chat/completions", headers={"Authorization": f"Bearer {key}"}, timeout=60,
                              json={"model": model, "temperature": 0.3, "response_format": {"type": "json_object"},
                                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user[cut:].lstrip()}]})
    if r.status_code != 200:
        raise RuntimeError(f"groq {model} {r.status_code}: {r.text[:700]}")
    return r.json()["choices"][0]["message"]["content"]


def gemini_models(key):
    """ask the API which flash models exist for this key (names change often); newest first, lite last"""
    try:
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": key}, timeout=60)
        r.raise_for_status()
        names = [m["name"].split("/")[-1] for m in r.json().get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
        fl = [n for n in names if "flash" in n and not any(x in n for x in ("image", "tts", "live", "audio", "preview-", "exp", "thinking", "embedding", "robotics", "computer", "omni"))]
        def ver(n):
            m = re.search(r"(\d+(?:\.\d+)?)", n)
            return float(m.group(1)) if m else 0
        fl.sort(key=lambda n: ("lite" in n, -ver(n)))
        w = writers_cfg()      # owner 30 Oct: logs show 3.6 / 3.5 answer, 3.8 / 3.7 always time out - real results decide the order
        first = [m for m in w.get("gemini_first", GEMINI_MODELS) if m in fl]
        fl = first + [m for m in fl if m not in first and m not in set(w.get("gemini_skip", []))]
        _log("gemini models: " + ", ".join(fl[:6]))
        return fl[:3] or GEMINI_MODELS
    except Exception as e:
        _log(f"gemini model list failed: {e}")
        return GEMINI_MODELS


def groq_models(key):
    try:
        r = requests.get("https://api.groq.com/openai/v1/models", headers={"Authorization": f"Bearer {key}"}, timeout=40)
        r.raise_for_status()
        data = r.json().get("data", [])
        ids = [m["id"] for m in data if not any(x in m["id"] for x in ("whisper", "guard", "tts", "orpheus", "playai", "embed", "distil"))]
        for m in data:      # owner 14 Dec: the context window decides which prompts a model can take
            if str(m.get("context_window") or "").isdigit():
                GROQ_FIT[m["id"]] = min(GROQ_FIT.get(m["id"], int(m["context_window"])), int(m["context_window"]))
        ids = [i for i in ids if "allam" not in i and "safeguard" not in i] or ids      # owner 27 Dec: 4,096 tokens - none of our prompts fits, it only took gpt-oss-20b's place
        ids.sort(key=lambda i: min([k for k, p in enumerate(("llama-3.3", "llama-4", "gpt-oss-120b", "qwen", "kimi", "gpt-oss", "llama")) if p in i] or [99]))
        _log("groq models: " + ", ".join(ids[:5]))
        return ids[:3] or GROQ_MODELS      # owner 12 Dec: one more Groq model before the paid backup
    except Exception as e:
        _log(f"groq model list failed: {e}")
        return GROQ_MODELS


PREFERRED = [None]
SLOW_SECS = int(os.environ.get('LLM_SLOW_SECS', '90'))   # a free model slower than this is skipped for 30 min
DEAD = {}   # (provider, model) -> time until which it is skipped
DEADLINE = [None]   # unix time after which no more model calls are made


CF_MODELS = ["@cf/meta/llama-3.3-70b-instruct-fp8-fast", "@cf/mistralai/mistral-small-3.1-24b-instruct"]


def _cloudflare(model, system, user, key):
    acct = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
    r = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/v1/chat/completions",
                      headers={"Authorization": f"Bearer {key}"},
                      json={"model": model, "temperature": 0.3, "response_format": {"type": "json_object"}, "max_tokens": 4096,
                            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}, timeout=90)
    if r.status_code != 200:
        raise RuntimeError(f"cloudflare {model} {r.status_code}: {r.text[:700]}")
    return r.json()["choices"][0]["message"]["content"]


def _cf_for_writing():
    """poster/config.json free_images.cloudflare_for_writing (default false): the 10,000 free daily neurons go to news pictures"""
    try:
        from pathlib import Path
        c = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text(encoding="utf-8"))
        return bool((c.get("free_images") or {}).get("cloudflare_for_writing", False))
    except Exception:
        return False


def writers_cfg():
    """poster/config.json "writers" (owner 30 Oct): order of the free writing models and the Gemini models that answer"""
    try:
        from pathlib import Path
        w = json.loads((Path(__file__).resolve().parent.parent / "poster" / "config.json").read_text(encoding="utf-8")).get("writers") or {}
    except Exception:
        w = {}
    if os.environ.get("WRITERS_ORDER"):      # test-only (writer-compare workflow): one provider at a time; never set in the live workflows
        w = dict(w, order=[x.strip() for x in os.environ["WRITERS_ORDER"].split(",") if x.strip()])
    return w


def _gemma(model, system, user, key):
    """Gemma 4 on the same Gemini key, its own free quota (tested 30 Oct: gemma-4-26b-a4b-it answers Tamil JSON). The model first sends
    its thinking as a separate part - only the answer parts are used."""
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                      headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                      json={"systemInstruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": [{"text": user}]}],
                            "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"}}, timeout=90)
    if r.status_code != 200:
        raise RuntimeError(f"gemma {model} {r.status_code}: {r.text[:700]}")
    parts = r.json()["candidates"][0]["content"]["parts"]
    answer = [p.get("text", "") for p in parts if not p.get("thought")]
    return (answer[-1] if answer else parts[-1].get("text", ""))


def _openai_style(name, url, headers, model, system, user, extra, timeout=120):
    r = requests.post(url, headers=headers, timeout=timeout,
                      json=dict({"model": model, "temperature": 0.3, "response_format": {"type": "json_object"},
                                 "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}, **extra))
    if r.status_code != 200:
        raise RuntimeError(f"{name} {model} {r.status_code}: {r.text[:700]}")
    ch = r.json()["choices"][0]
    out = (ch.get("message") or {}).get("content") or ""
    if not out.strip():      # 30 Oct Sarvam: an empty answer said only 'Expecting value' - now the log says why (e.g. finish_reason length)
        raise RuntimeError(f"{name} {model} empty answer (finish_reason {ch.get('finish_reason')}, "
                           f"reasoning {len(str((ch.get('message') or {}).get('reasoning_content') or ''))} chars)")
    return out


def _sarvam(model, system, user, key):
    """Sarvam AI (Indian, built for Tamil and 21 more Indian languages) - api.sarvam.ai chat completions (official docs, 30 Oct)"""
    return _openai_style("sarvam", "https://api.sarvam.ai/v1/chat/completions", {"api-subscription-key": key, "Authorization": f"Bearer {key}"},
                         model, system, user, {"max_tokens": 16000, "reasoning_effort": writers_cfg().get("sarvam_reasoning", "low")})



_LISTS = {}      # the model lists are read once per run (they were asked again for every single call)


def _list(fn, key):
    if (fn, key) not in _LISTS:
        _LISTS[(fn, key)] = fn(key)
    return _LISTS[(fn, key)]


def is_lite(model):
    return "lite" in model


LITE_PER_MIN = 12      # calls a minute to one Flash-Lite model (its free limit is 15; several stories are written at the same time)
LITE_PAUSE = 65        # its limit is per minute: it is left out for a minute, not for LIMIT_PAUSE (the next news went to the paid model meanwhile)
_CALLS, _LOCK = {}, threading.Lock()


def _slot(model):
    """wait (a minute at most) until one more call to this model stays inside LITE_PER_MIN"""
    with _LOCK:
        now, t = time.time(), _CALLS.setdefault(model, [])
        t[:] = [x for x in t if now - x < 60]
        at = max(now, t[-LITE_PER_MIN] + 60) if len(t) >= LITE_PER_MIN else now
        t.append(at)
    if at > now:
        time.sleep(at - now)


def _light_order(c):
    """for a short task (repair, check, proofread, picture brief): Flash-Lite, then Groq, and the 20-a-day flash models last"""
    return 0 if is_lite(c[1]) else 1 if c[0] == "groq" else 2


def chain():
    """the FREE writing models in the owner's order (poster/config.json writers.order); a provider without its key is skipped"""
    w = writers_cfg()
    out = []
    for name in w.get("order", ["gemini", "lite", "groq"]):
        if name == "gemini" and os.environ.get("GEMINI_API_KEY"):
            out += [("gemini", m, _gemini, os.environ["GEMINI_API_KEY"]) for m in _list(gemini_models, os.environ["GEMINI_API_KEY"]) if not is_lite(m)]
        elif name == "lite" and os.environ.get("GEMINI_API_KEY"):      # owner 27 Dec: tested on our own news - see config writers.note
            out += [("gemini", m, _gemini, os.environ["GEMINI_API_KEY"]) for m in w.get("lite_models", LITE_MODELS)]
        elif name == "sarvam" and os.environ.get("SARVAM_API_KEY"):
            out += [("sarvam", m, _sarvam, os.environ["SARVAM_API_KEY"]) for m in w.get("sarvam_models", ["sarvam-105b"])]
        elif name == "gemma" and os.environ.get("GEMINI_API_KEY"):
            out += [("gemma", m, _gemma, os.environ["GEMINI_API_KEY"]) for m in w.get("gemma_models", ["gemma-4-26b-a4b-it", "gemma-4-31b-it"])]
        elif name == "groq" and os.environ.get("GROQ_API_KEY"):
            out += [("groq", m, _groq, os.environ["GROQ_API_KEY"]) for m in _list(groq_models, os.environ["GROQ_API_KEY"])]
        elif name == "cloudflare" and os.environ.get("CLOUDFLARE_API_TOKEN") and os.environ.get("CLOUDFLARE_ACCOUNT_ID") and _cf_for_writing():
            out += [("cloudflare", m, _cloudflare, os.environ["CLOUDFLARE_API_TOKEN"]) for m in CF_MODELS]
    return out


CLAUDE_FIRST = os.environ.get("CLAUDE_FIRST", "0") == "1"      # 0 (default) = free models first; Claude only when free models fail, are slow, or hit the limit. 1 = Claude for everything
FREE_FAILS = [0]                                              # failures of free models in a row (slow, poor or refused answers)
FREE_FAIL_LIMIT = int(os.environ.get("LLM_FREE_FAIL_LIMIT", "1000000000"))      # owner 29 Oct (Trichy): EVERY free model is tried on every call; Claude only when all of them failed / are out of quota


TRANSIENT_NET = re.compile(r"HTTPSConnectionPool|HTTPConnectionPool|Read timed out|ConnectTimeout|ReadTimeout|timed out|Max retries exceeded|"
                           r"Connection (?:aborted|reset|refused)|RemoteDisconnected|ChunkedEncodingError|SSLError|temporarily unavailable", re.I)
# owner 21 Dec (all 7 pages: 14 Dec and 20-21 Dec 'all free models failed' - 70+ news a day on Namakkal, 20-25 a day on the others): a network
# timeout or one unreadable answer put the best model out for 30 minutes ('poor answer - skipped for 30 min'), and once every model was out
# the next news got 'no free model answered: None' without any call. A timeout is tried again, a poor answer once more, and a pause is short.
POOR_PAUSE = 600      # seconds a model that gave two unreadable answers in a row is left out
NET_PAUSE = 180       # seconds a model that timed out three times is left out
LIMIT_PAUSE = 180     # seconds a per-minute limit (429 / 503 after a retry) is left out (the daily limit is handled above: 6 h)
ALL_PAUSED_WAIT = 200      # seconds a call waits when every model is only paused for a short time


def _all_paused(ch):
    """seconds until the first paused model of the chain is usable again (None when one is usable now or the chain is empty)"""
    if not ch:
        return None
    now = time.time()
    ends = [DEAD.get((p, m), 0) for p, m, _f, _k in ch]
    if any(e <= now for e in ends):
        return None
    return max(0.0, min(ends) - now)


def ask_json(system, user, tries_per_model=1, _waited=False, light=False):
    """returns (data, model_name). Starts with the model that worked last time; retries a busy (503/429) model once after a pause.
    light=True: a short task - the models with a big free quota first, so the 20-a-day flash models are kept for writing news.
    light="check": a fact check - the same without Groq (27 Dec test: gpt-oss-120b called 6 of 7 right drafts wrong, Flash-Lite 3.1 none, and
    it found all 19 planted mistakes).
    Owner rule: when the free models have failed FREE_FAIL_LIMIT times in a row, this raises at once, so the caller uses Claude (paid) straight away."""
    if CLAUDE_FIRST and claude_available():      # owner decision 24 Oct: Claude (paid) for every writing/check call for one month, free models not used
        raise RuntimeError("Claude first (owner setting): using Claude")
    if FREE_FAILS[0] >= FREE_FAIL_LIMIT and claude_available():
        raise RuntimeError(f"free models not efficient ({FREE_FAILS[0]} failures in a row): using Claude")
    last = None
    ch = chain()
    if light:
        ch = [c for c in ch if light != "check" or c[0] != "groq"] or ch
        ch.sort(key=_light_order)
    elif PREFERRED[0]:
        ch.sort(key=lambda c: 0 if (c[0], c[1]) == PREFERRED[0] else 1)
    for provider, model, fn, key in ch:
        if DEAD.get((provider, model), 0) > time.time():
            continue
        for k in range(3):
            if DEADLINE[0] and time.time() > DEADLINE[0]:
                raise RuntimeError(f"time budget used up; last error: {last}")
            if is_lite(model):
                _slot(model)
            t0 = time.time()
            try:
                text = fn(model, system, user, key)
                took = time.time() - t0
                data = _json_from(text)
                FREE_FAILS[0] = 0
                if took > SLOW_SECS:      # answered, but far too slow: use another model for a while (checked again later)
                    DEAD[(provider, model)] = time.time() + 1800
                    _log(f"slow ({int(took)}s) - skipped for 30 min: {provider}/{model}")
                _log(f"ok {provider}/{model} ({int(took)}s)")
                if not light and provider != "groq":      # owner 27 Dec: Groq gets the short prompt (no examples) - never the first choice for the next news
                    PREFERRED[0] = (provider, model)
                return data, f"{provider}/{model}"
            except TooLong as e:      # owner 14 Dec: not sent - the next model (this one stays usable for shorter prompts)
                last = e
                _log(f"skip {provider}/{model}: {str(e)[:120]}")
                break
            except Exception as e:
                last = e
                msg = str(e)
                FREE_FAILS[0] += 1
                _log(f"fail {provider}/{model}: {msg[:120]}")
                low = msg.lower()
                if any(c in msg for c in (" 401", " 403", " 404", " 410")):      # 410 = the model was closed
                    DEAD[(provider, model)] = time.time() + 6 * 3600     # not allowed on this key/plan: never try it again this round
                    _log(f"not available on this plan: {provider}/{model}")
                    break
                if " 429" in msg and ("perday" in low or "per day" in low or "daily" in low or "limit: 0" in low or "tokens per day" in low):
                    DEAD[(provider, model)] = time.time() + 6 * 3600      # daily quota is gone: skip it for the rest of the round
                    _log(f"dead for this round: {provider}/{model}")
                    break
                if " 413" in msg or "request too large" in low or "reduce the length" in low:      # owner 12 Dec: refused even with the short prompt - next model,
                    DEAD[(provider, model)] = time.time() + 1800        # and not again for 30 min (it refused the next story too)
                    _log(f"too large for {provider}/{model} - skipped for 30 min")
                    break
                if TRANSIENT_NET.search(msg) and "time budget" not in low:      # owner 21 Dec: a timeout / dropped connection is not a bad model
                    if k < 2:
                        time.sleep(5 + 5 * k)
                        continue
                    DEAD[(provider, model)] = time.time() + NET_PAUSE
                    _log(f"no connection to {provider}/{model} after 3 tries - skipped for {NET_PAUSE // 60} min")
                    break
                if not any(c in msg for c in (" 400", " 401", " 403", " 404", " 408", " 413", " 429", " 500", " 502", " 503", " 504")) and "time budget" not in low:
                    # a poor / unreadable answer (not valid JSON, or an empty reply): tried once more, then this model is skipped for a while
                    if k < 1:
                        continue
                    DEAD[(provider, model)] = time.time() + POOR_PAUSE
                    _log(f"poor answer twice - skipped for {POOR_PAUSE // 60} min: {provider}/{model}")
                    break
                if k >= 1 and (" 429" in msg or " 503" in msg):
                    pause = LITE_PAUSE if is_lite(model) else LIMIT_PAUSE
                    DEAD[(provider, model)] = time.time() + pause     # still limited after a retry: switch to the next model for a short while
                    _log(f"switching away from {provider}/{model} for {pause // 60} min")
                    break
                if light and " 503" in msg and any(_light_order(c) < 2 and c[1] != model and DEAD.get((c[0], c[1]), 0) <= time.time() for c in ch):
                    DEAD[(provider, model)] = time.time() + 60      # busy: another quick model does the short task now
                    break
                if k < 2 and (" 503" in msg or " 429" in msg) and provider != "openrouter":
                    time.sleep(15 + 15 * k)      # per-minute free limits reset quickly; wait instead of falling to a weaker model
                    continue
                break
    if last is None and ch:      # owner 21 Dec: every model was only paused (no call was made) - wait for the first one instead of failing the news
        gap = _all_paused(ch)
        if gap is not None and not _waited and gap <= ALL_PAUSED_WAIT and not (DEADLINE[0] and time.time() + gap + 5 > DEADLINE[0]):
            _log(f"every free model is paused - waiting {int(gap) + 1} s")
            time.sleep(gap + 1)
            return ask_json(system, user, tries_per_model, _waited=True, light=light)
        left = ", ".join(f"{p}/{m} {int(max(0, DEAD.get((p, m), 0) - time.time()))}s" for p, m, _f, _k in ch[:6])
        raise RuntimeError(f"no free model answered: every model is paused ({left}) - tried again in the next round")
    soon = min([DEAD[(p, m)] - time.time() for p, m, _f, _k in ch if is_lite(m) and DEAD.get((p, m), 0) > time.time()], default=None)
    if soon is not None and not _waited and soon <= LITE_PAUSE and not (DEADLINE[0] and time.time() + soon + 65 > DEADLINE[0]):
        _log(f"no other free model took it - waiting {int(soon) + 1} s for Flash-Lite")      # owner 27 Dec: a minute's wait instead of a paid call
        time.sleep(soon + 1)
        return ask_json(system, user, tries_per_model, _waited=True, light=light)
    raise RuntimeError(f"no free model answered: {last}")


# ---- Claude (paid backup, owner 29 Oct for Trichy): ONLY when every free model failed or hit its limit. Needs ANTHROPIC_API_KEY.
CLAUDE_CALLS = [0]
CLAUDE_MAX = int(os.environ.get("CLAUDE_MAX_CALLS", "120"))      # owner 14 Dec: at most 120 paid calls per run unless the workflow sets CLAUDE_MAX_CALLS (was 100000 = no limit)
CLAUDE_STOP = [""]      # owner 14 Dec: set by a fatal Claude error (no credit, wrong key) - no more Claude calls in this run


def claude_available():
    return bool(os.environ.get("ANTHROPIC_API_KEY")) and CLAUDE_CALLS[0] < CLAUDE_MAX and not CLAUDE_STOP[0]


CLAUDE_FATAL = re.compile(r"credit balance|invalid x-api-key|authentication_error|permission_error| 401 | 403 ", re.I)


def claude_fatal(e):
    """owner 12 Dec: a Claude error that another try cannot fix (no credit, wrong key) - 4-6 Dec: 'Your credit balance is too low' lost
    57 Coimbatore news. The run stops calling Claude and the log says why loudly; the news waits for the next round."""
    if CLAUDE_FATAL.search(" " + str(e) + " "):
        CLAUDE_CALLS[0] = max(CLAUDE_CALLS[0], CLAUDE_MAX)
        if not CLAUDE_STOP[0]:      # owner 14 Dec: one log line per run, not one per story
            CLAUDE_STOP[0] = str(e)[:200]
            print(f"::error title=Claude backup cannot write::{str(e)[:200]} - the news is kept for the next round; no more Claude calls in this run", flush=True)
        return True
    return False


def ask_claude(system, user, max_tokens=4000):
    """returns (data, model_name); raises when the key is missing, the budget guard is hit or the API fails (the caller then falls back to the free chain)"""
    if not claude_available():
        raise RuntimeError("claude not available")
    # owner 29 Oct: always the newest Haiku. claude-haiku-5-5 answered 379 calls in the Namakkal logs; the Trichy failures
    # that day were "401 invalid x-api-key" (a wrong key), not a missing model. If a model name is ever refused (404),
    # the call is repeated once with the older Haiku so the story is still written.
    model = os.environ.get("ANTHROPIC_MODEL") or "claude-haiku-5-5"
    CLAUDE_CALLS[0] += 1
    sysb, usr = system, user
    cut = user.find("\n\nTODAY (IST):")
    if cut > 500:      # the rules + the few-shot examples are identical for every story: send them as a cached block (cache reads cost ~10%)
        sysb = [{"type": "text", "text": system}, {"type": "text", "text": user[:cut], "cache_control": {"type": "ephemeral"}}]
        usr = user[cut:].lstrip()
    body = {"model": model, "max_tokens": max_tokens, "system": sysb, "messages": [{"role": "user", "content": usr}],
            "thinking": {"type": "disabled"}}      # thinking tokens ate the whole answer budget (stop_reason=max_tokens, empty JSON) and cost money
    hdr = {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01", "content-type": "application/json"}
    r = requests.post("https://api.anthropic.com/v1/messages", headers=hdr, json=body, timeout=120)
    if r.status_code == 400 and "thinking" in r.text.lower():
        body.pop("thinking"); body["max_tokens"] = max(max_tokens, 12000)
        r = requests.post("https://api.anthropic.com/v1/messages", headers=hdr, json=body, timeout=120)
    if r.status_code == 404 and "model" in r.text.lower() and model != "claude-haiku-4-5":
        _log(f"anthropic model {model} refused ({r.text[:120]}), using claude-haiku-4-5 for this call")
        model = body["model"] = "claude-haiku-4-5"
        r = requests.post("https://api.anthropic.com/v1/messages", headers=hdr, json=body, timeout=120)
    if r.status_code >= 400:
        try:
            _em = (r.json().get("error") or {}).get("message") or r.text
        except Exception:
            _em = r.text
        err = RuntimeError(f"anthropic {r.status_code} {str(_em)[:200]}")
        claude_fatal(err)      # owner 14 Dec: 'credit balance is too low' (400/429) stops Claude for every caller in this run
        raise err
    j = r.json()
    text = "".join(b.get("text", "") for b in j.get("content", []) if b.get("type", "text") == "text")
    u = j.get("usage") or {}      # owner 27 Dec: what each paid call costs is in the log
    _log(f"ok anthropic/{model} (paid call {CLAUDE_CALLS[0]} of this run: in {u.get('input_tokens')}, cached {u.get('cache_read_input_tokens')}, "
         f"cache write {u.get('cache_creation_input_tokens')}, out {u.get('output_tokens')})")
    try:
        return _json_from(text), f"anthropic/{model}"
    except Exception as e:
        print(f"claude answer not JSON ({e}); stop_reason={j.get('stop_reason')} blocks={[b.get('type') for b in j.get('content', [])]} usage={j.get('usage')} head={text[:200]!r}")
        raise

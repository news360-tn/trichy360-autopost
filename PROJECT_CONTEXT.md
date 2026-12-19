# trichy360-autopost - project context

Automatic Trichy-district news reels for the Instagram page **திருச்சி 360** (`@trichy360.official`, placeholder; hashtag `#Trichy360`;
`post_to` value in the Sheet: `Trichy 360`). A separate, fully independent copy of the Namakkal project `news360-autopost`:
own GitHub repository, own Google account / Sheet / Apps Script, own Instagram token, own Cloudinary account and own free API keys.
Namakkal 360 / Rasipuram 360 are never touched. Same file structure and function names as Namakkal, so Namakkal fixes can be
ported by diff. Everything runs on GitHub Actions; the Google Sheet (through the Apps Script bridge) is the working store.

**Status: live** (the `LIVE` file is present and posting runs on GitHub Actions; checked 19 Nov 2026). News is collected by `pick.yml`.
Note: this file was first copied from Coimbatore 360 - where a line below still names Coimbatore places, sources or schedules,
the code and workflow files of this repo are what actually runs.

## How it works (end to end)

```
every 2 h    research_free.yml  collect news (newspaper sites incl. Dinamalar Coimbatore page, Google/Bing News, Coimbatore searches)
                                 -> open + check each article -> only Coimbatore-district news of today/yesterday
                                 -> queue by priority (research_free/archive/queue.json)
every 20 min write_stories.yml  write each queued news by priority (free LLM chain only) -> ONE AI image of the main scene
                                 (Cloudflare FLUX schnell -> NVIDIA FLUX -> paid FAL only if both fail) -> story saved in the Sheet
                                 -> starts posting at once
every 5 min  post.yml           checks (Coimbatore only, not stale, no duplicate, daily cap 50; posts at once) -> reel (reel/reel4.py,
                                 Valluvar voice) -> Instagram (one page, no collab)
daily        insights.yml       Instagram insights -> learned topic weights (writer priority)
```

## Rules the owner decided (keep them)

| Area | Rule |
|---|---|
| News scope | Only Coimbatore-district news, published today or yesterday (Coimbatore city, Pollachi, Mettupalayam, Sulur, Annur, Valparai, Kinathukadavu, Madukkarai, Perur, Thondamuthur, Anaimalai, Karamadai ...). Tiruppur, Nilgiris, Erode, Palakkad and every other district are not ours, even when close. "Avinashi Road" is a Coimbatore city road: a headline that also names a Coimbatore place is ours |
| One page | Only திருச்சி 360. No second page, no collaborator, no Rasipuram routing |
| Priority | owner 27 Nov: by this page's Instagram views per topic (research_free/learned.json); urgent = an upcoming power cut (first) or a topic whose reels often pass 10,000 views (1 in 5) |
| Never miss news | Everything eligible is queued and written; duplicates and other-district news are skipped; nothing eligible is dropped |
| Daily cap | owner 12 Dec: 20 normal news a day per page (IST day; post.yml DAILY_CAP, the same default in poster/post.py); news 21-25 only a power cut, a must topic or a news this page's insights rate viral (DAILY_MAX 25); after 25 only a power cut. owner 13 Dec: before 17:00 at most 12 normal news (config evening_reserve: 8 kept for the evening). A news the cap keeps back goes in the news carousel (lowcar). Facebook: 8 news a day (FB_TOP_PER_DAY; urgent news after it too). Rasipalan / gold rate / carousel not counted |
| Facebook / YouTube | owner 17 Dec: ONLY power cut news (மின்தடை, also its cancellation / change), the daily rasipalan and the morning gold rate go to Facebook and YouTube, on every page - no other news, no carousel. Gold rate once a day, morning only, on every platform (no 3:30 PM update). Instagram news unchanged. Switch: config.json `"power_cut_only": {"facebook": true, "youtube": true}` (poster/facebook.py power_only_gate, poster/ytupload.py choose, poster/expired.py power_cut_strict) |
| YouTube hashtags | owner 28 Nov: 40 hashtags on every YouTube Short (YouTube allows 60) - 25 for the video (from its own keyword line; sensitive news gets general tags only), 5 for the page, 5 for the district, 5 for the area of the news (poster/yt_hashtags.py). The first line stays `#<Page> #TamilNews #Shorts`; title, hidden Tags, Instagram and Facebook are not changed. Switch off: config.json `"youtube_hashtags": false` |
| Add news (backend) | owner 28 Nov: a news typed in the News360 Backend ("Add news": content, extra details, follow-up of an earlier post, link, picture, note with extra instructions) is taken within 5-10 minutes (research_free/backend_news.py, backend_news.yml), written by the usual writer chain, and posted on Instagram, Facebook and YouTube through every usual check. Only the logins in the store setting DASH_POSTERS may add news. A follow-up is never held as a duplicate of the news it continues; the owner's own words are not fact-checked against a link |
| Campaigns (backend) | owner 28 Nov: a sponsor's ad in the bottom space of news reels, added in the News360 Backend ("Campaigns": sponsor, title, message, picture, pages, start / end date, every news or a number a day or a number in total, normal / priority / all news, notes). A SAMPLE reel is made first (poster/promo.py samples, promo.yml) and shown in the backend; the ad reaches posted reels ONLY after the owner presses Approve there. Reject, or Retry sample with points. A second source beside the Google Form promotions; caption says "Sponsored: name" |
| Posting time | owner 12 Dec (config prime_time): a written news posts as soon as it is ready 05:45-24:00 IST; 00:00-05:45 it waits for 05:45 - also a news that has waited long (owner 14 Dec). Only a power cut posts at any hour. News rounds 6 a day (00:15, 04:15, 08:15, 12:15, 16:15, 20:15 IST); power-cut check every 30 minutes 05:15-22:15 |
| Errors and blocks | owner 27 Nov: after an error 5 tries 10 minutes apart, then 1 try 1 hour later, then Hold - never retried at once; a temporary block waits the time the platform states, else 2 hours (owner 28 Nov: a Facebook block with no stated time waits 24 hours - retrying every 2 hours kept five pages blocked). No manual work for the owner (config.json owner_emails false) |
| Format | Reel only (no carousel) |
| Voice | **Valluvar only** (free edge-tts `ta-IN-ValluvarNeural`). Google voices are never used, even if a Google key exists |
| Follow line | Spoken: மேலும் செய்திகளுக்கு கோயம்புத்தூர் த்ரீ சிக்ஸ்டி பக்கத்தை பின்தொடருங்கள். Caption: கோயம்புத்தூர் செய்திகளைத் தவறவிடாமல் இருக்க Save செய்து Follow செய்யுங்கள் 📌 |
| Images | ONE new photo-realistic AI image per reel (main scene of THIS news, no text/logos); the reel uses different camera moves / crops of it. Free first: Cloudflare FLUX schnell -> NVIDIA FLUX; paid FAL `flux/schnell` -> `flux/dev` only as the last fallback. Picture check (free Gemini) as in Namakkal |
| Writing | Free LLM chain only; Claude backup OFF (`CLAUDE_MAX_CALLS=0`, no `ANTHROPIC_API_KEY`) |
| Reel language | Formal news Tamil, no slang; everyday Tamil Nadu words in voice, subtitles and cards (பஸ், டூவீலர், போலீசார், கலெக்டர் ...); dates always with the month |
| Website | Off for now (later). `poster/website.py` does nothing without `WEBSITE_INGEST_KEY`; workflows do not pass it |
| Separation | Own accounts and keys, so Namakkal's free API limits are never used; bridge e-mails tagged `TRICHY360` |
| Privacy | Personal project; bot commits as `news360-bot`; no office account, office email or Claude lines in commits |

## Main files

| Path | What |
|---|---|
| `research_free/collect.py`, `allnews.py`, `sources.py` | collection, Coimbatore district checks, queue, writer, image |
| `research_free/rules.md`, `examples.json`, `names.py` | writing rules and spoken-word fixes |
| `poster/post.py` | posting checks, prime time, daily cap, Instagram publishing |
| `poster/freshness.py` | stale / duplicate / power-cut timing rules |
| `poster/config.json` | voice (Valluvar), prime time, design switches |
| `reel/reel4.py` | reel renderer (one image, camera moves, voice, opening, dates) |
| `apps_script/Code.gs` | Google Sheet bridge for the Trichy 360 account (set the `..._HERE` values; redeploy after changes) |
| `tests/test_regressions.py` | regression tests (run before every push) |

## Sheet bridge (apps_script/Code.gs)

- Page key `trichy`, label `திருச்சி 360`, `post_to` `Trichy 360`, token property `IG_TOKEN_TRICHY` (refreshed weekly).
- Columns: same 31 as Namakkal; column 25 `spare_link` (unused), column 26 `coimbatore_link` (carousel link, unused while reel only),
  27 `reel_link`.
- GET actions: `queue`, `posted_rows`, `token`, `voice`, `recent`, `ping`, `autoPending`.
  POST actions: `posted`, `error`, `addStories`, `archiveNews`, `reoffer`, `setImages`, `repost`.
- E-mail subjects: `TRICHY360 STORY`, `TRICHY360 REEL`, `[TRICHY360 IMAGES NEEDED]` ...

## Secrets (GitHub -> Settings -> Secrets -> Actions; values never in the repo)

BRIDGE_URL, BRIDGE_KEY, GEMINI_API_KEY, GROQ_API_KEY, NVIDIA_API_KEY, CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID,
CLOUDINARY_CLOUD, CLOUDINARY_PRESET; optional MISTRAL_API_KEY, OPENROUTER_API_KEY, GH_MODELS_TOKEN, FAL_KEY (paid image fallback).
Not used: ANTHROPIC_API_KEY, GOOGLE_TTS_API_KEY, WEBSITE_INGEST_KEY. Local copies live only in `.env` (git-ignored).

## Run and check

```
python3 -m unittest discover -s tests        # regression tests (also run by tests.yml on every code push)
python3 tools/repost.py RN-158               # (Actions: repost) post a reel again after it was removed from Instagram
```

## Recent changes
<!-- recent-changes:start (updated automatically by .github/workflows/context.yml - do not edit by hand) -->
| Date | Commit | Change |
|---|---|---|
| 2026-12-19 | `1f51ea9` | Reels: 6th design Photo Card (PC) - picture in a tilted white card on red, no text over the picture, yellow headline, text shadow |
| 2026-12-19 | `d01f6a8` | stories shared / Instagram pause |
| 2026-12-19 | `de5fe42` | stories shared / Instagram pause |
| 2026-12-19 | `f0414f5` | stories shared / Instagram pause |
| 2026-12-19 | `be2c06a` | powercut: notices written |
| 2026-12-19 | `753220c` | Reels: put the page name back on the top left (owner: only the 360 in the name was the question) |
| 2026-12-19 | `1a9a4d7` | autofix: corrected held news |
| 2026-12-19 | `062d5c6` | stories shared / Instagram pause |
| 2026-12-19 | `783d057` | stories shared / Instagram pause |
| 2026-12-19 | `193b0ff` | stories shared / Instagram pause |
| 2026-12-19 | `289981d` | stories shared / Instagram pause |
| 2026-12-19 | `a05e402` | stories shared / Instagram pause |
| 2026-12-19 | `a2e43eb` | powercut: notices written |
| 2026-12-19 | `853c57f` | stories shared / Instagram pause |
| 2026-12-19 | `39eb997` | stories shared / Instagram pause |
| 2026-12-19 | `40961e3` | stories shared / Instagram pause |
| 2026-12-19 | `21f998b` | autofix: corrected held news |
| 2026-12-19 | `72b887d` | stories shared / Instagram pause |
| 2026-12-19 | `59eaf90` | stories shared / Instagram pause |
| 2026-12-19 | `47238db` | stories shared / Instagram pause |
| 2026-12-19 | `4eb76f0` | Reels: the place of the news leads the top left; the page name stays in the top-right logo only |
| 2026-12-19 | `861e4a5` | powercut: notices written |
| 2026-12-19 | `b0ce92f` | stories shared / Instagram pause |
| 2026-12-19 | `b1b22d3` | Reels: remove the page footer picture strip - the top-right logo is the only page mark |
| 2026-12-19 | `e9eaee1` | stories shared / Instagram pause |
| 2026-12-19 | `b7a1714` | stories shared / Instagram pause |
| 2026-12-19 | `a505d9e` | Reels FULL/FULLG: a long headline stays in its box, captions wait for it, kept in the safe area |
| 2026-12-19 | `716dd14` | stories shared / Instagram pause |
| 2026-12-19 | `0755d3a` | Reels D/E: thick frame flush with the edge, red page name, gap under the band, long hooks fit; designs take turns within a run |
| 2026-12-19 | `d493b72` | stories shared / Instagram pause |
<!-- recent-changes:end -->

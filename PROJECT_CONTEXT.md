# trichy360-autopost - project context

Automatic Trichy-district news reels for the Instagram page **திருச்சி 360** (`@trichy360.official`, placeholder; hashtag `#Trichy360`;
`post_to` value in the Sheet: `Trichy 360`). A separate, fully independent copy of the Namakkal project `news360-autopost`:
own GitHub repository, own Google account / Sheet / Apps Script, own Instagram token, own Cloudinary account and own free API keys.
Namakkal 360 / Rasipuram 360 are never touched. Same file structure and function names as Namakkal, so Namakkal fixes can be
ported by diff. Everything runs on GitHub Actions; the Google Sheet (through the Apps Script bridge) is the working store.

**Status: live** (the `LIVE` file is present and posting runs on GitHub Actions; checked 26 Dec 2026). News is collected by `pick.yml`.

## How it works (end to end)

```
6 times a day  pick.yml          collect news (newspaper pages, Google/Bing News) -> only Trichy-district news of today/yesterday, no duplicates
                                 -> the round's best news (PICK_ROUND_TOP, 24 a day) are written at once (free models first) -> up to 3 AI
                                 pictures each -> story saved in the Sheet -> the posting job is started
every 30 min   powercut.yml      power-cut notices, 05:15-22:15 IST - written and posted first
every 5 min    post.yml          checks (own district, not stale, no duplicate, daily limits) -> reel (reel/reel4.py, Valluvar voice)
                                 -> Instagram -> important news also on Facebook and YouTube
every 30 min   autofix.yml       news held by the fact check is corrected and tried again
daily          rasipalan.yml (from 05:00 IST), goldrate.yml (from 09:40 IST), insights.yml (02:10 IST: views -> learned topic weights)
every 30 min   pcpages.yml       Madurai 360, Ranipet 360 and Kallakurichi 360 (Instagram only): power cuts and up to 10 news a day each
by hand        research_free.yml (one article link: manual_url) and write_stories.yml - they have no schedule on this page
```

## Rules the owner decided (keep them)

| Area | Rule |
|---|---|
| News scope | Only Trichy-district news, published today or yesterday. Every other district is not ours, even when close. The place names are in `research_free/allnews.py`, `research_free/towns.json` and `poster/post.py` |
| One page | Only திருச்சி 360. No second page, no collaborator, no Rasipuram routing |
| Priority | owner 27 Nov: by this page's Instagram views per topic (research_free/learned.json); urgent = an upcoming power cut (first) or a topic whose reels often pass 10,000 views (1 in 5) |
| Never miss news | Everything eligible is queued and written; duplicates and other-district news are skipped; nothing eligible is dropped |
| Daily cap | owner 24 Dec: 24 normal news a day per page (IST day; post.yml DAILY_CAP); up to 25 (DAILY_MAX) only a must topic or a news this page's insights rate viral; a power cut is outside the count and always goes. At most 3 / 5 / 4 / 2 / 4 / 4 / 2 normal news in the blocks 00-06, 06-09, 09-12, 12-15, 15-18, 18-21, 21-24 h and 1-2 in any hour (config time_shape, poster/timeshape.py). The evening reserve is off. A news the cap keeps back goes in the news carousel (lowcar: 5-7 news in one Instagram post, at most 2 a day). Rasipalan / gold rate / carousel not counted |
| Facebook / YouTube | owner 24 Dec: at most 10 posts a day on each (config fb_daily_max / yt_daily_max): power cuts, the daily rasipalan, the morning gold rate and IMPORTANT news only - no carousel. Facebook: urgent / must-topic news at once, other news only in the page's top 30% of Instagram views after 2 hours. YouTube: alerts and the page's best topics, 06:00-22:00. A power cut still goes after the 10. Gold rate once a day, morning only. Switch: config.json `important_news_only`; the older `power_cut_only` rule (17 Dec) is off |
| YouTube hashtags | owner 28 Nov: 40 hashtags on every YouTube Short (YouTube allows 60) - 25 for the video (from its own keyword line; sensitive news gets general tags only), 5 for the page, 5 for the district, 5 for the area of the news (poster/yt_hashtags.py). The first line stays `#<Page> #TamilNews #Shorts`; title, hidden Tags, Instagram and Facebook are not changed. Switch off: config.json `"youtube_hashtags": false` |
| Add news (backend) | owner 28 Nov: a news typed in the News360 Backend ("Add news": content, extra details, follow-up of an earlier post, link, picture, note with extra instructions) is taken within 5-10 minutes (research_free/backend_news.py, backend_news.yml), written by the usual writer chain, and posted on Instagram, Facebook and YouTube through every usual check. Only the logins in the store setting DASH_POSTERS may add news. A follow-up is never held as a duplicate of the news it continues; the owner's own words are not fact-checked against a link |
| Campaigns (backend) | owner 28 Nov: a sponsor's ad in the bottom space of news reels, added in the News360 Backend ("Campaigns": sponsor, title, message, picture, pages, start / end date, every news or a number a day or a number in total, normal / priority / all news, notes). A SAMPLE reel is made first (poster/promo.py samples, promo.yml) and shown in the backend; the ad reaches posted reels ONLY after the owner presses Approve there. Reject, or Retry sample with points. A second source beside the Google Form promotions; caption says "Sponsored: name" |
| Posting time | owner 21-24 Dec (config time_shape): posts go out 24 hours a day, inside the block limits of the row Daily cap; urgent news never waits for a block. 5 minutes between two posts, 30 minutes between two power-cut reels. News rounds 6 a day (00:15, 04:15, 08:15, 12:15, 16:15, 20:15 IST); power-cut check every 30 minutes 05:15-22:15 |
| Errors and blocks | owner 27 Nov: after an error 5 tries 10 minutes apart, then 1 try 1 hour later, then Hold - never retried at once; a temporary block waits the time the platform states, else 2 hours on Instagram; a Facebook limit with no stated time waits 6 hours, doubled each time it comes back within 12 hours (at most 48 hours). No manual work for the owner (config.json owner_emails false) |
| Format | Every news is a reel of at most 45 seconds; low-view kinds of news go out together as one carousel (Daily cap) |
| Voice | **Valluvar only** (free edge-tts `ta-IN-ValluvarNeural`). Google voices are never used, even if a Google key exists |
| Follow line | Spoken last, in English: "Follow Trichy Three Sixty for more local news." (owner 24 Dec: the same on every page) |
| Images | Up to 3 new AI pictures per reel (cover, detail, wide shot), made from the news itself, no text or logos. Free services first (Cloudflare, Pollinations, NVIDIA ...); paid FAL only when all of them fail. The source article's photos are never used (owner 16 Dec, copyright); a power cut gets the owner's own pictures |
| Writing | Free models first (Gemini, then Groq); paid Claude Haiku only when every free model failed and `ANTHROPIC_API_KEY` is set. `rewrite.yml` uses free models only |
| Reel language | Formal news Tamil, no slang; everyday Tamil Nadu words in voice, subtitles and cards (பஸ், டூவீலர், போலீசார், கலெக்டர் ...); dates always with the month |
| Website | `poster/website.py` sends a posted story to the shared site only when the secret `WEBSITE_INGEST_KEY` is set (`post.yml` passes it); without it nothing is sent |
| Separation | Own accounts and keys, so Namakkal's free API limits are never used; bridge e-mails tagged `TRICHY360` |
| Privacy | Personal project; bot commits as `news360-bot`; no office account, office email or Claude lines in commits |

## Main files

| Path | What |
|---|---|
| `research_free/collect.py`, `allnews.py`, `sources.py` | collection, Trichy district checks, queue, writer, image |
| `research_free/rules.md`, `examples.json`, `names.py` | writing rules and spoken-word fixes |
| `poster/post.py` | posting checks, prime time, daily cap, Instagram publishing |
| `poster/freshness.py` | stale / duplicate / power-cut timing rules |
| `poster/config.json` | voice (Valluvar), prime time, design switches |
| `reel/reel4.py` | reel renderer (pictures, camera moves, voice, opening, dates) |
| `apps_script/Code.gs` | Google Sheet bridge for the Trichy 360 account (set the `..._HERE` values; redeploy after changes) |
| `tests/test_regressions.py` | regression tests (run before every push) |

## Sheet bridge (apps_script/Code.gs)

- Page key `trichy`, label `திருச்சி 360`, `post_to` `Trichy 360`, token property `IG_TOKEN_TRICHY` (refreshed weekly).
- Columns: same 31 as Namakkal; column 25 `spare_link` (unused), column 26 `trichy_link` (carousel link),
  27 `reel_link`.
- GET actions: `queue`, `posted_rows`, `token`, `voice`, `recent`, `ping`, `autoPending`.
  POST actions: `posted`, `error`, `addStories`, `archiveNews`, `reoffer`, `setImages`, `repost`.
- E-mail subjects: `TRICHY360 STORY`, `TRICHY360 REEL`, `[TRICHY360 IMAGES NEEDED]` ...

## Secrets (GitHub -> Settings -> Secrets -> Actions; values never in the repo)

BRIDGE_URL, BRIDGE_KEY, GEMINI_API_KEY, GROQ_API_KEY, NVIDIA_API_KEY, CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID,
CLOUDINARY_CLOUD, CLOUDINARY_PRESET; optional MISTRAL_API_KEY, OPENROUTER_API_KEY, GH_MODELS_TOKEN, FAL_KEY (paid image fallback), ANTHROPIC_API_KEY (paid writing
fallback), WEBSITE_INGEST_KEY, R2_* (picture store). Not used: GOOGLE_TTS_API_KEY. Local copies live only in `.env` (git-ignored).

## Run and check

```
python3 -m unittest discover -s tests        # regression tests (also run by tests.yml on every code push)
python3 tools/repost.py RN-158               # (Actions: repost) post a reel again after it was removed from Instagram
```

## Recent changes
<!-- recent-changes:start (updated automatically by .github/workflows/context.yml - do not edit by hand) -->
| Date | Commit | Change |
|---|---|---|
| 2026-12-25 | `99d841c` | stories shared / Instagram pause |
| 2026-12-25 | `2e8a699` | stories shared / Instagram pause |
| 2026-12-25 | `62360ed` | facebook RN-698 |
| 2026-12-25 | `3b42471` | posted RN-698 |
| 2026-12-25 | `4805a17` | stories shared / Instagram pause |
| 2026-12-25 | `5d51b8f` | autofix: corrected held news |
| 2026-12-25 | `f0b20b4` | powercut: notices written |
| 2026-12-25 | `5a83105` | Power cut: no false alerts, no double filing, namesake villages never lead |
| 2026-12-25 | `969f7ea` | stories shared / Instagram pause |
| 2026-12-25 | `84f85dd` | stories shared / Instagram pause |
| 2026-12-25 | `672a017` | pcpages: power cuts and news posted |
| 2026-12-25 | `d2243bf` | stories shared / Instagram pause |
| 2026-12-25 | `da230d1` | stories shared / Instagram pause |
| 2026-12-25 | `b643554` | stories shared / Instagram pause |
| 2026-12-25 | `678a8e1` | stories shared / Instagram pause |
| 2026-12-25 | `0fef9c3` | powercut: notices written |
| 2026-12-25 | `59e1d21` | stories shared / Instagram pause |
| 2026-12-25 | `1162884` | stories shared / Instagram pause |
| 2026-12-25 | `2f36d33` | pcpages: power cuts and news posted |
| 2026-12-25 | `2868218` | stories shared / Instagram pause |
| 2026-12-25 | `652c459` | stories shared / Instagram pause |
| 2026-12-25 | `0fabe35` | autofix: corrected held news |
| 2026-12-25 | `1282368` | stories shared / Instagram pause |
| 2026-12-25 | `fe2437c` | stories shared / Instagram pause |
| 2026-12-25 | `47d05e8` | powercut: notices written |
| 2026-12-25 | `b87eca3` | stories shared / Instagram pause |
| 2026-12-25 | `776bc68` | stories shared / Instagram pause |
| 2026-12-25 | `4fc9031` | stories shared / Instagram pause |
| 2026-12-25 | `f7648c2` | pcpages: power cuts and news posted |
| 2026-12-25 | `43729b4` | stories shared / Instagram pause |
<!-- recent-changes:end -->

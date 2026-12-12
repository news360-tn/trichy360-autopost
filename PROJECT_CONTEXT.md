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
| Daily cap | owner 27 Nov: 30 news a day per page on Instagram, Facebook and YouTube each (IST day; rasipalan / gold rate extra); after 30 only urgent news |
| YouTube hashtags | owner 28 Nov: 40 hashtags on every YouTube Short (YouTube allows 60) - 25 for the video (from its own keyword line; sensitive news gets general tags only), 5 for the page, 5 for the district, 5 for the area of the news (poster/yt_hashtags.py). The first line stays `#<Page> #TamilNews #Shorts`; title, hidden Tags, Instagram and Facebook are not changed. Switch off: config.json `"youtube_hashtags": false` |
| Add news (backend) | owner 28 Nov: a news typed in the News360 Backend ("Add news": content, extra details, follow-up of an earlier post, link, picture, note with extra instructions) is taken within 5-10 minutes (research_free/backend_news.py, backend_news.yml), written by the usual writer chain, and posted on Instagram, Facebook and YouTube through every usual check. Only the logins in the store setting DASH_POSTERS may add news. A follow-up is never held as a duplicate of the news it continues; the owner's own words are not fact-checked against a link |
| Campaigns (backend) | owner 28 Nov: a sponsor's ad in the bottom space of news reels, added in the News360 Backend ("Campaigns": sponsor, title, message, picture, pages, start / end date, every news or a number a day or a number in total, normal / priority / all news, notes). A SAMPLE reel is made first (poster/promo.py samples, promo.yml) and shown in the backend; the ad reaches posted reels ONLY after the owner presses Approve there. Reject, or Retry sample with points. A second source beside the Google Form promotions; caption says "Sponsored: name" |
| Posting time | owner 27 Nov: 06:00-22:00 IST every reel posts as soon as it is ready; 22:00-06:00 only urgent news. News is collected every 2 hours |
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
| 2026-12-13 | `9fda76c` | News reels (owner 13 Dec): our own news music (reel/newsmusic.py - mood from the news, 4 tracks a mood, 17 dB under the voice, end-card sting, -14 LUFS, config music.enabled); voice Valluvar +5% (reel_voice.ab A/B list, off); AI Illustration label kept but very small; no paper's name on the video; end card at most 1.8 s |
| 2026-12-13 | `e618756` | One news carousel a day (owner 12 Dec): only with 5-7 news (low-interest news and the news over the day's reel limit), at the page's best evening time from its own views (16:00 / 18:00 / 20:00, default 18:00); the watchdog follows that time |
| 2026-12-13 | `217d961` | News reel voice 40-60 s (owner 13 Dec): 66-103 words (Anbu +5% 14.6 letters/s, our scripts 7.96 letters/word, ~4 s cards), about 40 s by default, longer only for key points; never incomplete - a script that never says the place or leaves out a headline number is rewritten (follow line + ending already required); power cuts keep up to 160 words |
| 2026-12-12 | `70a3fb8` | stories shared / Instagram pause |
| 2026-12-12 | `3eede24` | stories shared / Instagram pause |
| 2026-12-12 | `1b0135d` | Top 5 removed (owner 12 Dec: not needed): top5.yml, poster/top5.py, top5 state, Top 5 mail (news360), the watchdog's Top 5 start and the Top 5 tests |
| 2026-12-12 | `eb7c16b` | Reel length (owner 12 Dec, ~5,200 reels: 35-45 s best, 55 s+ worst): news voice script 55-75 words (about 35-45 s with Anbu +5%), power cuts keep up to 160 words; sentence 1 of 6-9 words (1-5 words had the fewest views) |
| 2026-12-12 | `a6f5624` | stories shared / Instagram pause |
| 2026-12-12 | `e90ed2f` | Topic ranking (owner 12 Dec): no topic weight below 0 when news is picked or scored - Coimbatore's education -0.50 kept school news at rank 20-55 (13k-23k views on Kovai Minnal) |
| 2026-12-12 | `395505b` | stories shared / Instagram pause |
| 2026-12-12 | `5396708` | Writing (from Kovai Minnal, 12 Dec): a draft that keeps the paper's நாளை when that day is already today is sent back (freshness.tomorrow_is_late + run.day_problems in the free and Claude loops); OWN WORDS rule in rules.md |
| 2026-12-12 | `07bc5cf` | Like Kovai Minnal but first (owner 12 Dec): 20 news a day + 5 only for a power cut or a news our insights rate viral (max 25; a power cut is never stopped); 6 rounds 00:15/04:15/08:15/12:15/16:15/20:15 IST (45 min before Kovai Minnal's), 19 news a day, no extra; a written news posts as soon as it is ready 05:45-24:00 (night news at 05:45, power cut at any hour); power-cut check every 30 min 05:15-22:15 |
| 2026-12-12 | `d034f79` | Audit 12 Dec: held news are rewritten by Claude Haiku when the free models fail (every page, not only power cuts); a picked news that is ready and waiting its turn in the posting queue no longer turns the pick run red |
| 2026-12-12 | `d504f5c` | stories shared / Instagram pause |
| 2026-12-12 | `7cda7a9` | stories shared / Instagram pause |
| 2026-12-12 | `a277ef8` | First comment off (owner 12 Dec): no source comment on Instagram or Facebook; the 📰 Source line stays in the caption |
| 2026-12-12 | `597653d` | stories shared / Instagram pause |
| 2026-12-12 | `ad502a9` | stories shared / Instagram pause |
| 2026-12-12 | `f27aeb0` | stories shared / Instagram pause |
| 2026-12-12 | `32fc062` | Missed news (Kovai Minnal comparison, 12 Dec): Claude Haiku always writes when the free models fail (one more try after a transient error / bad JSON; no credit / wrong key stops Claude for the run, logged as an error, news kept for the next round); Groq 413 skips that model 30 min, one more Groq model; writer-busy news offered 4 times (was 2); Dinamalar own-story block read by newsid; a draft that shares no word with its article's headline is not filed; a story the paper filed on our district page is not refused for another place in its first lines |
| 2026-12-12 | `e2d0104` | stories shared / Instagram pause |
| 2026-12-12 | `030834c` | stories shared / Instagram pause |
| 2026-12-12 | `4c90ab7` | stories shared / Instagram pause |
| 2026-12-12 | `3bb4d2a` | stories shared / Instagram pause |
| 2026-12-12 | `842470b` | Facebook only for news that did well on Instagram: 2 h after the post, the page's top 30% of views (last 3 days) go to Facebook, the rest stays Instagram only; a power cut never waits (config facebook_views, all pages) |
| 2026-12-12 | `b8bb7ae` | stories shared / Instagram pause |
| 2026-12-12 | `90d5a2a` | stories shared / Instagram pause |
| 2026-12-12 | `36dbf37` | Facebook on Meta-limited pages (Erode, Karur, Tirupur, Trichy - 368 since 7-8 Dec): only important news (power cut / urgent, best topics, owner news), 5 a day, only today's news, no rasipalan / gold / carousel / top 5; a repeated limit waits up to 48 h (config facebook_limited) |
| 2026-12-12 | `2c8cbca` | stories shared / Instagram pause |
| 2026-12-12 | `32d6d2c` | stories shared / Instagram pause |
<!-- recent-changes:end -->

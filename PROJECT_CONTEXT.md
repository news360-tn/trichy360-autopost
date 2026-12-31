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
every 30 min   statewide.yml     news360.tn (Instagram only, poster pages as a reel, music only): one statewide useful news a run, 15 a day, 06:00-22:00
by hand        research_free.yml (one article link: manual_url) and write_stories.yml - they have no schedule on this page
```

## Rules the owner decided (keep them)

| Area | Rule |
|---|---|
| News scope | Only Trichy-district news, published today or yesterday. Every other district is not ours, even when close. The place names are in `research_free/allnews.py`, `research_free/towns.json` and `poster/post.py` |
| One page | Only திருச்சி 360. No second page, no collaborator, no Rasipuram routing |
| Priority | owner 27 Nov: by this page's Instagram views per topic (research_free/learned.json); urgent = an upcoming power cut (first) or a topic whose reels often pass 10,000 views (1 in 5) |
| Never miss news | Everything eligible is queued and written; duplicates and other-district news are skipped; nothing eligible is dropped |
| Daily cap (only while `news_poster` is off) | owner 24 Dec: 24 normal news a day per page (IST day; post.yml DAILY_CAP); up to 25 (DAILY_MAX) only a must topic or a news this page's insights rate viral; a power cut is outside the count and always goes. At most 3 / 5 / 4 / 2 / 4 / 4 / 2 normal news in the blocks 00-06, 06-09, 09-12, 12-15, 15-18, 18-21, 21-24 h and 1-2 in any hour (config time_shape, poster/timeshape.py). The evening reserve is off. A news the cap keeps back goes in the news carousel (lowcar: 5-7 news in one Instagram post, at most 2 a day). Rasipalan / gold rate / carousel not counted |
| Reels + posters, 30 a day | owner 28 Dec, one switch `news_poster` in `poster/config.json`: 30 normal news a day on Instagram for this page, at least 15 minutes apart, 15-20 reels and the rest portrait posters: ONE page for a simple news, else 2 or 3 airy pages (owner 29 Dec; a text is never crowded, cut or left out). Which is which (owner 30 Dec, `newsposter.decide()`, the reason stands in the log as `format: poster/reel - why`): always a reel = power cut (outside the count), urgent / must-see news and everything sad or criminal (`SENSITIVE`: death, accident, arrest, theft, smuggling, bribe, threat, missing person ...); the other news get the page's learned score (`research_free/learned.py`) plus a small `lean()` for the kind of news: the best are reels, the rest posters; the day limits come last (6 weeks of insights: the reels keep 78% of the views and 86% of the best news). `poster/newsposter.py` = choice and text (only sentences of the checked caption), `poster/posterdesign.py` = the look (owner 30 Dec: "look like a news poster, colours and design from the content, no fixed theme, brush strokes"): the news gives the colours (theme of its subject in several tones, never the tone of the page's last poster) and the kind of news the layout (`LAYOUTS`); the headline is painted: `brush` = each line on its own dry-brush stroke, `stroke` = only the key line, `paint` = the whole headline on one torn band; the amount of text decides which layouts come first (`size_of`); the design is saved with the post (`design` in `poster/posted/*.json`) and the page's next posters look different. A picture is used only when the check says that it shows this news (`imagegen.matches(..., poster=True)`), else the poster is made without a photo. The reel design is separate and unchanged. The poster's one picture comes from the library or a free service, never a paid one. Facebook and YouTube are unchanged: reels only. Instagram takes 50 posts of a page in 24 hours: the last 6 are kept for power cuts, the rasipalan and the gold rate, the last 3 also from urgent news (`quota_keep` in `poster/config.json`, `quota_keep()` in `poster/post.py`). |
| Political news | owner 29 Dec: posted again like any other news of the district (`topic_mix.drop` in `poster/config.json` is `[]`; `["politics"]` drops it). Neutral words only (`research_free/rules.md`), a paper's gossip column stays out, state-only politics is still no district news. The day limit stays 30, so crime, accident, civic and weather news still go first. |
| News sitemaps | owner 28 Dec: `research_free/sitemaps.py` reads the news lists the Tamil papers publish themselves (named in their robots.txt), beside the district pages and the Google / Bing searches |
| Madurai / Ranipet / Kallakurichi | `poster/pcpages.py` (power cuts) and `poster/pcnews.py` (news): 3 pictures per news reel (owner 27 Dec), library or free services only. Owner 28 Dec: up to 15 news a day each, plain local news too after the important ones (`poster/pcpages.json` news_daily_max, news_local). Owner 30 Dec: posters on these pages too, the same choice and look as on the other pages: at most 10 reels and 7 posters of the 15 (`news_poster` in `poster/pcpages.json`); a poster goes to Instagram only |
| news360.tn (statewide) | owner 29 Dec: `poster/statewide.py`, settings `poster/statewide.json`: only news useful in the whole state (jobs, government notices and schemes, exams, rain, trains and buses, prices, health); no crime, no party politics, no one-district news. Poster pages (1 to 3), 15 a day, a daily maximum per kind. Owner 31 Dec: the pages go out as a reel (`poster/slidereel.py`): each page 5 seconds (5, 10 or 15 s), background music only, no voice; `"as_reel"` and `"slide_seconds"` in `statewide.json`. When the video cannot be made or Instagram does not take it, the pages go out as pictures. Only this page: every other page keeps its posters and spoken reels. Secret `IG_TOKEN_NEWS360TN` (60 days, refreshed every run); the job does nothing until it is set. |
| Rasipalan + gold rate | One reel per group on Instagram (owner 27 Dec): Namakkal 360 with Salem, Karur; Coimbatore 360 with Erode, Tirupur, Trichy (`poster/collab.py` GROUPS, `rasipalan/rasi_daily.py` COLLAB_GROUPS). At most 5 pages in one collaboration. Rasipuram 360: none of the two, only news. Madurai / Ranipet / Kallakurichi 360: only news and power cuts for now, added to the groups when they have more followers |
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
| Picture library | Owner 26 Dec: ready-made pictures shared by all pages (news360-autopost: full pictures in the Releases `library-1`, `library-2` ..., catalog.json and thumbs/ in the branch `library-pictures`). `research_free/imagelib.py` uses one only when the headline words fit AND two vision models both give 90+ of 100 for this news; at most 2 per reel, the FIRST picture is an opening picture of the kind of news (arrest, fraud, farming, temple ...; `themes`, two models give 75+) or new (Madurai, Ranipet and Kallakurichi have one picture per reel: a close library picture, else an opening picture, else new), power cuts never. The same page does not use a picture twice on one day, another page any time (`research_free/archive/library_used.json`). Nothing close enough = all pictures are made new. Settings: `image_library` in poster/config.json. Read first from the PRIVATE repo `news360-library` (secret `LIBRARY_KEY`, a read-only deploy key of that repo only), else from the public copy; the public copy stays until about a week after the private one works well live |
| First comment, caption, end card | Owner 26 Dec: first comment on every news except a power cut: source, date, link, one line for its kind of news (`COMMENT_PURPOSE` in poster/post.py). How to ask for a correction / update / removal (comment and the small box on the END card) only on crime, death / accident, court, missing-person, sexual-offence and politics news. Caption: apply link (from the article), source and link just above the hashtags; a power cut names no source. `first_comment_all: false` = sensitive news only |
| Writing | Free models first: Gemini flash (20 calls a day per model), then Flash-Lite (about 500), then Groq. A draft with problems is repaired by short prompts (`research_free/mend.py`), not written again. Paid Claude Haiku is the backup (owner 27 Dec): it writes when no free model answers and repairs what they could not (3 calls a news at most); a power cut our code can write is never paid for; owner 29 Dec: only a news that would be lost is paid for - what is left of its form (line lengths, a voice up to 10% short) goes out as it is; `autofix.py` uses it in the last try only. `rewrite.yml` uses free models only |
| Checks that held right news | Owner 27 Dec: the writer turns நேற்று / சனிக்கிழமை / 24-ஆம் தேதி into a date counted from the article's published day; `research_free/daynote.py` tells the fact-checker those dates and drops a flag that is only about one of them (a wrong date is still a problem). `validate.py` `_home_words()`: only the word with the place ending is a home town (சிறுமி, வயது, ஆற்றில் are not). A voice script up to 2 words short posts. |
| Picture check | Owner 29 Dec: `imagegen.matches()` is told that the picture is an illustration: it refuses another subject, another country, deformed people and large boards with garbled letters. Before, it asked for proof of the real event and refused 3 of 4 good pictures. A second try is made by the free services only |
| Skip rate | Owner 29 Dec: `poster/insights.py` keeps `reels_skip_rate` (share of viewers gone in the first 3 seconds) of every reel, also in its `r24` / `r48` numbers. Never ask it together with `reposts`: one refused metric refuses the whole call |
| Shared news score | Owner 29 Dec: `research_free/sharedscore.py` learns ONE score from the reels of all 7 district pages (headline words + topic, 2-35 days old; the other pages' `history.json` are read from their public repositories). `poster/insights.py` renews `poster/insights/shared_score.json` at most every 12 hours. `learned.news_score` uses it for 'reel or poster' and the order of the ready news; the pick from the papers keeps the page's own engine. File missing or older than 10 days = the own engine. The same file in every repository |
| Same-name towns | Owner 29 Dec: `research_free/samename.py` - a town that exists in two districts (Narasingapuram, Puduchatram, Kolathur) is refused when the headline or first lines put the other district right before it and never name ours. Called by `allnews.written_elsewhere`. Owner 30 Dec: `place_elsewhere` also reads the story's own place line ('ஆத்தூர், செங்கல்பட்டு', Salem RN-1173) and 'X மாவட்டத்தில்' in the first sentences; called by `districtguard.wrong_district` before every post. The same file in every repository |
| Own district only | Owner 30 Dec: a page tells only its own district's news. `poster/districtguard.py` (same file in all 7 repos): `no_place_of_ours` refuses a news that names no place of ours in headline, place line or script and is not on our page of the paper (star list on Erode, RN-1138); a place of a comparison ('ஸ்ரீரங்கத்தைப் போல', Trichy RN-719) does not count. `PAGE_TOWNS` = towns of every page's district; one of a sister district is refused also on our own page of the paper (கபிலர்மலை on Karur, RN-843), except in train news. A leader's name is no place: `no_leaders` ('எடப்பாடி பழனிசாமி' and in party news the bare 'எடப்பாடி'), so his statements in Chennai are not Salem news (RN-1111, RN-1142); what he does in the district stays. Works at the pick (`article_problem`), at the posting gate (`wrong_district`) and once more on the article itself right before posting (`sourcematch.elsewhere`). Tests: `tests/test_own_district_only_30dec.py`. |
| Seat of an MP / MLA | Owner 30 Dec (Trichy RN-770 'திருச்சி எம்பி அருண் நேரு', his seat is Perambalur): `sourcematch.no_made_up_seat` leaves the town before எம்பி / எம்எல்ஏ out when the article never joins the two; a headline keeps the town as 'திருச்சி: ...'. Runs when a story is written and once more before it is posted. Tests: `tests/test_seat_30dec.py`. |
| Own district only: Madurai, Ranipet, Kallakurichi, news360.tn | Owner 30 Dec: `pcnews.places_of` reads the same town lists; திருவெண்ணெய்நல்லூர், பெரியசெவலை, அரகண்டநல்லூர் (Viluppuram district) and திருவலம் (Vellore district) left the lists of Kallakurichi / Ranipet in `poster/pcpages.json`. `statewide.district_notice`: an article about one district only (dateline 'தேனி:' and no word of the whole state) is not posted on news360.tn; travel news and Chennai are not judged. Tests: `tests/test_own_district_pages_30dec.py`. A notice that holds for every district stays, also when a district reporter sent it (`EVERY_DISTRICT`: "மாவட்டம் வாரியாக", dge.tn.gov.in). |
| Reel without a picture (Madurai, Ranipet, Kallakurichi) | Owner 30 Dec: when the picture service refuses every picture of a reel, `pcnews.run_news` makes a poster with a topic picture instead (`may_be_poster`); crime, accident, death and urgent news stay reels on the designed background |
| Names and addresses | Owner 29 Dec: an ADULT accused may be named, with the town or area only - never the home street or door number (`research_free/legal.py` accused_street; the street where it happened and a victim's address may be told). A person UNDER 18 is never named in crime, accident, death, missing or other sensitive news, but is named in good news (`research_free/pocso.py` minors_named). In POCSO / sexual-offence news nobody is named. A held story is written again by `autofix.py` |
| Suicide news | A suicide is recognised by the word or by a clear method with a death or a hospital (`legal.is_suicide`), and in an article also by its address and opening lines (`legal.suicide_article`): only the owner's tick posts it. The method is never told and the helpline line is always in the caption |
| Reviews | A review of a book, a novel, a film or a story is not news and is never written (`research_free/reviews.py`); a book fair or a release function in the district is |
| Star lists, photo stories | A list of film / sports stars, a year's rewind or a photo story (`/ampstories/`, `/photo-story/`) is not written, unless its headline names a place of the district (29 Dec, `research_free/reviews.py`). A known person whose name holds a place name (Priya Bhavani Shankar) is no place: `NOT_PLACE` in `research_free/allnews.py`. |
| Event in another district | A report that opens with a place elsewhere and names our district only as somebody's home is not our news, unless its headline names a place of ours (29 Dec, `poster/districtguard.py` `dateline_elsewhere`; Madurai / Ranipet / Kallakurichi: `poster/pcnews.py` in trichy360). |
| Same news twice | 30 Dec: `freshness.same_step` - a case in the news every day (one murder, one accident) has no rare words left, so the newer headline is compared with the headline and script of the earlier story (2 days). Nothing new in it = a duplicate, at writing (`collect.is_dup`) and at posting (`post.ig_duplicate`). A new arrest, verdict, number, town, party or reaction stays news. |
| Two papers, one news | 30 Dec: `freshness.same_copy` - every pick round is automatic, so every news was "picked" and passed by the duplicate check. A picked news is now compared with the news already on the page (`post.picked_copy`, 36 hours) and at writing (`collect.is_dup`): headlines and scripts must both agree. A news ticked by hand and a power cut are not stopped by it. |
| Misprinted total | 30 Dec: `legal.total_misprint` (in `known_issues.ISSUES`) - a total that differs in one or two digits from the men + women given beside it is refused, and the writer uses the round figure. |
| Far towns | 30 Dec: `districtguard.FAR_TOWNS` - towns of far districts that no page's own list had. A town a page has as its own is not affected. |
| Names that exist twice, checker's own knowledge | 30 Dec: `research_free/samename.py` `DOUBLE` - Kollimalai (Nilgiris), Sivagiri (Kerala, Tenkasi), Kolathur (Chennai) and Attur (Chengalpattu) are read by the words of the article: when it names the other place, the name is no place of ours; a place line that ends with another state (`OUTSIDE`) is refused. The fact check uses only the article: `daynote.fine` drops a flag that calls the ARTICLE wrong by outside knowledge (Trichy RN-774 was stopped because the checker "knew" who governs). A news that our own check refuses, or whose caption is too long, waits alone (`NEWS_ONLY` in `poster/post.py`); it never pauses the page any more. The four rule files are the same in all 7 repos. Tests: `tests/test_double_names_30dec.py`. |
| Cinema news | 30 Dec: a cinema page of a paper is our news only when it tells that something happens IN a place of ours (`poster/districtguard.py` `CINEMA_URL`, `happens_here`; the same file in all 7 repos): Coimbatore RN-1686 was a wage deal in Chennai that named Coimbatore in passing. Test: `tests/test_cinema_news_30dec.py`. |
| Thief's home | Owner 31 Dec: the home of a thief does not make a theft our news (`poster/districtguard.py` `event_title`, `undated`, same file in all 7 repos; Madurai, Ranipet, Kallakurichi: `pcnews.relevant` in trichy360). Two arrests, at Sembatti (Dindigul) and Rajapalayam, were told because the headline named the thief's town; Dinakaran's dateline with the day in it ('நிலக்கோட்டை, டிச. 31: ...') is read as a dateline now. A person from here who died elsewhere is judged as before. Test: `tests/test_thief_home_31dec.py`. |
| Two papers, two dates | Owner 31 Dec: a second paper's report of a posted event is stopped also when its headline is worded differently (`poster/freshness.py` `same_copy`: same first word, half of the headline words, and the rare words or the same amount; `_NAME` reads 'என்பவரின் மகன் X, என்பவர்'). The double check reads the text the fact check corrected (`poster/post.py` `checked_text`), and is asked once more after a correction. A day word with its own date beside it is that date (`_DAY_PAIR`: 'இன்று (டிசம்பர் 31)' never becomes 'டிசம்பர் 30ஆம் தேதி (டிசம்பர் 31)'). Madurai, Ranipet, Kallakurichi: a news whose own headline names only another district's town is held (`poster/pcnews.py` `told_elsewhere`). Tests: `tests/test_double_and_date_31dec.py`, `tests/test_told_elsewhere_31dec.py` |
| Reels without a picture | 30 Dec: Madurai, Ranipet and Kallakurichi: when the free services make no new picture (or too few), up to 3 opening pictures of the shared library for this kind of news are used (`poster/pcnews.py` `SPARE`, `spare_pictures`): only ones without an accused person or a victim, none twice on a page in a day, no cost. A news that may be a poster and has no picture becomes a poster, as before. Test: `tests/test_spare_pictures_30dec.py`. |
| Website: missing news | 30 Dec: workflow `website-backfill` with `missing` on (default) sends only the posted stories the site does not have (`poster/website.py` `only_missing`), without the ones today's rules refuse, free models only. Used once for the posters of 28 and 29 Dec. Test: `tests/test_website_missing_30dec.py`. |
| Opening headline length | hl1 up to 40 and hl2 up to 28 letters are asked for. A longer one stays whole (up to 64 / 44, the reel wraps it) and loses only words that describe, never who, whom or where (29 Dec, `validate.fit_headline`). |
| How to apply | Owner 29 Dec: a job, training, scheme, admission or exam news tells the portal, last date, office, documents, official number and e-mail that the article gives - nothing is guessed. `research_free/viral.py` adds the address and number to the caption and the website block; the voice says the portal by its Tamil name |
| New pictures | NVIDIA FLUX.2 klein takes at most 800 characters of prompt (`imagegen.short_prompt`). One timeout, a too long prompt or the content filter never put it away for the run (owner 29 Dec) |
| Pilot 29 Dec - 5 Jan (Trichy and Karur only) | `topic_mix.weight_adj` civic 0.3, weather 0.3 (were 0.9), jobs 0 (was -0.6), and the rule "CRIME, ACCIDENT AND DEATH NEWS: SMALL PLACE, THEN WHO" in `research_free/rules.md`. Judge it on 5 Jan against the other five pages in the same days, not against the weeks before (views rise on every page in the holidays). Low-view news stay single posts: one carousel of 5-7 news had about 3,000 views, the same news as single posts about 6,800 together |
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
| 2026-12-31 | `7788863` | A LINK comment gets the full news link as a private message; the reel's voice, end card, caption and first comment say so |
| 2026-12-31 | `246fa85` | stories shared / Instagram pause |
| 2026-12-31 | `f4fe79a` | stories shared / Instagram pause |
| 2026-12-31 | `9fc2897` | statewide: news posted |
| 2026-12-31 | `d24ec27` | stories shared / Instagram pause |
| 2026-12-31 | `e331ad9` | powercut: notices written |
| 2026-12-31 | `e828fd5` | stories shared / Instagram pause |
| 2026-12-31 | `360e5f8` | stories shared / Instagram pause |
| 2026-12-31 | `a77ed4a` | stories shared / Instagram pause |
| 2026-12-31 | `136a708` | Check whether a page may answer a LINK comment with a message (nothing is sent) |
| 2026-12-31 | `56f7301` | A second paper's report is stopped, a day word keeps its own date, a scheme's age stays, a leader is no town |
| 2026-12-31 | `edc399b` | stories shared / Instagram pause |
| 2026-12-31 | `edcdfaf` | statewide: news posted |
| 2026-12-31 | `886dad5` | stories shared / Instagram pause |
| 2026-12-31 | `f0684e4` | autofix: corrected held news |
| 2026-12-31 | `63a01c7` | stories shared / Instagram pause |
| 2026-12-31 | `cad360e` | powercut: notices written |
| 2026-12-31 | `119aa47` | stories shared / Instagram pause |
| 2026-12-31 | `07410f4` | stories shared / Instagram pause |
| 2026-12-31 | `8f85991` | pcpages: power cuts and news posted |
| 2026-12-31 | `2904b74` | stories shared / Instagram pause |
| 2026-12-31 | `ccbd191` | stories shared / Instagram pause |
| 2026-12-31 | `4fac142` | stories shared / Instagram pause |
| 2026-12-31 | `3f15668` | powercut: notices written |
| 2026-12-31 | `a2aefb0` | stories shared / Instagram pause |
| 2026-12-31 | `40b6336` | stories shared / Instagram pause |
| 2026-12-31 | `8b936e5` | stories shared / Instagram pause |
| 2026-12-31 | `8743ba1` | autofix: corrected held news |
| 2026-12-31 | `4ef26ac` | stories shared / Instagram pause |
| 2026-12-31 | `e55c380` | A thief's home town does not make a theft our news; the day in a dateline is read |
<!-- recent-changes:end -->

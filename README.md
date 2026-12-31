# Trichy 360 - Instagram news page (LIVE)

Copy of the Salem 360 setup (12 Nov 2026). **Live**: the `LIVE` file is present and posting runs on GitHub Actions (status checked 26 Dec 2026). Owner rules, main files and recent changes: see `PROJECT_CONTEXT.md`.
Setup checklist used when the page was copied (12 Nov): districts and places, news sources, power-cut sources, hashtags, Sheet and Drive ids, Instagram handle (placeholder).

## How it runs
News is collected and written by `pick.yml` (6 rounds a day) and `powercut.yml` (every 30 minutes, 05:15-22:15 IST), and posted by `post.yml`
(every 5 minutes): at most 24 normal news a day on Instagram and 10 posts a day each on Facebook and YouTube; power cuts always go.
`research_free.yml` and `write_stories.yml` have no schedule here - they are started by hand.
`pcpages.yml` in this repository also runs Madurai 360, Ranipet 360 and Kallakurichi 360 (Instagram only); `statewide.yml` runs news360.tn (statewide useful news; its poster pages go out as a reel, 5 seconds a page, music only).

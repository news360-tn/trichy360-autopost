# Trichy 360 experimental reel preview

This isolated workflow creates a **preview-only 1080×1920 Tamil news Reel** using FFmpeg and existing still images. It does not call production poster/reel/publishing code.

## Visual design

Each scene is composed into a consistent premium Tamil news-poster layout inspired by the supplied reference: red/yellow location header, photo-led main area, yellow category strap, bold Tamil headline, white bullet-information panel, exact official logo, and red social footer with page count. Gentle pan/zoom animates each completed poster. The official logo is read from `kit/logo_trichy.png`; the source logo file is not edited. The footer handle is currently `@trichy360.official`.

## Inputs

Place in `experimental_i2v/input/`:

- `story.json` with headline, location, actual event_date, source_name, HTTPS source_url, `tamil_proofread: true`, and reviewed `narration_text` (unless voice audio is supplied).
- 3–5 images named `scene_01.jpg`, `scene_02.jpg`, etc.
- Optional `voice.wav`, `voice.mp3` or `voice.m4a`.

Optional `scenes` array in story.json provides per-slide text. It must have one object per image. Each object may include `strap`, `headline`, and `bullets` (up to three short bullet points). If omitted, the main story headline is used on every slide.

Example:
```json
{
  "headline": "மாதிரி செய்தித் தலைப்பு",
  "category": "மாவட்டச் செய்திகள்",
  "location": "திருச்சி | திருச்சி மாவட்டம்",
  "event_date": "2026-12-01",
  "source_name": "செய்தி வெளியிட்ட ஊடகம்",
  "source_url": "https://example.com/article",
  "narration_text": "மனிதரால் சரிபார்க்கப்பட்ட செய்தி வாசிப்பு உரை.",
  "tamil_proofread": true,
  "scenes": [
    {"strap":"முக்கிய அறிவிப்பு","headline":"முதல் காட்சிக்கான தலைப்பு","bullets":["முக்கிய விவரம் ஒன்று","முக்கிய விவரம் இரண்டு"]},
    {"strap":"அதிகாரிகள் ஆய்வு","headline":"இரண்டாம் காட்சிக்கான தலைப்பு","bullets":["சரிபார்க்கப்பட்ட தகவல்"]},
    {"strap":"பொதுமக்கள் கவனத்திற்கு","headline":"மூன்றாம் காட்சிக்கான தலைப்பு","bullets":["செய்தியின் முக்கிய அம்சம்"]}
  ]
}
```

Example values are placeholders, not real news. Check all facts, Tamil text, source, date, and image suitability before setting `tamil_proofread` to true. Use the AI illustrative-visual disclosure where applicable. Never imply generated illustrative images are documentary photographs.

## Run

The GitHub Actions workflow is **manual-trigger only**. Open Actions → Experimental Reel Preview → Run workflow, select `main`, and enter `PREVIEW`. It runs tests, renders the video, and uploads the MP4 plus caption metadata as an artifact.

No push trigger, schedule, auto-posting, or production workflow changes are part of this experimental workflow. Review the whole video and source before any manual publication.

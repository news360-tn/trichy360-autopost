# Trichy 360 experimental reel preview (no video-generation model)

This is an isolated, preview-only workflow. It does not change or call the production poster, reel, scheduling, or publishing code.

## Cost and design

No video-generation model, ComfyUI server, GPU, or video API is used. FFmpeg animates 3–5 existing still images with gentle pan/zoom motion and clean cuts. The only optional external cost is whatever was spent creating the still images. The workflow itself uses free open-source tools. When no narration file is supplied, it uses the free Edge TTS Tamil neural voice `ta-IN-ValluvarNeural` to synthesize the reviewed narration text.

## Inputs

Place these files in `experimental_i2v/input/`:

- `story.json` — headline, local area, actual event date, source name and URL, plus the Tamil proofreading approval.
- `scene_01.jpg` through `scene_03.jpg` (3–5 PNG/JPG images).
- `voice.wav`, `voice.mp3` or `voice.m4a` — optional existing narration. If absent, include a human-reviewed `narration_text` field in `story.json`; the workflow generates free Tamil speech using Microsoft Edge TTS `ta-IN-ValluvarNeural` (+12% rate, +4Hz pitch). No paid voice API is used.

Example `story.json`:

```json
{
  "headline": "மாதிரி செய்தித் தலைப்பு",
  "location": "திருச்சி, திருச்சி மாவட்டம்",
  "event_date": "2026-11-30",
  "source_name": "செய்தி வெளியிட்ட ஊடகம்",
  "source_url": "https://example.com/article",
  "narration_text": "மாதிரி செய்தி வாசிப்பு உரை.",
  "tamil_proofread": true
}
```

Use the real event date, not the date the reel is made. Confirm the source URL and all facts. Set `tamil_proofread` to true only after a human has checked the Tamil wording, names, date and location. Example values above are placeholders, not a news story. The narration text must also be fact-checked and proofread before setting `tamil_proofread` to true.

The exact logo is read from `kit/logo_trichy.png` and is placed top-right without editing it. The video includes the disclosure: **AI மூலம் உருவாக்கப்பட்ட பிரதிநிதித்துவக் காட்சிகள்**. Keep the article URL in the generated caption metadata / first comment.

## Run locally

Requirements: Python 3.11+, FFmpeg with libx264, ffprobe, Pillow, and a Tamil-capable Noto font.

```bash
python -m pip install -r experimental_i2v/requirements.txt
python experimental_i2v/build_preview.py
```

The MP4 and `caption_metadata.json` are written to `experimental_i2v/output/`. The output is 1080×1920 at 30 fps. The script checks the rendered file with ffprobe.

## GitHub Actions

The `Experimental Reel Preview` workflow is manual-only (`workflow_dispatch`) and requires the confirmation word `PREVIEW`. It runs tests, renders from committed input files and uploads a preview artifact. It has read-only repository permissions and contains no social-media publishing step. Add real inputs to the ignored input folder on your own machine; do not commit private voice recordings or unpublished material unless you intend them to be stored in the repository.

## Safety boundary

This is an experimental renderer only. It does not auto-post to Instagram, Facebook or YouTube, does not change production settings, and does not invoke the production workflow. Review the complete Tamil reel and source details before any manual use.

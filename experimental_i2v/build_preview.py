#!/usr/bin/env python3
"""Preview-only Trichy 360 reel renderer: still-image motion + FFmpeg, no video model."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "experimental_i2v" / "input"
OUTPUT = ROOT / "experimental_i2v" / "output"
STORY_FILE = INPUT / "story.json"
LOGO = ROOT / "kit" / "logo_trichy.png"
W, H, FPS = 1080, 1920, 30
DISCLOSURE = "AI மூலம் உருவாக்கப்பட்ட பிரதிநிதித்துவக் காட்சிகள்"


def fail(message: str) -> None:
    raise ValueError(message)


def validate_story(story: dict, today: date | None = None) -> None:
    required = ("headline", "location", "event_date", "source_name", "source_url")
    for key in required:
        if not isinstance(story.get(key), str) or not story[key].strip():
            fail(f"story.json: '{key}' must be a non-empty string")
    try:
        event_date = date.fromisoformat(story["event_date"])
    except ValueError:
        fail("event_date must use YYYY-MM-DD")
    if event_date > (today or date.today()):
        fail("event_date cannot be in the future; use the actual event date")
    parsed = urlparse(story["source_url"])
    if parsed.scheme != "https" or not parsed.netloc:
        fail("source_url must be a valid HTTPS article URL")
    if story.get("tamil_proofread") is not True:
        fail("Human Tamil proofreading is required: set tamil_proofread=true only after review")


def find_font() -> str:
    candidates = [
        os.environ.get("TRICHY_TAMIL_FONT", ""),
        "/usr/share/fonts/truetype/noto/NotoSansTamil-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansTamilUI-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansTamil-Regular.ttf",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    fail("Tamil font not found. Install fonts-noto-core or set TRICHY_TAMIL_FONT.")
    return ""


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
    except Exception:
        return ImageFont.truetype(path, size)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def make_overlay(story: dict, font_path: str, destination: Path) -> None:
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    # Readable, restrained editorial panels; text is rasterized with a Tamil-capable font.
    draw.rounded_rectangle((42, 70, 1038, 590), radius=34, fill=(5, 18, 32, 205))
    title_font = load_font(font_path, 58)
    meta_font = load_font(font_path, 34)
    small_font = load_font(font_path, 28)
    y = 115
    for line in wrap_text(draw, story["headline"], title_font, 900)[:4]:
        draw.text((88, y), line, font=title_font, fill=(255, 255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0, 180))
        y += 82
    y = max(y + 15, 420)
    for line in wrap_text(draw, story["location"], meta_font, 900)[:2]:
        draw.text((88, y), line, font=meta_font, fill=(255, 224, 125, 255))
        y += 48
    draw.text((88, y + 8), f"தேதி: {story['event_date']}", font=small_font, fill=(245, 245, 245, 255))
    draw.rounded_rectangle((42, 1690, 1038, 1845), radius=26, fill=(5, 18, 32, 205))
    disclosure_font = load_font(font_path, 30)
    draw.text((72, 1728), DISCLOSURE, font=disclosure_font, fill=(255, 232, 170, 255))
    draw.text((72, 1784), f"ஆதாரம்: {story['source_name'][:48]}", font=small_font, fill=(255, 255, 255, 255))
    overlay.save(destination)


def run(command: list[str]) -> None:
    subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def probe(path: Path) -> dict:
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
    ], text=True)
    return json.loads(raw)


def validate_render(path: Path) -> None:
    info = probe(path)
    videos = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
    audios = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
    if not videos or not audios:
        fail("Rendered MP4 must contain both video and narration audio")
    video = videos[0]
    if (video.get("width"), video.get("height")) != (W, H):
        fail("Rendered video dimensions are not 1080x1920")
    if video.get("r_frame_rate") != "30/1":
        fail("Rendered video frame rate is not 30 fps")
    if float(info.get("format", {}).get("duration", 0)) <= 0:
        fail("Rendered MP4 has invalid duration")


def build() -> Path:
    for binary in ("ffmpeg", "ffprobe"):
        if not shutil.which(binary):
            fail(f"{binary} is required")
    if not STORY_FILE.is_file():
        fail(f"Missing {STORY_FILE}; add story.json and scene images")
    if not LOGO.is_file():
        fail(f"Official logo missing: {LOGO}")
    story = json.loads(STORY_FILE.read_text(encoding="utf-8"))
    validate_story(story)
    images = sorted(p for p in INPUT.glob("scene_*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})
    if not 3 <= len(images) <= 5:
        fail("Provide 3–5 scene images named scene_01.jpg, scene_02.jpg, etc.")
    voice_candidates = [INPUT / "voice.wav", INPUT / "voice.mp3", INPUT / "voice.m4a"]
    voice = next((p for p in voice_candidates if p.is_file()), None)
    if voice is None:
        narration_text = story.get("narration_text")
        if not isinstance(narration_text, str) or not narration_text.strip():
            fail("Provide voice.wav/mp3/m4a or add reviewed narration_text to story.json for free Tamil TTS")
        voice = INPUT / "generated_voice.mp3"
        run([sys.executable, "-m", "edge_tts", "--voice", "ta-IN-ValluvarNeural",
             "--rate", "+12%", "--pitch", "+4Hz", "--text", narration_text,
             "--write-media", str(voice)])
    font_path = find_font()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    final_path = OUTPUT / "trichy360_preview.mp4"
    with tempfile.TemporaryDirectory(prefix="trichy360-") as tmp:
        temp = Path(tmp)
        voice_info = probe(voice)
        audio_streams = [s for s in voice_info.get("streams", []) if s.get("codec_type") == "audio"]
        if not audio_streams:
            fail("Narration file has no audio stream")
        duration = float(voice_info.get("format", {}).get("duration", 0))
        if duration <= 0:
            fail("Narration duration is invalid")
        segment_duration = duration / len(images)
        clips = []
        for index, image_path in enumerate(images):
            clip = temp / f"scene_{index:02d}.mp4"
            frames = max(1, round(segment_duration * FPS))
            vf = (
                "scale=1200:2134:force_original_aspect_ratio=increase,"
                "crop=1200:2134,"
                f"zoompan=z='min(zoom+0.0007,1.08)':x='iw/2-(iw/zoom/2)':"
                f"y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},"
                "format=yuv420p"
            )
            run(["ffmpeg", "-y", "-loop", "1", "-i", str(image_path), "-vf", vf,
                 "-frames:v", str(frames), "-an", "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", "21", str(clip)])
            clips.append(clip)
        concat_list = temp / "concat.txt"
        concat_list.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips), encoding="utf-8")
        joined = temp / "joined.mp4"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", str(joined)])
        overlay_path = temp / "overlay.png"
        make_overlay(story, font_path, overlay_path)
        # The original logo is used directly as an overlay; it is not modified or regenerated.
        run(["ffmpeg", "-y", "-i", str(joined), "-i", str(overlay_path), "-i", str(LOGO), "-i", str(voice),
             "-filter_complex",
             "[0:v][1:v]overlay=0:0[tmp];[2:v]scale=220:-1[logo];[tmp][logo]overlay=W-w-42:42:format=auto[v]",
             "-map", "[v]", "-map", "3:a:0", "-t", f"{duration:.3f}",
             "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
             "-c:a", "aac", "-b:a", "160k", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
             str(final_path)])
    validate_render(final_path)
    metadata = {
        "page": "Trichy 360",
        "headline": story["headline"],
        "location": story["location"],
        "event_date": story["event_date"],
        "source_name": story["source_name"],
        "source_url": story["source_url"],
        "first_comment_source_line": f"ஆதாரம்: {story['source_name']} — {story['source_url']}",
        "ai_visual_disclosure": DISCLOSURE,
        "publish_enabled": False,
        "human_tamil_proofread": True
    }
    (OUTPUT / "caption_metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return final_path


if __name__ == "__main__":
    try:
        print(f"Preview rendered: {build()}")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)

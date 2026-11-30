#!/usr/bin/env python3
"""Build-only Trichy 360 Wan 2.1 I2V preview via a remote ComfyUI API server."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
BASE = Path(__file__).resolve().parent
INPUT = BASE / "input"
OUTPUT = BASE / "output"
LOGO = ROOT / "kit" / "logo_trichy.png"
TOKEN = os.getenv("COMFYUI_TOKEN", "")
URL = os.getenv("COMFYUI_URL", "").rstrip("/")
HEADERS = {"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}


def fail(message):
    raise SystemExit("I2V PREVIEW: " + message)


def load_inputs():
    story_path = INPUT / "story.json"
    if not story_path.exists():
        fail("Missing experimental_i2v/input/story.json")
    story = json.loads(story_path.read_text(encoding="utf-8"))
    required = ("headline_ta", "location", "district", "news_date", "source_name", "source_url", "tamil_proofread", "tamil_reviewed_by")
    missing = [key for key in required if not str(story.get(key, "")).strip()]
    if missing:
        fail("story.json missing required fields: " + ", ".join(missing))
    if story.get("tamil_proofread") is not True:
        fail("Tamil copy must be proofread and tamil_proofread must be true in story.json")
    if not re.match(r"^https?://", story["source_url"]):
        fail("source_url must be an http(s) URL")
    images = sorted(INPUT.glob("scene_*.png"))
    if not 3 <= len(images) <= 5:
        fail("Provide 3–5 scene_XX.png images")
    expected = [f"scene_{i:02d}.png" for i in range(1, len(images) + 1)]
    if [p.name for p in images] != expected:
        fail("Scene files must be consecutively named scene_01.png ... scene_NN.png")
    voice = next((p for p in (INPUT / "voice.wav", INPUT / "voice.mp3") if p.exists()), None)
    if not voice:
        fail("Missing voice.wav or voice.mp3 exported from the existing Trichy 360 voice pipeline")
    workflow = INPUT / "comfy_workflow_api.json"
    if not workflow.exists():
        fail("Missing comfy_workflow_api.json (ComfyUI Save > API Format export of your Wan 2.1 I2V graph)")
    if not LOGO.exists():
        fail("Official kit/logo_trichy.png is missing; do not substitute a recreated logo")
    return story, images, voice, workflow


def validate():
    story, images, voice, workflow = load_inputs()
    graph = json.loads(workflow.read_text(encoding="utf-8"))
    raw = json.dumps(graph)
    if "{{INPUT_IMAGE}}" not in raw or "{{OUTPUT_PREFIX}}" not in raw:
        fail("ComfyUI API graph must include {{INPUT_IMAGE}} and {{OUTPUT_PREFIX}} placeholders")
    if not URL:
        fail("Set TRICHY360_COMFYUI_URL to your reachable GPU ComfyUI server")
    print(f"Validated: {len(images)} scenes, same-pipeline narration={voice.name}, official logo present")
    print("Tamil proofreading confirmed by: " + story["tamil_reviewed_by"])
    print(f"Story: {story['headline_ta']} | {story['location']}, {story['district']} | {story['news_date']} | {story['source_name']}")
    return story, images, voice, workflow


def comfy_post(path, data=None, files=None):
    response = requests.post(URL + path, data=data, files=files, headers=HEADERS, timeout=180)
    response.raise_for_status()
    return response.json()


def generate_scene(image_path, graph_template, index):
    with image_path.open("rb") as handle:
        uploaded = comfy_post("/upload/image", files={"image": (image_path.name, handle, "image/png")}, data={"overwrite": "true"})
    image_name = uploaded.get("name")
    if not image_name:
        fail("ComfyUI image upload did not return a filename")
    graph_text = json.dumps(graph_template).replace("{{INPUT_IMAGE}}", image_name)
    prefix = f"trichy360_i2v_scene_{index:02d}"
    graph_text = graph_text.replace("{{OUTPUT_PREFIX}}", prefix)
    prompt = comfy_post("/prompt", data={"prompt": graph_text})
    prompt_id = prompt.get("prompt_id")
    if not prompt_id:
        fail("ComfyUI did not return prompt_id")
    deadline = time.time() + 1200
    while time.time() < deadline:
        history = requests.get(URL + f"/history/{prompt_id}", headers=HEADERS, timeout=30)
        history.raise_for_status()
        item = history.json().get(prompt_id)
        if item and item.get("outputs"):
            files_found = []
            for node in item["outputs"].values():
                for key in ("gifs", "videos", "images"):
                    for entry in node.get(key, []):
                        if entry.get("filename"):
                            files_found.append(entry)
            if files_found:
                entry = files_found[-1]
                params = {"filename": entry["filename"], "subfolder": entry.get("subfolder", ""), "type": entry.get("type", "output")}
                data = requests.get(URL + "/view", params=params, headers=HEADERS, timeout=180)
                data.raise_for_status()
                target = OUTPUT / f"scene_{index:02d}.mp4"
                target.write_bytes(data.content)
                return target
            fail(f"ComfyUI finished prompt {prompt_id} but returned no video/image output")
        time.sleep(5)
    fail(f"Timed out waiting for ComfyUI prompt {prompt_id}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    story, images, voice, workflow_path = validate()
    if args.validate_only:
        return
    if shutil.which("ffmpeg") is None:
        fail("ffmpeg is required")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    graph = json.loads(workflow_path.read_text(encoding="utf-8"))
    clips = [generate_scene(path, graph, i) for i, path in enumerate(images, 1)]
    concat = OUTPUT / "concat.txt"
    concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips), encoding="utf-8")
    silent = OUTPUT / "video_silent.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", str(silent)], check=True)
    # Narration is the same audio file produced by the current Trichy 360 voice pipeline.
    final = OUTPUT / "trichy360_i2v_preview.mp4"
    subprocess.run(["ffmpeg", "-y", "-i", str(silent), "-i", str(voice), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "-movflags", "+faststart", str(final)], check=True)
    (OUTPUT / "review_metadata.json").write_text(json.dumps({
        "headline_ta": story["headline_ta"], "location": story["location"], "district": story["district"],
        "news_date": story["news_date"], "source_name": story["source_name"], "source_url": story["source_url"],
        "logo": "kit/logo_trichy.png", "voice_file": voice.name,
        "ai_visual_disclosure": "AI மூலம் உருவாக்கப்பட்ட பிரதிநிதித்துவக் காட்சிகள்",
        "publish_enabled": False
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Preview ready: {final}")


if __name__ == "__main__":
    main()

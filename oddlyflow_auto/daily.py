"""Choose an approved animation preset, render it, and validate the result.

The optional AI selects among tested renderers. It NEVER writes or executes AI-created code.
For content variety, each day receives a deterministic seed, but novelty is not guaranteed.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "daily"

PRESETS = {
    "space": {
        "command": [sys.executable, "-m", "space_emoji", "--theme", "space"],
        "title": "Can Stars Turn Into a Rocket? ⭐🚀 | Satisfying Emoji Physics #Shorts",
        "description": "Watch a playful space emoji physics merge simulation with synchronized sound effects. Original coded animation. No music.\n\n#Shorts #OddlySatisfying #Physics #OddlyFlow",
    },
    "ocean": {
        "command": [sys.executable, "-m", "space_emoji", "--theme", "ocean"],
        "title": "Can a Shrimp Become a Whale? 🦐🐳 | Satisfying Merge #Shorts",
        "description": "Watch ocean emoji characters merge through a physics simulation with synced satisfying sound effects. No background music.\n\n#Shorts #EmojiMerge #OddlySatisfying #OddlyFlow",
    },
    "marbles": {
        "command": [sys.executable, "-m", "rainbow_marble"],
        "title": "Can 60 Marbles Sort Themselves? 🌈 | Oddly Satisfying #Shorts",
        "description": "A coded marble sorting physics simulation with glass collisions and satisfying effects, without music.\n\n#Shorts #OddlySatisfying #Marbles #OddlyFlow",
    },
}


def choose_preset(day: dt.date) -> str:
    """Deterministic rotation, stable in reruns."""
    names = list(PRESETS)
    return names[day.toordinal() % len(names)]


def choose_preset_with_ai(day: dt.date) -> str:
    """Let AI choose from tested renderers only; fallback rotates fairly.

    The prompt asks for visual variety, but there are currently only three
    supported renderers. This never executes generated Python or shell code.
    """
    fallback = choose_preset(day)
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return fallback
    from urllib.request import Request, urlopen
    payload = {
        "model": os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        "temperature": 0.5,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "You curate visually satisfying YouTube Shorts. Return a JSON object with one key, preset. The ONLY allowed values are space, ocean, marbles. Never invent a renderer."},
            {"role": "user", "content": f"OddlyFlow daily short for {day.isoformat()}. Choose a visually interesting proven renderer from space emoji merge, ocean emoji merge, or marble sorting. Prefer today's rotating candidate {fallback}, to keep variety over time."},
        ],
    }
    req = Request("https://api.openai.com/v1/chat/completions",
                  data=json.dumps(payload).encode("utf-8"),
                  headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
                  method="POST")
    try:
        with urlopen(req, timeout=35) as res:
            message = json.load(res)["choices"][0]["message"]["content"]
        result = json.loads(message)
        value = result.get("preset")
        if value in PRESETS:
            return value
    except Exception as exc:
        print("AI topic selection unavailable; using preset rotation:", type(exc).__name__, file=sys.stderr)
    return fallback


def ai_metadata(preset: str, day: dt.date) -> dict:
    """Optional text-only AI metadata. Safe fallback when API not configured."""
    fallback = {k: PRESETS[preset][k] for k in ("title", "description")}
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return fallback
    from urllib.request import Request, urlopen
    payload = {
        "model": os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        "temperature": 0.5,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "Create concise English YouTube Shorts metadata. Reply only JSON with title and description. Never claim a real experiment or real footage. No exaggerated false claims. Keep title <= 95 characters. Do not invent facts."},
            {"role": "user", "content": f"OddlyFlow original coded physics short. Date {day.isoformat()}; preset {preset}. Story: {fallback['title']}. No music, only synchronized sound effects. Give a compelling true title and an English description with up to four hashtags."},
        ],
    }
    req = Request("https://api.openai.com/v1/chat/completions",
                  data=json.dumps(payload).encode("utf-8"),
                  headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
                  method="POST")
    try:
        with urlopen(req, timeout=35) as res:
            message = json.load(res)["choices"][0]["message"]["content"]
        result = json.loads(message)
        title = result.get("title", "")
        description = result.get("description", "")
        if isinstance(title, str) and isinstance(description, str) and 5 <= len(title) <= 95 and 20 <= len(description) <= 4000:
            return {"title": title, "description": description}
    except Exception as exc:
        print("AI metadata generation unavailable; using preset:", type(exc).__name__, file=sys.stderr)
    return fallback


def validate_video(path: Path) -> dict:
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                            "stream=codec_type,codec_name,width,height,r_frame_rate:format=duration",
                            "-of", "json", str(path)], check=True, capture_output=True, text=True)
    parsed = json.loads(probe.stdout)
    streams = parsed.get("streams", [])
    video = next((x for x in streams if x.get("codec_type") == "video"), None)
    audio = next((x for x in streams if x.get("codec_type") == "audio"), None)
    seconds = float(parsed["format"]["duration"])
    if not video or video.get("codec_name") != "h264" or video.get("width") != 1080 or video.get("height") != 1920:
        raise RuntimeError("Video must be 1080x1920 H.264")
    if not audio or audio.get("codec_name") != "aac":
        raise RuntimeError("AAC sound effects track missing")
    if not 29.5 <= seconds <= 30.5:
        raise RuntimeError(f"Invalid film length: {seconds}")
    if video.get("r_frame_rate") != "30/1":
        raise RuntimeError("Video must be 30 FPS")
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(path),
                    "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"],
                   check=True, stdout=subprocess.DEVNULL)
    return {"duration": seconds, "video_codec": video["codec_name"], "audio_codec": audio["codec_name"],
            "width": 1080, "height": 1920, "fps": 30, "decoded": True}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", help="Taipei local date YYYY-MM-DD")
    parser.add_argument("--preset", choices=tuple(PRESETS))
    parser.add_argument("--render", action="store_true", help="Render full 30s video; otherwise plan only")
    args = parser.parse_args(argv)
    day = dt.date.fromisoformat(args.date) if args.date else dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
    preset = args.preset or choose_preset_with_ai(day)
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f"oddlyflow-{day.isoformat()}-{preset}.mp4"
    metadata = ai_metadata(preset, day)
    record = {"day": day.isoformat(), "preset": preset, "video": str(target),
              "title": metadata["title"], "description": metadata["description"],
              "privacy": "private", "status": "planned"}
    if args.render:
        # Do not replace previous render, and do not run source from AI.
        if target.exists():
            raise FileExistsError(f"Refusing overwrite of existing video: {target}")
        command = [*PRESETS[preset]["command"], "--output", str(target)]
        if preset in ("space", "ocean"):
            command += ["--seed", str(42 + (day.toordinal() % 10000))]
        subprocess.run(command, cwd=ROOT, check=True, timeout=5400)
        if not target.is_file() or target.stat().st_size < 100_000:
            raise RuntimeError("Renderer did not produce a complete MP4")
        record["validation"] = validate_video(target)
        record["status"] = "validated"
    manifest = OUT / "manifest.json"
    manifest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

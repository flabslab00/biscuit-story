"""Build the 3-minute Biscuit pilot MP4 from scene images + optional narration."""

from __future__ import annotations

import asyncio
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCENES_DIR = ROOT / "scenes"
OUTPUT_DIR = ROOT / "output"
ASSETS_DIR = Path(
    r"C:\Users\Himanshu Work\.cursor\projects\c-Users-Himanshu-Work-biscuit-pilot\assets"
)

# Scene timing aligned to ~3:00 beat sheet (seconds)
SCENES = [
    ("scene-01-open-window.png", 12),
    ("scene-02-city-trees.png", 11),
    ("scene-03-crosswalk-red.png", 13),
    ("scene-04-crosswalk-green.png", 13),
    ("scene-05-spark-fire-station.png", 14),
    ("scene-06-secret-garden.png", 15),
    ("scene-07-lost-squeak.png", 11),
    ("scene-08-cafe-search.png", 11),
    ("scene-09-construction-search.png", 11),
    ("scene-10-ball-rolling.png", 12),
    ("scene-11-mr-lee-ball.png", 11),
    ("scene-12-squeak-reunion.png", 11),
    ("scene-13-park-storytime.png", 14),
    ("scene-14-end-card.png", 11),
]

NARRATION = """
<speak>
<prosody rate="90%">
This is Biscuit. Small dog. Big bandana. And today, the city.
<break time="1500ms"/>
Something smells like everything.
<break time="1200ms"/>
The city is loud. Tall. And full of legs wearing jeans.
<break time="1200ms"/>
The trees here don't have leaves. They have windows.
<break time="2000ms"/>

First time with the big light, explorer?
<break time="800ms"/>
Is it always this loud?
<break time="800ms"/>
Only when it's awake. Adventure rule number one:
look left, look right, and don't argue with pigeons.
<break time="2000ms"/>

You made it! My job is to look brave and keep morale high.
<break time="800ms"/>
Are you brave?
<break time="800ms"/>
After breakfast.
<break time="1200ms"/>
Spark showed Biscuit the city's secret, a quiet garden behind a busy street.
<break time="1200ms"/>
It's like a park wearing a city coat.
<break time="2000ms"/>

My squeaky ball stopped squeaking. It fell out!
<break time="1200ms"/>
Adventure rule number three. Balls don't know about traffic!
<break time="1200ms"/>
Looking for this? It rode one stop. Brave ball. Reckless ball.
<break time="1200ms"/>
My compass!
<break time="2000ms"/>

Biscuit didn't make the city smaller today.
<break time="1200ms"/>
I made my courage bigger.
<break time="1500ms"/>
What adventure will you choose next?
</prosody>
</speak>
""".strip()


def copy_scenes() -> None:
    SCENES_DIR.mkdir(parents=True, exist_ok=True)
    for filename, _ in SCENES:
        src = ASSETS_DIR / filename
        dst = SCENES_DIR / filename
        if not src.exists():
            raise FileNotFoundError(f"Missing scene image: {src}")
        shutil.copy2(src, dst)


def ffmpeg_path() -> str:
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


async def generate_narration() -> Path | None:
    try:
        import edge_tts
    except ImportError:
        print("edge-tts not available; building silent video.")
        return None

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    audio_path = OUTPUT_DIR / "narration.mp3"
    voice = "en-US-JennyNeural"
    communicate = edge_tts.Communicate(NARRATION, voice)
    await communicate.save(str(audio_path))
    return audio_path


def build_concat_file() -> Path:
    concat_path = OUTPUT_DIR / "concat.txt"
    lines: list[str] = []
    for filename, duration in SCENES:
        image_path = SCENES_DIR / filename
        lines.append(f"file '{image_path.as_posix()}'")
        lines.append(f"duration {duration}")
    last_image = (SCENES_DIR / SCENES[-1][0]).as_posix()
    lines.append(f"file '{last_image}'")
    concat_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return concat_path


def run_ffmpeg(args: list[str]) -> None:
    ffmpeg = ffmpeg_path()
    cmd = [ffmpeg, "-y", *args]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        raise RuntimeError(f"ffmpeg failed: {' '.join(cmd)}")


def build_video(narration: Path | None) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    concat_path = build_concat_file()
    silent_video = OUTPUT_DIR / "silent_pilot.mp4"
    final_video = OUTPUT_DIR / "Biscuit_and_the_Lost_Squeak_pilot.mp4"

    run_ffmpeg(
        [
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_path),
            "-vf",
            "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
            "-r",
            "24",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(silent_video),
        ]
    )

    if narration and narration.exists():
        run_ffmpeg(
            [
                "-i",
                str(silent_video),
                "-i",
                str(narration),
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-filter:a",
                f"apad=whole_dur={sum(d for _, d in SCENES)}",
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                str(final_video),
            ]
        )
        silent_video.unlink(missing_ok=True)
    else:
        silent_video.rename(final_video)

    return final_video


def write_manifest() -> None:
    manifest = {
        "title": "Biscuit and the Lost Squeak",
        "runtime_seconds": sum(d for _, d in SCENES),
        "scenes": [{"file": f, "duration_seconds": d} for f, d in SCENES],
        "narration": NARRATION,
    }
    (ROOT / "pilot_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )


async def main() -> None:
    print("Copying scene images...")
    copy_scenes()
    write_manifest()
    print("Generating narration (edge-tts)...")
    narration = await generate_narration()
    print("Building MP4...")
    video_path = build_video(narration)
    print(f"Done: {video_path}")


if __name__ == "__main__":
    asyncio.run(main())

# Biscuit story

3-minute pilot animatic for **Biscuit and the Lost Squeak** — a warm city adventure for ages 5–8.

## Contents

- `scenes/` — 14 storybook scene images
- `output/Biscuit_and_the_Lost_Squeak_pilot.mp4` — draft pilot video (~3:00, 1280×720)
- `output/narration.mp3` — Edge TTS narration track
- `build_pilot.py` — rebuild script (Python 3 + edge-tts + imageio-ffmpeg)
- `pilot_manifest.json` — scene timing and narration text

## Rebuild the pilot

```powershell
pip install edge-tts imageio imageio-ffmpeg pillow
python build_pilot.py
```

## Watch the draft

Open `output/Biscuit_and_the_Lost_Squeak_pilot.mp4` in [VLC](https://www.videolan.org/vlc/) or Windows Movies & TV.

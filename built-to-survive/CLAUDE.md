# Built to Survive — working notes for Claude

`PLAN.md` is the source of truth. Read it before any work. This file is the short version, and the rules below apply to every session.

**Channel:** 60–80 s vertical 3D Shorts. Every title follows the pattern **"How a [ordinary thing] Becomes a [life-saving thing]"**. Never change that pattern, and never put emoji or hashtags in the title.

## Build status (approve each phase before starting the next)
- Phase 0 setup: done. Phase 1 voice + captions: done. Phase 2 look (ocean_night test shot): **waiting for the owner's approval**.
- Do NOT start Phase 3+ until the owner approves the Phase 2 look. Every video inherits it.

## Retention rules (all ten, every video)
1. Transformation title: "How a X Becomes a Y".
2. The first line puts the viewer in danger: "If you're a [person] and [threat]…".
3. The threat is visible by second 2 (and is already in frame 1).
4. No intro and no logo. The first word of the voiceover is at 0.0 s.
5. Problem → fix → new problem. Each stage ends with "But…" or "Then…".
6. Visible upgrade: each fix animates in 1–2 s, with before and after in one frame (the camera holds).
7. Escalation: each threat is bigger than the last.
8. One surprising fact at about 60%, flagged with "This isn't a mistake…" or "Here's the clever part…".
9. Captions show 1–3 words at a time, synced word by word.
10. Seamless loop: the last shot matches the first, and the last line flows into the hook.

**Script rules:** second person ("you"); about 2.5–3 words per second; no sentence over 12 words; no dates or names in the first 10 s; one idea per stage; no outro, "subscribe" or summary. List every key fact in `facts_to_verify` and check it before rendering.

**Timing (about 72 s, 9 beats):** hook 0–4, stage 1 4–10, stage 2 10–18, stage 3 18–26, stage 4 26–34, surprising fact 34–44, stage 5 44–54, final form 54–64, loop 64–72. Each stage's length comes from the voiceover word timings plus its `hold`.

## Visual style
- "A good-looking video game": semi-realistic and stylised, NOT photoreal and NOT flat low-poly.
- Textured but simple materials (stone, wood, water, soil). Soft clouds; warm sun by day, deep-blue moonlight by night; soft shadows; light distance fog.
- Water: a stylised animated ocean with foam on the crests. It is the most reused asset.
- Palette: earthy, with one accent colour per video for the hero object.
- Motion: 6–10 s per stage. Upgrades take 1–2 s (rise, fly-in-and-lock with back-out overshoot), then a 1.5–3 s near-still hold. The camera is never fully static. Ease in and out on every move. Transitions are camera moves; hard cuts only for impact moments. One physics moment per video. Cutaways use cross-section or transparent views.
- Captions: Montserrat ExtraBold, white, soft dark shadow (no heavy outline), 1–3 words, at 70% of the height. Keep clear of the YouTube UI (bottom 20%, right 15%).
- Audio: one fixed narrator voice (`config.json` → `voice.voice_id`), a low music bed ducked under the voice, and SFX on every upgrade and threat.

## Stack
- The orchestrator is Python 3.11 in `.venv` (`python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt`).
- 3D: Blender 4.5 LTS, Eevee, scripted with `bpy`. On a headless Linux box with no GPU, Eevee needs OpenGL: always run `xvfb-run -a -s "-screen 0 1280x1024x24" blender -b --python ...` (Mesa llvmpipe). Without Xvfb the render silently fails.
- Voice: ElevenLabs. Keys go in `.env` (git-ignored). In the claude.ai cloud session the proxy injects the key, so a dummy value works.
- Word timings: faster-whisper (`small.en`). We align whisper's words back onto the script's own words, so captions always show the script text.
- Captions, mix and encode: FFmpeg + ASS (`assets/fonts` is passed as `fontsdir`).
- Assets: Poly Haven (CC0 textures and HDRIs, downloaded into `assets/cache/`, git-ignored), Quaternius/Kenney (CC0), Mixamo animations, Pixabay audio and the YouTube Audio Library.

## Folder structure
```
scripts/            one JSON per video (001-candle-lighthouse.json)
library/
  environments/     reusable Blender scene builders (ocean_night.py)
  props/  characters/  animations/  camera_moves/
audio/              sfx/, music/, voice/<id>/ (cached ElevenLabs clips, committed so no credits are re-spent)
pipeline/           check_env.py, tts.py, timings.py, captions.py, caption_test.py, (build_scene.py, render.py, mix.py)
assets/             fonts/ (committed), cache/ (downloads, ignored)
output/             MP4s and stills (ignored); build/ holds intermediates (ignored)
```
**Key rule:** scenes are built from the library by name. A new video adds props, not new systems.

## Commands
- `.venv/bin/python pipeline/check_env.py`: tool check.
- `.venv/bin/python pipeline/caption_test.py 001-candle-lighthouse`: voice → timings → ASS → test MP4 (Phase 1).
- `sh library/environments/render_test.sh`: Phase 2 night and day test shots.
- `sh render_test_mac.sh [frames]`: render-speed test on the owner's Mac (Metal); see `MAC_RENDER_TEST.md`.
- `blend/test_{night,day}.blend`: saved Phase 2 scenes (regenerate with `test_shot.py -- --tod night --out blend --save-only`). Poly Haven files in `assets/cache/polyhaven/` are committed so a fresh clone renders offline.

"""Sound effects and the music bed, generated once with ElevenLabs and cached in audio/ (committed).

    .venv/bin/python pipeline/sfx.py 001-candle-lighthouse
Every name used in a script's stage "sfx" list, or returned as an event by a scene builder, must be in
CATALOG. Beds (ambience) loop under a whole stage; one-shots fire at the builder's event frame.
"""
import json
import sys

import requests

from common import CONFIG, ROOT, load_env, load_script

SFX_DIR = ROOT / "audio" / "sfx"
MUSIC_DIR = ROOT / "audio" / "music"
API = "https://api.elevenlabs.io/v1"

# name: (prompt, seconds, kind, gain dB)
CATALOG = {
    "waves": ("gentle ocean waves lapping at night, calm open sea ambience, no music", 10, "bed", -14),
    "wind-low": ("low soft wind over the sea at night, ambience", 10, "bed", -20),
    "wood-creak": ("old wooden sailing boat creaking gently on the water", 5, "oneshot", -14),
    "fire-whoosh": ("bonfire igniting with a big whoosh then crackling", 3, "oneshot", -8),
    "crackle": ("crackling wood fire close up", 6, "bed", -16),
    "wood-thud": ("rapid series of heavy wooden planks thudding and knocking into place, construction", 3, "oneshot", -9),
    "storm-wind": ("violent storm at sea, howling wind and heavy rain, ambience", 10, "bed", -10),
    "thunder": ("close sharp thunder crack and rumble", 4, "oneshot", -6),
    "big-wave": ("huge ocean wave rising and crashing violently", 4, "oneshot", -5),
    "wood-crash": ("wooden tower breaking apart, timber cracking and splintering crash", 3, "oneshot", -6),
    "timelapse-whoosh": ("smooth airy whoosh, time passing quickly", 3, "oneshot", -12),
    "magic-shimmer": ("soft magical shimmering reveal, airy", 3, "oneshot", -14),
    "stone-morph": ("deep stone grinding transformation, low rumble", 3, "oneshot", -12),
    "wind-whoosh": ("strong wind gust swirling past", 3, "oneshot", -12),
    "stone-thud": ("heavy granite blocks landing in quick succession, deep thuds", 3, "oneshot", -9),
    "stone-lock": ("stone blocks clicking and locking into place one after another, satisfying", 3, "oneshot", -8),
    "stone-lock-final": ("single heavy satisfying stone lock thunk", 1.5, "oneshot", -8),
    "glass-clink": ("glass prism rings clinking delicately into place one after another", 2.5, "oneshot", -10),
    "beam-whoosh": ("bright light powering on, rising shimmering swell into a whoosh", 3, "oneshot", -8),
    "light-off-thunk": ("big lamp switching off with a deep echoing thunk", 1.5, "oneshot", -6),
}
MUSIC_PROMPTS = {
    "tension-low": "low ambient cinematic underscore, slow and tense, deep sustained strings and soft synth pads, "
                   "subtle pulse, no drums, no vocals, no melody, documentary background, steady and loopable",
}


def _post(path, body, out):
    r = requests.post(f"{API}{path}", headers={"xi-api-key": "dummy", "Content-Type": "application/json"},
                      json=body, timeout=300)
    r.raise_for_status()
    out.write_bytes(r.content)


def ensure_sfx(name):
    prompt, secs, kind, gain = CATALOG[name]
    out = SFX_DIR / f"{name}.mp3"
    if not out.exists():
        SFX_DIR.mkdir(parents=True, exist_ok=True)
        print(f"  SFX {name}: {prompt}")
        _post("/sound-generation", {"text": prompt, "duration_seconds": secs, "prompt_influence": 0.5}, out)
    return out


def ensure_music(name, seconds):
    out = MUSIC_DIR / f"{name}.mp3"
    if not out.exists():
        MUSIC_DIR.mkdir(parents=True, exist_ok=True)
        print(f"  MUSIC {name} ({seconds:.0f} s)")
        _post("/music?output_format=mp3_44100_128",
              {"prompt": MUSIC_PROMPTS[name], "music_length_ms": int(seconds * 1000), "force_instrumental": True}, out)
    return out


def names_for(video_id):
    script = load_script(video_id)
    names = set()
    for st in script["stages"]:
        names.update(st.get("sfx", []))
        ev = ROOT / "build" / video_id / "events" / f"{st['id']}.json"
        if ev.exists():
            names.update(json.loads(ev.read_text())["events"])
    return sorted(names)


def main(video_id):
    load_env()
    for n in names_for(video_id):
        ensure_sfx(n)
    script = load_script(video_id)
    ensure_music(script.get("music", "tension-low"), 80)


if __name__ == "__main__":
    main(sys.argv[1])

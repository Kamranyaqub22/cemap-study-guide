"""Voiceover: one ElevenLabs clip per stage, trimmed and joined into one master track.

Each stage is generated separately so its exact length is known (stage length = voice + hold).
previous_text/next_text keep the delivery continuous across clips. Clips are cached by a hash of
text + voice settings, so re-running costs no credits unless a line changes.

    .venv/bin/python pipeline/tts.py 001-candle-lighthouse
Caches the ElevenLabs MP3s in audio/voice/<id>/ (committed). Writes build/<id>/voice/<stage>.wav and build/<id>/voice.wav + voice_stages.json.
"""
import hashlib
import json
import os
import sys
import wave
from pathlib import Path

import numpy as np

from common import CONFIG, ROOT, build_dir, ffmpeg, load_env, load_script, run

SR = 48000
LEAD_PAD = 0.0     # first word starts at 0.0 s (retention rule 4)
TAIL_PAD = 0.12    # breathing room after the last word of a clip


def synth(text, prev_text, next_text, out_mp3: Path):
    from elevenlabs import VoiceSettings
    from elevenlabs.client import ElevenLabs

    v = CONFIG["voice"]
    client = ElevenLabs(api_key=os.environ.get("ELEVENLABS_API_KEY", "dummy"))
    audio = client.text_to_speech.convert(
        voice_id=v["voice_id"],
        text=text,
        model_id=v["model_id"],
        output_format="mp3_44100_128",
        previous_text=prev_text or None,
        next_text=next_text or None,
        voice_settings=VoiceSettings(stability=v["stability"], similarity_boost=v["similarity_boost"],
                                     style=v["style"], use_speaker_boost=True, speed=v.get("speed", 1.0)),
    )
    out_mp3.write_bytes(b"".join(audio))


def read_wav(path):
    with wave.open(str(path)) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return a


def write_wav(path, a):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())


def trim(a, thresh_db=-42):
    """Cut leading/trailing silence (10 ms RMS windows)."""
    win = int(SR * 0.01)
    n = len(a) // win
    rms = np.sqrt((a[: n * win].reshape(n, win) ** 2).mean(axis=1) + 1e-12)
    loud = np.where(20 * np.log10(rms) > thresh_db)[0]
    if len(loud) == 0:
        return a
    s = max(0, loud[0] * win - int(SR * LEAD_PAD))
    e = min(len(a), (loud[-1] + 1) * win + int(SR * TAIL_PAD))
    out = a[s:e].copy()
    fade = int(SR * 0.004)  # click-free edges
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out


def main(video_id):
    load_env()
    script = load_script(video_id)
    d = build_dir(video_id)
    vdir = d / "voice"
    vdir.mkdir(exist_ok=True)
    cache = ROOT / "audio" / "voice" / video_id   # committed: paid-for clips survive a fresh checkout
    cache.mkdir(parents=True, exist_ok=True)
    stages = script["stages"]
    vcfg = json.dumps(CONFIG["voice"], sort_keys=True)

    master, info, t = [], [], 0.0
    for i, st in enumerate(stages):
        text = st["voiceover"]
        prev_t = " ".join(s["voiceover"] for s in stages[:i])[-300:]
        next_t = stages[i + 1]["voiceover"] if i + 1 < len(stages) else stages[0]["voiceover"]
        key = hashlib.sha1(f"{vcfg}|{prev_t}|{text}|{next_t}".encode()).hexdigest()[:12]
        mp3 = cache / f"{i:02d}-{st['id']}-{key}.mp3"
        if not mp3.exists():
            print(f"  TTS {st['id']}: {text}")
            synth(text, prev_t, next_t, mp3)
        wav_raw = vdir / f"{i:02d}-{st['id']}.raw.wav"
        run([ffmpeg(), "-y", "-v", "error", "-i", mp3, "-ac", "1", "-ar", SR, wav_raw])
        a = trim(read_wav(wav_raw))
        wav_raw.unlink()
        write_wav(vdir / f"{i:02d}-{st['id']}.wav", a)
        voice_len = len(a) / SR
        hold = float(st.get("hold", 0.0))
        info.append({"id": st["id"], "index": i, "start": round(t, 3), "voice_end": round(t + voice_len, 3),
                     "end": round(t + voice_len + hold, 3), "hold": hold, "wav": f"voice/{i:02d}-{st['id']}.wav"})
        master += [a, np.zeros(int(SR * hold), dtype=np.float32)]
        t += voice_len + hold

    write_wav(d / "voice.wav", np.concatenate(master))
    (d / "voice_stages.json").write_text(json.dumps({"sample_rate": SR, "duration": round(t, 3),
                                                     "stages": info}, indent=2))
    print(f"voice: {t:.2f} s, {len(stages)} stages -> {d/'voice.wav'}")


if __name__ == "__main__":
    main(sys.argv[1])

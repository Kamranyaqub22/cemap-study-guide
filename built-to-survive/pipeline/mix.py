"""Audio mix and final encode.

    .venv/bin/python pipeline/mix.py 001-candle-lighthouse [--preview]
Voice at full level; the music bed ducks under it (sidechain compression); ambience beds loop under
their stage; one-shot SFX land on the frames the scene builders reported (events/<stage>.json).
Loudness is normalised to -14 LUFS (YouTube). Captions are burned in last.
Writes build/<id>/mix.wav and output/<id>.mp4 (or output/<id>-preview.mp4).
"""
import json
import sys

from common import CONFIG, OUTPUT, ROOT, build_dir, ffmpeg, load_script, probe_duration, run
from render import stage_frames
from sfx import CATALOG, SFX_DIR, ensure_music, ensure_sfx

FADE = 0.35


def build_mix(video_id):
    d = build_dir(video_id)
    script = load_script(video_id)
    stages, fps = stage_frames(video_id)
    total = sum(n for _, _, n in stages) / fps
    chains, labels, inputs_list = [], [], []
    args = []

    def inp(path, loop=False):
        args.extend((["-stream_loop", "-1"] if loop else []) + ["-i", str(path)])
        inputs_list.append(path)
        return len(inputs_list) - 1

    v = inp(d / "voice.wav")
    music = inp(ensure_music(script.get("music", "tension-low"), 80), loop=True)
    fmt = "aformat=sample_rates=48000:channel_layouts=stereo"
    k = 0
    st_by_id = {s["id"]: s for s in script["stages"]}
    for sid, f0, n in stages:
        t0, dur = f0 / fps, n / fps
        ev_path = d / "events" / f"{sid}.json"
        events = json.loads(ev_path.read_text())["events"] if ev_path.exists() else {}
        names = list(dict.fromkeys(st_by_id[sid].get("sfx", []) + list(events)))
        for name in names:
            prompt, secs, kind, gain = CATALOG[name]
            path = ensure_sfx(name)
            if kind == "bed":
                i = inp(path, loop=True)
                # beds overlap the next stage a little and cross-fade, so cuts don't drop the ambience
                length = dur + 0.6
                chains.append(f"[{i}:a]{fmt},atrim=0:{length:.3f},afade=t=in:d={FADE},"
                              f"afade=t=out:st={length - 0.6:.3f}:d=0.6,volume={gain}dB,"
                              f"adelay={int(max(0, t0 - 0.3) * 1000)}:all=1[s{k}]")
            else:
                if name not in events and kind == "oneshot":
                    at = 0.25
                else:
                    at = (events.get(name, 1) - 1) / fps
                i = inp(path)
                chains.append(f"[{i}:a]{fmt},volume={gain}dB,adelay={int((t0 + at) * 1000)}:all=1[s{k}]")
            labels.append(f"[s{k}]")
            k += 1
    chains.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:dropout_transition=0[sfx]")
    chains.append(f"[{v}:a]{fmt},asplit=2[vo][key]")
    chains.append(f"[{music}:a]{fmt},atrim=0:{total:.3f},volume=-17dB,afade=t=in:d=0.5[mus]")
    chains.append("[mus][key]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=500:makeup=1[duck]")
    chains.append("[vo][duck][sfx]amix=inputs=3:normalize=0:dropout_transition=0,"
                  f"atrim=0:{total:.3f},loudnorm=I=-14:TP=-1.5:LRA=11[out]")
    out = d / "mix.wav"
    run([ffmpeg(), "-y", "-v", "error"] + args + ["-filter_complex", ";".join(chains), "-map", "[out]",
                                                  "-ar", "48000", "-ac", "2", out])
    print(f"mix: {len(labels)} sfx layers + voice + music, {total:.2f} s -> {out}")
    return out


def final(video_id, preview=False):
    d = build_dir(video_id)
    pic = d / ("picture_preview.mp4" if preview else "picture.mp4")
    mix = build_mix(video_id)
    OUTPUT.mkdir(exist_ok=True)
    out = OUTPUT / f"{video_id}{'-preview' if preview else ''}.mp4"
    fonts = ROOT / "assets" / "fonts"
    run([ffmpeg(), "-y", "-v", "error", "-i", pic, "-i", mix,
         "-vf", f"subtitles={d / 'captions.ass'}:fontsdir={fonts},format=yuv420p",
         "-c:v", "libx264", "-preset", "medium" if preview else "slow", "-crf", "23" if preview else "17",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out])
    print(f"done: {out} ({probe_duration(out):.2f} s)")
    return out


if __name__ == "__main__":
    final(sys.argv[1], "--preview" in sys.argv)

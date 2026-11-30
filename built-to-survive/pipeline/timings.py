"""Word timings: faster-whisper on each stage clip, aligned back onto the script's own words.

Captions always show the SCRIPT words (correct spelling and punctuation); whisper only supplies
the times. A word whisper heard differently is reported as a possible mispronunciation.

    .venv/bin/python pipeline/timings.py 001-candle-lighthouse
Writes build/<id>/timings.json: stages[] with start/end, and words[] on the master timeline.
"""
import difflib
import json
import re
import sys

from common import CONFIG, build_dir, load_script

NUM = {"forty-seven": "47", "twenty": "20"}


def norm(w):
    w = w.lower().replace("’", "'").replace("…", "")
    w = NUM.get(w.strip(".,!?;:"), w)
    return re.sub(r"[^a-z0-9']", "", w)


def script_words(text):
    return [w for w in text.replace("…", "… ").split() if norm(w)]


def align(script_toks, heard):
    """Map each script token to (start, end) using whisper words; interpolate any gaps."""
    a = [norm(w) for w in script_toks]
    # whisper may print "47" for "forty-seven" or split hyphenated words; normalise its words too
    b = [norm(w["word"]) for w in heard]
    times = [None] * len(a)
    mismatches = []
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = (heard[j1 + k]["start"], heard[j1 + k]["end"])
        elif tag == "replace" and j2 > j1:
            # spread the heard span evenly over the script words it replaces
            s, e = heard[j1]["start"], heard[j2 - 1]["end"]
            n = i2 - i1
            for k in range(n):
                times[i1 + k] = (s + (e - s) * k / n, s + (e - s) * (k + 1) / n)
            heard_txt = " ".join(w["word"] for w in heard[j1:j2])
            if norm(heard_txt.replace(" ", "")) != "".join(a[i1:i2]):
                mismatches.append((" ".join(script_toks[i1:i2]), heard_txt.strip()))
        elif tag == "delete":
            mismatches.append((" ".join(script_toks[i1:i2]), "(not heard)"))
    # fill any unaligned words by interpolation between neighbours
    for i in range(len(times)):
        if times[i] is None:
            prev_end = next((times[j][1] for j in range(i - 1, -1, -1) if times[j]), 0.0)
            nxt = next((times[j][0] for j in range(i + 1, len(times)) if times[j]), prev_end + 0.3)
            times[i] = (prev_end, max(prev_end + 0.05, nxt))
    return times, mismatches


def main(video_id):
    from faster_whisper import WhisperModel

    script = load_script(video_id)
    d = build_dir(video_id)
    vs = json.loads((d / "voice_stages.json").read_text())
    wc = CONFIG["whisper"]
    model = WhisperModel(wc["model"], device="cpu", compute_type=wc["compute_type"])

    words_out, stages_out, all_mis = [], [], []
    for st, info in zip(script["stages"], vs["stages"]):
        toks = script_words(st["voiceover"])
        segs, _ = model.transcribe(str(d / info["wav"]), language="en", word_timestamps=True,
                                   vad_filter=False, beam_size=5)
        heard = []
        for s in segs:
            for w in s.words:
                # split "forty-seven" style tokens whisper keeps together is fine; keep as one
                heard.append({"word": w.word.strip(), "start": w.start, "end": w.end})
        times, mis = align(toks, heard)
        voice_len = info["voice_end"] - info["start"]
        for k, (tok, (s, e)) in enumerate(zip(toks, times)):
            s = 0.0 if (info["index"] == 0 and k == 0) else max(0.0, s)
            words_out.append({"word": tok, "stage": st["id"], "start": round(info["start"] + s, 3),
                              "end": round(info["start"] + min(e, voice_len), 3)})
        stages_out.append({**{k: info[k] for k in ("id", "index", "start", "voice_end", "end", "hold")},
                           "words": len(toks)})
        for m in mis:
            all_mis.append({"stage": st["id"], "script": m[0], "heard": m[1]})

    # keep word times monotonic
    for a, b in zip(words_out, words_out[1:]):
        if b["start"] < a["start"]:
            b["start"] = a["start"]
        a["end"] = max(a["start"] + 0.04, min(a["end"], b["start"] if b["stage"] == a["stage"] else a["end"]))

    out = {"duration": vs["duration"], "stages": stages_out, "words": words_out, "mismatches": all_mis}
    (d / "timings.json").write_text(json.dumps(out, indent=2))
    n = len(words_out)
    print(f"timings: {n} words, {vs['duration']:.2f} s ({n / vs['duration']:.2f} words/s)")
    for m in all_mis:
        print(f"  mismatch [{m['stage']}]: script '{m['script']}' heard '{m['heard']}'")
    if not all_mis:
        print("  speech check: every script word heard")


if __name__ == "__main__":
    main(sys.argv[1])

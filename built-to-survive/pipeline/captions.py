"""ASS captions: 1-3 words per chunk, timed to the voice, Montserrat ExtraBold, white with a soft shadow.

    .venv/bin/python pipeline/captions.py 001-candle-lighthouse
Reads build/<id>/timings.json, writes build/<id>/captions.ass.

Layout rules: the chunk is centred at 70% of the height; its width is measured with the real font
and kept clear of the YouTube UI (right 15%, bottom 20%), shrinking the font or splitting the chunk
if it would not fit.
"""
import json
import sys

from PIL import ImageFont

from common import CONFIG, ROOT, build_dir

W, H = CONFIG["video"]["width"], CONFIG["video"]["height"]
C = CONFIG["captions"]
SIZE = C["size"]
MAX_WORDS = C["max_words"]
Y = round(H * C["y_fraction"])
SAFE_RIGHT = W * 0.85 - 24          # stay left of the Shorts action buttons
SAFE_LEFT = 48
CX = round((SAFE_LEFT + SAFE_RIGHT) / 2)  # centre of the usable width (~502 px)
MAX_W = SAFE_RIGHT - SAFE_LEFT
MIN_CHUNK = 0.30                    # s; shorter chunks get merged so the eye can read them
GAP_HIDE = 0.45                     # s of silence after which the caption clears
FONT = ImageFont.truetype(str(ROOT / C["font_file"]), SIZE)


def text_w(t, size=SIZE):
    return FONT.getlength(t) * size / SIZE


def chunk(words):
    """Group words: break after punctuation, at MAX_WORDS, at stage changes, and when too wide."""
    chunks, cur = [], []
    for i, w in enumerate(words):
        if cur and (w["stage"] != cur[-1]["stage"] or len(cur) >= MAX_WORDS
                    or text_w(" ".join(x["word"] for x in cur + [w])) > MAX_W
                    or w["start"] - cur[-1]["end"] > GAP_HIDE):
            chunks.append(cur)
            cur = []
        cur.append(w)
        ends_phrase = w["word"][-1] in ".,!?;:…"
        nxt = words[i + 1] if i + 1 < len(words) else None
        # a lone short word left over before a break reads badly: let "So you" stay together
        if ends_phrase and not (len(cur) == 1 and nxt and len(w["word"]) <= 2):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)

    # merge chunks that would flash by too quickly into a neighbour in the same stage
    merged = []
    for c in chunks:
        dur = c[-1]["end"] - c[0]["start"]
        if (merged and dur < MIN_CHUNK and merged[-1][-1]["stage"] == c[0]["stage"]
                and len(merged[-1]) + len(c) <= MAX_WORDS
                and merged[-1][-1]["word"][-1] not in ".!?…"):
            merged[-1] += c
        else:
            merged.append(c)
    return merged


def ts(t):
    t = max(0.0, t)
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def esc(t):
    return t.replace("{", "(").replace("}", ")").replace("\\", "")


def build(timings):
    words = timings["words"]
    chunks = chunk(words)
    events = []
    for i, c in enumerate(chunks):
        start = c[0]["start"]
        nxt = chunks[i + 1][0]["start"] if i + 1 < len(chunks) else timings["duration"]
        end = nxt if nxt - c[-1]["end"] <= GAP_HIDE else c[-1]["end"] + 0.25
        text = " ".join(w["word"] for w in c)
        size = SIZE if text_w(text) <= MAX_W else int(SIZE * MAX_W / text_w(text))
        pop = r"\t(0,90,\fscx100\fscy100)"
        base = rf"\an5\fs{size}\fscx88\fscy88{pop}"
        # layer 0: soft blurred shadow, offset down-right; layer 1: the white text
        events.append((0, start, end, rf"{{{base}\pos({CX + 3},{Y + 7})\1c&H000000&\1a&H60&\blur9}}{esc(text)}"))
        events.append((1, start, end, rf"{{{base}\pos({CX},{Y})}}{esc(text)}"))
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{C['font']},{SIZE},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    body = "\n".join(f"Dialogue: {l},{ts(s)},{ts(e)},Cap,,0,0,0,,{t}" for l, s, e, t in events)
    return head + body + "\n", chunks


def main(video_id):
    d = build_dir(video_id)
    timings = json.loads((d / "timings.json").read_text())
    ass, chunks = build(timings)
    (d / "captions.ass").write_text(ass)
    widths = [text_w(" ".join(w["word"] for w in c)) for c in chunks]
    print(f"captions: {len(chunks)} chunks, widest {max(widths):.0f}px (limit {MAX_W:.0f}), "
          f"sizes 1-{max(len(c) for c in chunks)} words -> {d/'captions.ass'}")
    print("  " + " | ".join(" ".join(w["word"] for w in c) for c in chunks[:14]) + " ...")


if __name__ == "__main__":
    main(sys.argv[1])

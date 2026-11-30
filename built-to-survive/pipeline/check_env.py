"""Phase 0: check the tools the pipeline needs and say how to install anything missing.

Run:  .venv/bin/python pipeline/check_env.py
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ok_all = True


def report(name, ok, detail, fix=""):
    global ok_all
    ok_all &= ok
    print(f"[{'OK ' if ok else 'MISSING'}] {name}: {detail}")
    if not ok and fix:
        print(f"          fix: {fix}")


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=120).stdout
    except Exception as e:  # noqa: BLE001
        return f"ERR {e}"


# Python
v = sys.version_info
report("Python", v >= (3, 11), f"{v.major}.{v.minor}.{v.micro} ({sys.executable})",
       "install Python 3.11+ and recreate the venv: python3.11 -m venv .venv")

# Blender
bl = shutil.which("blender")
if bl:
    out = run([bl, "--version"]).splitlines()
    ver = out[0] if out else "?"
    m = re.search(r"Blender (\d+)\.(\d+)", ver)
    report("Blender", bool(m and int(m.group(1)) >= 4), ver,
           "download Blender 4.x LTS from https://www.blender.org/download/lts/")
else:
    report("Blender", False, "not on PATH",
           "download the Linux x64 tarball from https://download.blender.org/release/Blender4.5/, "
           "extract it and symlink the 'blender' binary into /usr/local/bin "
           "(Mac: install the app and alias /Applications/Blender.app/Contents/MacOS/Blender)")

# Eevee needs an OpenGL context; on a headless Linux box without a GPU we run it inside Xvfb.
if sys.platform.startswith("linux"):
    report("Xvfb (headless OpenGL for Eevee)", bool(shutil.which("xvfb-run")),
           shutil.which("xvfb-run") or "not found", "apt-get install -y xvfb libgl1-mesa-dri")

# FFmpeg (needs libass for burned-in captions)
ff = shutil.which("ffmpeg")
if ff:
    first = run([ff, "-version"]).splitlines()[0]
    has_ass = "--enable-libass" in run([ff, "-version"])
    report("FFmpeg", has_ass, first + (" (libass ok)" if has_ass else " (NO libass)"),
           "install an FFmpeg build with libass")
else:
    report("FFmpeg", False, "not on PATH", "apt-get install -y ffmpeg  (Mac: brew install ffmpeg)")

# Python packages
for mod in ("faster_whisper", "elevenlabs", "dotenv"):
    try:
        __import__(mod)
        report(f"python: {mod}", True, "importable")
    except ImportError:
        report(f"python: {mod}", False, "not installed",
               ".venv/bin/pip install faster-whisper elevenlabs python-dotenv")

# Font
font = ROOT / "assets/fonts/Montserrat-ExtraBold.ttf"
report("Caption font", font.exists(), str(font.relative_to(ROOT)),
       "download Montserrat ExtraBold from https://fonts.google.com/specimen/Montserrat")

# API key
env = ROOT / ".env"
key = ""
if env.exists():
    for line in env.read_text().splitlines():
        if line.startswith("ELEVENLABS_API_KEY="):
            key = line.split("=", 1)[1].strip()
key = key or os.environ.get("ELEVENLABS_API_KEY", "")
placeholder = key in ("", "your-elevenlabs-key")
print(f"[{'NOTE' if placeholder else 'OK  '}] ElevenLabs key: "
      + ("placeholder in .env (fine in the cloud session, where the proxy injects the key; "
         "put your real key in .env when running locally)" if placeholder else "set in .env"))

print("\nAll required tools present." if ok_all else "\nSome tools are missing (see fixes above).")
sys.exit(0 if ok_all else 1)

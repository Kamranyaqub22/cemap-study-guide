"""Shared paths, config and small helpers for the pipeline."""
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
BUILD = ROOT / "build"
OUTPUT = ROOT / "output"
CONFIG = json.loads((ROOT / "config.json").read_text())


def load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def load_script(video_id: str) -> dict:
    return json.loads((SCRIPTS / f"{video_id}.json").read_text())


def build_dir(video_id: str) -> Path:
    d = BUILD / video_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def ffmpeg() -> str:
    # ffmpeg 7 if present (the repo's other project needs it); the system one is fine otherwise
    p = Path("/opt/ffmpeg7/bin/ffmpeg")
    return str(p) if p.exists() else "ffmpeg"


def run(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def probe_duration(path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())

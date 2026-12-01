"""Download Poly Haven (CC0) textures and HDRIs into assets/cache/ (git-ignored).

    .venv/bin/python pipeline/assets.py            # fetch everything in ASSETS
Library scenes look files up with polyhaven_path(); nothing is downloaded at render time.
"""
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "assets" / "cache" / "polyhaven"
UA = {"User-Agent": "built-to-survive-pipeline/0.1"}

# name -> (type, resolution). Textures fetch diffuse, OpenGL normal and roughness maps.
ASSETS = {
    "kloofendal_48d_partly_cloudy_puresky": ("hdri", "2k"),   # day sky, soft clouds
    "kloppenheim_07_puresky": ("hdri", "2k"),                 # night sky, moon behind cloud
    "dark_rock_02": ("texture", "1k"),                        # reef rocks
    "medieval_wood": ("texture", "1k"),                       # ship hull planks
    "brown_planks_04": ("texture", "1k"),                     # deck
    # Video 1 additions
    "kloofendal_overcast_puresky": ("hdri", "2k"),            # storm sky
    "qwantani_dusk_2_puresky": ("hdri", "2k"),                # time-lapse dusk
    "aerial_grass_rock": ("texture", "1k"),                   # cliff tops, headlands
    "cliff_side": ("texture", "1k"),                          # cliff faces
    "granite_wall": ("texture", "1k"),                        # Smeaton's granite blocks
}
MAPS = {"Diffuse": "diff", "nor_gl": "nor_gl", "Rough": "rough"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def fetch(name, kind, res):
    files = json.loads(get(f"https://api.polyhaven.com/files/{name}"))
    out = CACHE / name
    out.mkdir(parents=True, exist_ok=True)
    if kind == "hdri":
        dest = out / f"{name}_{res}.hdr"
        if not dest.exists():
            dest.write_bytes(get(files["hdri"][res]["hdr"]["url"]))
        return [dest]
    got = []
    for key, short in MAPS.items():
        dest = out / f"{name}_{short}_{res}.jpg"
        if not dest.exists():
            entry = files[key][res]
            fmt = "jpg" if "jpg" in entry else next(iter(entry))
            dest = dest.with_suffix("." + fmt)
            dest.write_bytes(get(entry[fmt]["url"]))
        got.append(dest)
    return got


def main(names=None):
    for name in names or ASSETS:
        kind, res = ASSETS[name]
        for p in fetch(name, kind, res):
            print(f"  {p.relative_to(ROOT)} ({p.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main(sys.argv[1:] or None)

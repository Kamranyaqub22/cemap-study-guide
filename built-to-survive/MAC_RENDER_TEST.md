# Render-speed test on a Mac (Apple Silicon)

This test renders frames 1–30 of the Phase 2 night shot at full 1080x1920 with Eevee on the Metal GPU. It then prints the average seconds per frame and the estimated time to render a 72-second video.

## 1. Install Blender 4.5 LTS (Apple Silicon)
1. Go to https://www.blender.org/download/lts/4-5/ and download **macOS – Apple Silicon** (a `.dmg` named like `blender-4.5.x-macos-arm64.dmg`).
2. Open the `.dmg` and drag **Blender** into **Applications**.
3. Open Blender once from Applications. If macOS says it can't verify the app, go to **System Settings → Privacy & Security** and click **Open Anyway**, then quit Blender.
4. Optional check in Terminal:
   ```bash
   /Applications/Blender.app/Contents/MacOS/Blender --version
   ```
   The first line should say `Blender 4.5.x`.

## 2. Clone the repo
If `git` isn't installed, macOS offers to install the Command Line Tools the first time you run it. Accept, then run the command again.
```bash
cd ~
git clone -b claude/epic-curie-azd51h https://github.com/kamranyaqub22/cemap-study-guide.git
cd cemap-study-guide/built-to-survive
```
(The repo is private, so GitHub will ask you to sign in. Use your GitHub username and a personal access token as the password, or use `gh repo clone` if you have the GitHub CLI.)

Already cloned? Pull the latest version instead:
```bash
cd ~/cemap-study-guide && git fetch origin && git checkout claude/epic-curie-azd51h && git pull
```

## 3. Run the test
```bash
cd ~/cemap-study-guide/built-to-survive
sh render_test_mac.sh
```
- To render more frames for a steadier average, run `sh render_test_mac.sh 60`.
- Keep the MacBook plugged in and the lid open. A MacBook Air has no fan, so it slows down when it gets hot during long renders. A 60-frame run shows whether the speed holds up.
- The finished frames go in `build/mac_test/night/`. Open `0001.png` to check it looks like the night test shot.

At the end, you'll see something like this:
```
Average seconds/frame:    X.XX s
72 s video (2160 frames): Xh XXm
```
The `GPU` line should say `METAL` and `Apple M4`. Send me those lines.

## Also in the repo
- `blend/test_night.blend` and `blend/test_day.blend` hold the Phase 2 scenes, which you can open in Blender to look around. Press Space to play, or Numpad 0 for the camera view. Their textures load from `assets/cache/polyhaven/`, so keep the folder layout as it is.
- To render the full 5-second shot:
  ```bash
  /Applications/Blender.app/Contents/MacOS/Blender -b --python library/environments/test_shot.py -- --tod night
  ```
  The frames go in `build/look/night/`.

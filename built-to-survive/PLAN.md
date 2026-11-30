# Built to Survive — Channel & Build Plan for Claude Code

Nov 30, 2026 · @Kam

## Overview

The channel is **Built to Survive**: 60–80 second 3D Shorts showing how an ordinary thing was upgraded, step by step, into the engineering that keeps people alive. Every title follows one pattern: **"How a \[ordinary thing\] Becomes a \[life-saving thing\]"**.

**Why this niche**

- **It keeps the formula that works.** The YLIFE channel's hits all put the viewer in danger, then fix the danger one upgrade at a time. Survival engineering has danger built in: storms, fires, floods, collapse, darkness.
- **It doesn't copy their niche.** YLIFE covers military history. Civil and safety engineering (lighthouses, bridges, dams, fire engines, mines) is the same kind of story with no direct competitor.
- **There are hundreds of topics.** Every safety invention has a chain of "it failed, so they added X". That is exactly the stage-by-stage structure.
- **It's evergreen and global.** No language, country or current-events dependency, so videos keep getting views for years.
- **It's visual.** Every upgrade is a physical change you can animate: a wall rises, a lens appears, a pipe connects.

**What Claude Code will build**

A reusable video factory. You write one script file per video (title, hook, stages, facts). The pipeline then generates the voiceover, timed captions and 3D animation, and renders a finished vertical MP4. After the first video, each new one should mostly be a new script plus a few new 3D models.

**Realistic expectations:** on YLIFE, two of 19 videos got 9M of the views, and most got 25K–150K. Plan for 30 videos before judging the channel.

## Retention playbook

Every video must use all ten of these mechanics. They are what kept viewers on the YLIFE trench video (5.4M views) to the end, and often watching twice.

| # | Mechanic | What it means | How we apply it |
| --- | --- | --- | --- |
| 1 | Transformation title | The title promises a before and after with a big gap between them | Always "How a \[humble\] Becomes a \[impressive\]". Never change the pattern. |
| 2 | You are in danger | The first line makes the viewer the character, in trouble | Open with "If you're a \[person\] and \[threat\]…" |
| 3 | Threat on screen by second 2 | Danger is shown, not explained | Frame 1 already shows the storm, fire or rocks |
| 4 | No intro, no logo | Nothing between the swipe and the story | The first word of the voiceover is at 0.0s |
| 5 | Problem → fix → new problem | Every fix creates or reveals the next problem | Each stage ends with "But…" or "Then…" setting up the next |
| 6 | Visible upgrade | Each fix animates on screen in 1–2 seconds | The camera holds still so before and after are in one frame |
| 7 | Escalation | Each threat is bigger than the last | Rain → storm → hurricane; one ship → a fleet |
| 8 | One surprising fact | A detail people comment on and share | Placed at about 60% of the video, flagged with "This isn't a mistake…" or similar |
| 9 | Short caption chunks | 1–3 words on screen at a time, synced to the voice | Works with sound off; eyes keep reading |
| 10 | Seamless loop | The last shot matches the first | The final line also flows into the first line when it replays |

**Rules that apply to every script**

- Second person throughout ("you", "your"). Never "people in the past".
- Short sentences, about 2.5–3 words per second. No sentence over 12 words.
- No dates or names in the first 10 seconds. Context comes after the hook.
- One idea per stage. If a stage needs two sentences of explanation, split it.
- End before the viewer expects it. No outro, no "subscribe", no summary.

## Script template

Every video is about 72 seconds, split into 9 beats. Claude Code should treat this as the default timing, stretched or squeezed slightly to fit the voiceover.

| Time | Beat | Voiceover job | What's on screen |
| --- | --- | --- | --- |
| 0–4s | Hook | "If you're a \[person\] and \[threat\]…" | Character in danger, threat visible |
| 4–10s | Stage 1: first fix | The simplest possible solution | The humble starting object appears |
| 10–18s | Stage 2 | "But \[problem\]. So you \[fix\]." | First upgrade animates in |
| 18–26s | Stage 3 | Bigger problem, smarter fix | Second upgrade, camera pulls wider |
| 26–34s | Stage 4 | Escalate the threat | Threat gets worse on screen |
| 34–44s | Surprising fact | "This isn't a mistake…" or "Here's the clever part…" | Close-up or cutaway of the clever detail |
| 44–54s | Stage 5 | The breakthrough upgrade | The biggest transformation, slow orbit |
| 54–64s | Stage 6: final form | What it became and what it does | Wide hero shot of the finished thing |
| 64–72s | Loop | A line that also leads into the hook | Camera returns to the exact opening frame |

**Script file format** (one JSON file per video):

```json
{
  "id": "001-candle-lighthouse",
  "title": "How a Candle Becomes a Lighthouse",
  "character": "sailor",
  "environment": "rocky-coast-night",
  "stages": [
    {
      "id": "hook",
      "voiceover": "If you're a sailor at night, the rocks are invisible.",
      "scene": "ship-near-rocks",
      "camera": { "move": "slow-push-in", "from": "wide", "to": "medium" },
      "animations": [{ "type": "waves", "intensity": 0.6 }],
      "hold": 0.5
    }
  ],
  "facts_to_verify": ["..."],
  "music": "tension-low"
}
```

## First 20 titles

The titles are in suggested posting order. The first five have the clearest danger and the most dramatic visual change, so the channel starts strong. Each one reuses the same character rig with a different outfit.

| # | Title | You are… | The danger |
| --- | --- | --- | --- |
| 1 | How a Candle Becomes a Lighthouse | a sailor at night | Invisible rocks |
| 2 | How a Bucket Becomes a Fire Engine | living in a wooden town | The street is on fire |
| 3 | How a Torch Becomes a Miner's Safety Lamp | a coal miner | The air itself can explode |
| 4 | How a Mud Wall Becomes a Dam | a farmer by a river | The flood season |
| 5 | How a Log Becomes a Suspension Bridge | a traveller | A canyon with a river below |
| 6 | How a Hut Becomes an Earthquake-Proof Skyscraper | living in a city on a fault line | The ground shakes |
| 7 | How a Rope Becomes a Safe Elevator | a worker in a tall building | The rope snaps |
| 8 | How a Raft Becomes a Lifeboat | a passenger on a sinking ship | Freezing water |
| 9 | How a Kite Becomes a Lightning Rod | living in a church-tower town | Lightning keeps striking |
| 10 | How a Well Becomes a City Water System | living in a crowded city | The water makes people sick |
| 11 | How a Wet Cloth Becomes a Firefighter's Air Tank | a firefighter | The smoke, not the flames |
| 12 | How a Bell Becomes a Foghorn | a ship's captain | Thick fog near the coast |
| 13 | How a Wooden Post Becomes a Mine That Won't Collapse | a miner | The roof is cracking |
| 14 | How a Sandbag Becomes a Flood Barrier | living by a tidal river | A storm surge is coming |
| 15 | How a Fence Becomes an Avalanche Barrier | living in a mountain village | Snow above the houses |
| 16 | How a Ditch Becomes a Sewer System | living in a growing city | Disease from the streets |
| 17 | How a Horse Cart Becomes an Ambulance | injured far from help | Every minute counts |
| 18 | How a Ditch Becomes a Tornado Shelter | a farmer on the plains | A tornado on the horizon |
| 19 | How a Leather Strap Becomes a Seatbelt | a passenger in an early car | A crash at speed |
| 20 | How a Smoke Signal Becomes a Tsunami Warning | living on the coast | The sea pulls back |

Every script must list its key facts in `facts_to_verify`, and you check them against a reliable source before rendering. One wrong fact in the comments can undo a video's credibility.

## Video 1 script: How a Candle Becomes a Lighthouse

The story follows the real Eddystone Rocks off Plymouth, where three lighthouses failed before the design that changed engineering. Real failures make the escalation true, not invented. The script runs to about 165 words, which is roughly 70 seconds at a natural pace.

| Time | Voiceover | Visual and camera |
| --- | --- | --- |
| 0–4s | If you're a sailor at night, the rocks are invisible. | A small wooden ship rocking in dark water. Jagged rocks just under the waves, barely visible. Slow push-in. |
| 4–10s | So someone lights a fire on the cliff. Now you can see the coast. | A bonfire flares up on a cliff top. Warm light spills across the water. Camera holds. |
| 10–18s | But the deadliest rocks are miles out at sea. So you build a tower right on top of them. | Camera cranes up and out to sea. A wooden tower assembles plank by plank on a tiny rock. |
| 18–26s | Then a storm hits. In one night, the tower is gone, and its builder with it. | Waves grow huge, the sky darkens. The tower shakes, then is swept away in one wave. Empty rock. |
| 26–34s | So you build it again. Stronger. It lasts forty-seven years, until one candle spark sets the roof on fire. | A sturdier wooden tower rises. Time-lapse sky. A small spark at the top becomes flames. |
| 34–44s | So an engineer studies an oak tree. Wide base. Heavy bottom. Storms bend around it. | Cutaway: a transparent oak tree trunk morphs into the curved outline of a stone tower. |
| 44–50s | He builds it in granite, and every stone locks into the next, like a jigsaw. | Granite blocks fly in and lock together with visible dovetail joints. Slow orbit. **(surprising fact)** |
| 50–58s | But the flame is still too weak. So a lens made of glass rings bends it into one beam, visible twenty miles away. | Inside the lantern room. A ribbed glass lens assembles around the flame. A beam shoots out across the sea. |
| 58–64s | And it spins. Every lighthouse flashes its own pattern, so you know exactly where you are. | Wide aerial at night. Three lighthouses along a coast, each flashing a different rhythm. |
| 64–72s | Because without it, at night… | Camera drops back down to sea level beside the small ship, matching the opening frame, and the light goes out. Loop. |

**Facts to verify before rendering**

- The first Eddystone tower, by Henry Winstanley, was lit in 1698 and swept away in the Great Storm of 1703 with Winstanley on it. [Wikipedia](https://en.wikipedia.org/wiki/Eddystone_Lighthouse)
- Rudyerd's wooden tower stood 47 years and burned in December 1755, probably from a candle spark. [Trinity House](https://trinityhouse.co.uk/lighthouses-and-lightvessels/eddystone-lighthouse)
- John Smeaton modelled his 1759 tower on an oak tree and dovetailed the granite blocks together. [ASCE](https://ASCE.org/about-civil-engineering/history-and-heritage/historic-landmarks/eddystone-lighthouse)
- The first Fresnel lens was lit at Cordouan, France, on 25 July 1823 and was visible more than 20 miles out. [Guinness World Records](https://www.guinnessworldrecords.com/world-records/717348-first-fresnel-lens-in-a-lighthouse), [NPS](https://www.nps.gov/caha/learn/historyculture/fresnellens.htm)
- Each lighthouse's unique flash pattern is called its "characteristic" and tells sailors which light they are seeing. [NPS](https://www.nps.gov/articles/fresnel-lens.htm)

The opening bonfire beat is a general simplification (the earliest lighthouses used open flames), not a claim about Eddystone.

## Visual style and pacing

Use the semi-realistic, game-like look of the trench video (the 5.4M one), with slightly more camera movement borrowed from the Pentagon video. The aim is "a good-looking video game", not photorealism and not flat low-poly.

**Look**

- **Materials:** textured but simple. Stone, wood, water, grass and soil have visible texture; no fine detail or clutter.
- **Sky and light:** soft clouds, warm sun for day scenes, deep blue moonlight for night scenes. Soft shadows, light fog that fades the distance.
- **Water:** stylised animated ocean with foam on wave crests. This is the most reused element, so it's worth getting right once.
- **Character:** one reusable, stylised human rig with game-like proportions. Outfits change per video (sailor, miner, firefighter). Readable silhouette, simple face.
- **Palette:** earthy and natural. Each video gets one accent colour for the "hero" object (the light, the fire, the water).

**Motion and timing**

| Element | Rule |
| --- | --- |
| Scene length | 6–10 seconds per stage |
| Upgrade animation | 1–2 seconds: rise from the ground, pieces fly in and lock, slight overshoot then settle |
| Hold after an upgrade | 1.5–3 seconds of near-still camera so the change lands |
| Camera | Always moving slightly: slow push, gentle orbit, crane up to aerial. Never fully static. |
| Easing | Ease-in-out on every move; overshoot (back-out) only on things snapping into place |
| Transitions | Camera moves between scenes (pull up to aerial, push through a door) rather than hard cuts; hard cuts only for impact moments |
| Cutaways | Cross-section or transparent views for the clever detail (the oak-tree shape, the dovetail joints) |
| Physics moment | One per video: something breaking, collapsing or being swept away |

**Captions**

- White, bold, rounded sans-serif (such as Montserrat ExtraBold), with a soft dark shadow, not a heavy outline.
- 1–3 words at a time, timed to each word of the voiceover.
- Placed at about 70% of the screen height, inside the safe zone.

**Audio**

- One calm, slightly dramatic narrator voice, the same on every video.
- A low ambient music bed that ducks under the voice.
- Sound effects on every upgrade (wood thuds, stone locks, whoosh) and on threats (wind, waves, crackle). Sound effects are a big part of why these feel satisfying.

## Technical pipeline

Use **Blender, driven by Python**, for the 3D, and a Python orchestrator for everything else. Blender's Eevee renderer gets the semi-realistic look (water, fog, soft shadows) far more easily than a browser engine, and Claude Code can script all of it without you opening Blender.

&#91;embedded content: video pipeline · 7 steps, 1 manual check\]

The audio and the 3D run side by side. The voiceover's word timings set how long each stage lasts, so the picture always matches the narration.

| Part | Tool | Why |
| --- | --- | --- |
| Orchestrator | Python 3.11+ CLI (`make_video.py 001-candle-lighthouse`) | One command runs the whole pipeline |
| 3D scenes and rendering | Blender 4.x, headless, Eevee renderer, scripted with `bpy` | Good look, free, fully scriptable |
| Textures, skies | Poly Haven (free CC0 textures and HDRIs) | Realistic materials with no licence worries |
| Models | Quaternius and Kenney (CC0), plus simple models Claude Code builds in code | Free for commercial use |
| Character and animations | One rigged character + Mixamo animations (walk, look, point, brace) | Reused in every video |
| Voiceover | ElevenLabs (or any good TTS), one fixed voice | Consistent narrator |
| Word timings | faster-whisper on the voiceover file | Exact per-word timing for captions and scene sync, with any voice |
| Captions, audio mix, final encode | FFmpeg with ASS subtitles | Burned-in animated captions, music ducking, MP4 output |
| Sound effects and music | Pixabay audio and YouTube Audio Library | Free to use on YouTube |

**Project structure**

```
built-to-survive/
  scripts/            # one JSON per video (001-candle-lighthouse.json)
  library/
    environments/     # reusable Blender scenes: ocean, cliff, town, mine
    props/            # towers, lenses, buckets, beams
    characters/       # base rig + outfits
    animations/       # reusable moves: rise, fly-in-lock, collapse, sweep-away
    camera_moves/     # push-in, orbit, crane-up, match-cut-to-start
  audio/              # sfx, music beds
  pipeline/           # tts.py, timings.py, build_scene.py, render.py, captions.py, mix.py
  output/             # final MP4s + preview stills
```

**Key rule:** scenes are built from the library by name. Video 2 should reuse the ocean, the character, the camera moves and the animation types, and only add new props. That is what makes 2–3 videos a week possible.

## Build plan for Claude Code

Build in seven phases and approve each one before moving on. The order is deliberate: the cheap parts (audio, captions) are proved first, and the look is approved on one test shot before any real scenes are built.

**Before you start:** export this doc as Markdown, save it in the project folder as `PLAN.md`, and tell Claude Code to read it. Every prompt below assumes it has.

### Phase 0: Setup

```
Read PLAN.md. Set up the project "built-to-survive" with the folder structure from the
Technical pipeline section. Check that Blender 4.x (headless), FFmpeg and Python 3.11+
are installed and tell me how to install anything missing. Create a Python venv with
faster-whisper and the ElevenLabs SDK. Store API keys in a .env file (git-ignored).
Write a CLAUDE.md that summarises the style rules, retention rules and folder structure
so every future session follows them.
```

### Phase 1: Voice and captions

```
Build pipeline/tts.py, pipeline/timings.py and pipeline/captions.py.
Input: scripts/001-candle-lighthouse.json (create it from the Video 1 script in PLAN.md).
1. Generate the voiceover with ElevenLabs (calm, slightly dramatic male narrator; make
   the voice ID a config value).
2. Get word-level timestamps with faster-whisper.
3. Build ASS captions: 1-3 words per chunk, bold rounded sans-serif, white with soft
   shadow, at 70% screen height, 1080x1920.
4. Render a test MP4 of the captions and voice over a plain dark background.
Done when: the captions match the voice word for word when I watch it.
```

### Phase 2: Approve the look

```
Build the first reusable environment: library/environments/ocean_night.
Night sea with animated stylised waves and foam, moonlit blue sky with soft clouds,
light fog, a rocky reef just breaking the surface, a small wooden sailing ship.
Use Poly Haven textures and an HDRI. Eevee, 1080x1920, 30fps.
Render ONE 5-second test shot: a slow push-in on the ship near the rocks.
Also render a daytime version of the same shot.
Target look: a good-looking stylised video game, semi-realistic, NOT photoreal and NOT
flat low-poly. Show me both renders and the render time per frame.
```

Don't continue until you're happy with this shot. Every video inherits it.

### Phase 3: The reusable library

```
Build the reusable library, each as a Python function that takes parameters:
- Camera moves: push_in, orbit, crane_up, aerial_pull_back, match_to_start_frame.
  All with ease-in-out.
- Animations: rise_from_ground, fly_in_and_lock (slight overshoot then settle),
  assemble_piece_by_piece, swept_away_by_wave, catch_fire, morph_outline
  (shape A to shape B), cutaway_transparent.
- Character: one stylised rigged human (Mixamo-compatible), with a sailor outfit
  first. Animations: idle, look_up, point, brace.
Render a 20-second showreel that demos every item.
```

### Phase 4: Script to scenes

```
Build pipeline/build_scene.py and pipeline/render.py.
Read the script JSON and build one Blender scene per stage from the library, by name.
Each stage's length comes from the word timings of its voiceover line (plus its "hold"
value). Upgrade animations take 1-2s, then the camera holds near-still for 1.5-3s.
The last stage must end on exactly the same camera position and frame as the first so
the video loops. Render all stages to frames.
Add a --preview flag that renders at 25% resolution and every 3rd frame, for quick checks.
```

### Phase 5: Video 1, finished

```
Build pipeline/mix.py and make_video.py (one command runs every step).
Mix: voiceover, a low ambient music bed ducked under the voice, and sound effects on
every upgrade and threat (waves, wind, wood, stone locking, fire, whoosh).
Burn in the captions. Export H.264 MP4, 1080x1920, 30fps.
Build any props Video 1 still needs: wooden tower, burning tower, oak-tree morph,
granite dovetail blocks, Fresnel lens, rotating beam, coastline with 3 lighthouses.
Run: python make_video.py 001-candle-lighthouse
```

### Phase 6: Quality check

```
Watch-through checklist for output/001-candle-lighthouse.mp4. Check and fix:
- Threat visible in the first 2 seconds, first word at 0.0s, no logo or intro.
- No shot is completely static.
- Every upgrade animates in 1-2s then holds.
- Captions never covered by the YouTube UI (bottom 20%, right 15%).
- The loop is seamless when the video replays.
- Total length 65-80 seconds.
Also export the best frame as a 1080x1920 cover image.
```

### Phase 7: Prove it's reusable

```
Create scripts/002-bucket-fire-engine.json from the template in PLAN.md (title 2 in the
list). Build only the new environment and props it needs and reuse everything else.
Report which library items were reused and how long the whole video took to make.
```

If video 2 takes much more than a day of work, ask Claude Code what to move into the library.

## Publishing and testing

Post 3 videos a week for the first 10 weeks (30 videos), then decide what to double down on. Judge the channel on the batch, not on any single video.

**Posting**

- **Schedule:** the same three days every week, at the same time. Consistency helps the algorithm learn your audience.
- **Title:** exactly the "How a X Becomes a Y" pattern, no emoji, no hashtags in the title.
- **Description:** one line plus 3–4 hashtags (#engineering #history #howitsmade #shorts).
- **Cross-post:** upload the same file to TikTok and Instagram Reels. It costs nothing, and some topics take off on one platform and not another.
- **Comments:** pin a comment with one extra fact and a question ("Which lighthouse is near you?"). Replies in the first hour help.

**What to watch in YouTube Studio** (rough targets, not guarantees)

| Metric | Where | Healthy | What it tells you |
| --- | --- | --- | --- |
| Viewed vs. swiped away | Shorts analytics, Reach | 70%+ viewed | Whether the first 2 seconds work |
| Average percentage viewed | Engagement | 90%+ (over 100% means people rewatch) | Whether the stages keep people watching |
| Audience retention graph | Engagement | Flat, with no sharp drop | Exactly which second loses people |
| Shares and comments per 1,000 views | Engagement | Rising over time | Whether the surprising fact lands |

**How to improve**

- **Swiped away a lot:** the hook is the problem. Test a scarier first line and show the threat in frame 1.
- **A sharp drop mid-video:** that stage is too slow or too wordy. Cut it, or make the upgrade more visual.
- **Low rewatch:** the loop isn't seamless, or the ending drags. Tighten the last 5 seconds.
- **Change one thing at a time** between videos, so you know what made the difference.

**When one takes off:** do what YLIFE did. Within two weeks, make 2–3 videos close to that topic (if the lighthouse hits, do the foghorn, the lifeboat and the sea wall next). Keep the title pattern identical.

**Monthly review:** export the stats for every video into a sheet. Rank by "viewed vs. swiped" and average percentage viewed, and look for patterns in the top 5 (the type of danger, setting, night vs. day, which surprising fact).

# Integrating the first-person record change

For the integrator and ah-room. Paths are in `art/after-hours/hands/pov/`. Nothing here is on the site yet.

## The tracks move the objects

Five files of plain numbers, 70 KB, 19 KB compressed. `track.mjs` reads them. It is pure and uses no three.js.

| File | Moves |
|---|---|
| `tonearm-pov.json` | `tt_tonearm`, for any needle angle. Played backwards, it puts the arm back |
| `old-record-off-pov.json` | the old record, relative to the spindle |
| `sleeve-and-record-out-pov.json` | the chosen sleeve and its record, from any shelf place, and the eyes |
| `record-down-pov.json` | the new record |
| `sleeve-home-pov.json` | the empty sleeve, and the eyes |

- `change.mjs` joins them: `buildChange({ from, to, needle, play, aspect }, data?)` returns `at(t)`, `beats` and `duration`.
- `at(t).nodes` has the ritual's node names and the ritual's coordinates, plus `arm`. `at(t).eyes` is the camera.
- Leave out `data` and there are no hands. The objects are identical, and `check_change.mjs` tests that.
- `at(0)` and `at(duration)` are the resting states of `ritual/timeline.ts`. The one difference is `play: true`, which ends with the needle down. Use `play: false` until the music reports `playing`, then play the tonearm step.
- **Skip and reduced motion:** show `at(duration)`.
- **Not built:** interrupting a change halfway. Until then, finish or skip the first-person change before starting another.

## The eyes

`povCamera(aspect)` in `pov.mjs` gives the pose at the turntable: eyes at `(-0.645, 1.60, -1.25)`, lens 35°, bottom of the picture 79.1° below level on every screen. During a change, `at(t).eyes` takes over: it looks up to the shelf and back, and starts and ends in that pose.

## The hands

- Fetch `arm.glb`, `pov.json`, `shape.bin` and `skin_detail.webp` (about 277 KB) when somebody reaches the turntable. If they fail to load, the change plays without hands.
- `harness/PovLayer.jsx` shows the drawing: building both arms from the one mesh, `reshape()` for the thumbs, and the bones.
- **Build the skin shader while the room loads.** `primer()` in that file draws the finished material on one hidden triangle for eight frames, with no download. Without it, the room froze for 1.0 to 1.5 s when the hands arrived. Swap the pictures on the same material later; do not create a new one.
- three.js 0.169 shader chunks are patched by name and throw if they change.

## Contract

The record, sleeve and tonearm never read the hands, so "objects never depend on hands" holds. `contracts.md` needs the new beat names: `pov-` plus the step's name.

## Running the tools on Studio

Not tried. The tools are written for this Mac, so Studio would need:

- **Processor work** (grips, tracks, measuring): Blender 5.3 for `build_arm.py`, Python 3.11 with numpy and Pillow, and Node 22 with the site's packages. The `.sh` files need bash, or a small runner in their place; they contain Mac paths.
- **Inputs:** `AH_ASSETS/hands/mpfb2-data` and `AH_ASSETS/hands/makehuman-skins02`. The present Studio helper leaves out hands source assets.
- **Captures:** Chrome through playwright-core, `ffmpeg`, and the GPU lock. `--use-angle=metal` must become D3D11. The labels use a Mac font.
- **Stays on the M2:** frame rate and memory.

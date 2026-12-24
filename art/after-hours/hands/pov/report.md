# First-person hands: laying the record down

23 December 2026, against integration `7f831ec`. Ben decides on the look.

**Verdict: this one works. I recommend going on with first-person hands.** I judged single frames and measurements and cannot watch playback, so please watch `pov-full-speed.mp4` first.

## Against the old reasons for saying no

| Old problem | Now |
|---|---|
| The record landed by itself | It lies flat at 2.87 s. The left hand lets go at 2.95 s, the right at 3.05 s |
| An arm swept across the picture | Both arms come in from the bottom and leave the same way |
| Things floated beside the hand | Nothing moves without a hand on it |
| On a phone it read as a fist | Thumb and pointer finger are clear on both hands |

## How the platter problem is solved

The record overhangs the mat by 4 mm, with only about 3 mm of air above the platter's metal rim, so no finger fits underneath. The hands hold the edge alone, from both sides, with thumb and pointer finger. No fingertip has to get out of the way. The left edge lands first, at a tilt of 2.1°, then the right side is laid down.

## What is still weak

1. **The pointer fingers are rather straight,** the right one most. The tonearm leaves little room for that hand.
2. **The right thumb sits close to the middle finger,** so from above it can look like a pinch of its own.
3. **The skin does not flatten where it presses.** It overlaps the edge by 0.2 to 0.3 mm instead.
4. **The last centimetre is very gentle.** If it feels slow in the film, about 0.3 s can go.
5. **Both arms are one mesh, mirrored.** Grip, timing and finger positions differ; the skin is the same.

## Measured

Every frame at 60 per second, on the vertices the browser draws. `motion-chart.png` shows the first two rows over time.

| | Left | Right |
|---|---|---|
| Thumb to record while held (minus is pressed in) | −0.21 mm | −0.31 mm |
| Pointer finger to record while held | −0.33 mm | −0.30 mm |
| Sliding while held | 0.000 mm | 0.000 mm |
| Nearest to the platter | 1.8 mm | 1.3 mm |
| Nearest to the deck | 2.7 mm | 2.9 mm |
| Nearest to the tonearm | 333 mm | 0.9 mm, while leaving |
| Wrist, top speed | 1.00 m/s | 0.95 m/s |
| Wrist, most acceleration | 3.4 m/s² | 3.1 m/s² |
| Wrist, most jerk | 32 m/s³ | 29 m/s³ |
| Wrist bent back | 11° to 52° | 23° to 62° |
| Wrist sideways, most | 20° | 21° |

- Sliding is zero by design: record and hands share one movement while it is held.
- Top speeds are on the way out. Speeds and angles count only while the arm is in the picture.
- The record never overlaps the platter, and the hole is centred before it reaches the spindle. Hole and spindle are modelled at the same width, so the tilt makes them overlap by less than 0.1 mm.

| | Result | Limit |
|---|---|---|
| Triangles, both arms | 29,198 | 30,000 |
| Download | 222,780 bytes, fetched on request | 1 MB |
| Added to the first view | Code only, no model or picture. Code size not measured | nothing |

Frame rate: production build, M2, 1440 × 900 at 2×, high quality, four changes with and four without hands, alternating. Other workers were using the machine.

| Run | At display rate, with / without | Slow frames, over 20 ms | Limit off, median ms, with / without |
|---|---|---|---|
| Quieter | 60.0 / 60.0 fps | 0 / 0 of 1,012 | 16.7 / 16.1 |
| Busier | 57.9 / 58.5 fps | 33 / 23 | 16.4 / 16.1 |

**60 fps holds, but with nothing to spare.** The hands cost 0.3 to 0.6 ms. The room alone already uses about 16 of the 16.7 ms from this view at this size. A final check on a quiet machine is still needed.

Moving shadows on the wood and deck are off, because they cost up to 0.7 ms and dropped frames in both runs. The hands still throw shadows on the record, the platter and each other. An earlier set of films with these shadows is in `earlier-with-shadows/`; the difference is small.

## The hand

Our present hand stays: MakeHuman with Mindfront's skin, both CC0. `hand-comparison.png` shows it beside four public ones in the same poses and light.

| Hand | Licence, read in the author's repository | Verdict |
|---|---|---|
| MakeHuman, present | [CC0](https://static.makehumancommunity.org/about/license.html) | Only believable skin: veins, knuckles, nails |
| Antonia, Olaf Delgado-Friedrichs and others | [CC BY 3.0](https://github.com/Upliner/CharMorph-db/blob/master/characters/antonia/license.txt) | Bends cleanly; painted orange skin, long nails |
| Momentum Human Rig, Meta | [Apache 2.0](https://github.com/facebookresearch/MHR/blob/main/LICENSE) | Best shape and thumb; no skin picture, no nails |
| Reom, ComplexAce and Hope | [CC BY, no version stated](https://github.com/Upliner/CharMorph-db/blob/master/characters/reom/config.yaml) | Waxy; wrist kinks |
| Godot XR Tools, Miodrag Sejic | [CC0](https://github.com/GodotVR/godot-xr-tools/blob/master/addons/godot-xr-tools/hands/License.md) | Leathery; no forearm |

Not fetched, because it needs an account: [PolyOne's VR hands](https://sketchfab.com/3d-models/free-pack-vr-hands-rigged-b3b8309e59c748e3956531c8f57dd233), free, CC BY 4.0. Paid models start around $15 on CGTrader; I saw prices only in search results and did not read the terms. Tripo is not needed now.

## The other beats

`beats.png`, stills only: picking a sleeve, sliding the record out, lifting the old record, moving the tonearm. None has been tried in motion.

- Lifting the old record uses the tested grip, so it is the safest next one.
- In the two sleeve stills the hands overlap the card by up to 9 mm, out of sight behind it. That has to be solved before they move.
- In the second still, thumb and pointer finger pinch the vinyl 8 to 13 mm in from its edge. A careful listener would touch only the edge.

## What the site would need

1. **ah-room:** the turntable pose. Eyes at `(-0.645, 1.60, -1.25)`, lens 35°, bottom of the picture 79.1° below level on every screen. `povCamera(aspect)` in `pov.mjs` gives it. This fits the 0.25 m distance and the 62° limit.
2. **Integrator, a decision:** in this view the record follows the hands. The contract says objects never depend on hands, so this beat needs its own timeline or an exception. Today's timeline is untouched.
3. **Integrator, optional:** moving shadows on the baked wood and deck, a small change to `zones/materials.ts`. It costs frame rate; see above.
4. **Integrator:** build the skin shader while the room loads. Without that, fetching the hands stopped the room for 1.0 to 1.5 s. With it, the worst frame was 17 to 33 ms at display rate.
5. **Sounds:** the record touches at 2.82 s and lies flat at 2.87 s.

## Not checked

Safari, Firefox, a real phone, low quality, memory, reduced motion, skipping or interrupting, a real release instead of the test pressing, and a spinning platter.

## Files

Films are exact frames stepped through the movement. Nothing is interpolated.

| In `AH_ASSETS/reviews/hands-pov/` | |
|---|---|
| `pov-full-speed.mp4`, `pov-slow.mp4`, `pov-phone.mp4` | The movement; slow is a quarter speed |
| `contact-sheet.jpg`, `contact-sheet-phone.jpg`, `beats.png`, `hand-comparison.png` | Stills |
| `motion-check.json`, `motion-chart.png`, `frame-rate.json` | Measurements |

| In `art/after-hours/hands/pov/` | |
|---|---|
| `fetch_sources.sh`, `lineup.py`, `sheet.py` | The comparison |
| `make_arms.sh <work> <out>` | The arms from their sources, about a minute |
| `make_harness.sh <commit> <out> <new folder>` | A throwaway copy of the site with the hands |
| `pov.mjs` | The movement, a pure `at(time)` |
| `harness/run.sh <harness> <script> <port> …` | `check_pov`, `capture_pov`, `stills_pov`, `perf_pov` |
| `fit_grips.py`, `fit_beats.py`, `lift_still.py` | The grips: tested ones, and those for the stills |
| `measure.py`, `chart.py`, `film.sh`, `contact.py`, `beats_sheet.py` | Numbers, chart, films, sheets |

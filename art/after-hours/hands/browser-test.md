# Hands: one movement in the browser

23 December 2026. Left hand, lighter skin, `record-down`, against the ritual at `0c18b36`. Ben decides on the look.

**Verdict: the hand is good enough; this movement is not. I recommend no hands in the current record change.** I judged single frames and measurements, and cannot watch playback, so please watch the full-speed films before deciding.

![Turntable camera](images/browser-turntable.jpg)

## What works

- Skin, nails, knuckles, grip, scale and light hold up beside the turntable, also at retina resolution. The fine skin map helped.
- The fingers touch the record within 0.15 mm and do not slide.
- The wrist stays within a human range, and nothing pops.
- It costs no measurable frame rate and 351 KB.

## What looks false

1. **The record lands by itself.** The hand has to let go 5.5 cm above the platter, or the fingers under the edge hit it. The record then sinks for 0.21 s beside an open palm. This is the worst one.
2. **The arm crosses the picture.** The record comes in from the right and the left arm belongs on the left, so the sleeve sweeps across the turntable camera and covers about half the picture for roughly 0.1 s. The hand is in view for only about 0.55 s.
3. **Everything else still floats.** From the cabinet camera, one hand makes it more obvious that the sleeve and the old record move on their own.
4. **It is hurried.** The wrist reaches 1.8 m/s to keep the approved pace.
5. **On a phone** the fingers are mostly hidden behind the wrist, so it reads as a fist.

Smaller: the sleeve's folds do not move, and the hand casts a shadow on the record and platter but not on the deck or console, because those are baked.

The first four come from the choreography and camera, not the model. Fixing them means hands for every beat, a slower landing and a new camera. That is a new ritual, and Ben chose to keep this pace.

**If Ben likes it anyway:** the smallest next step is a grip for the landing that holds the record by its rim until it touches the platter, with a second hand on the other side.

## Measured

| | Result |
|---|---|
| Triangles | 24,432: skin 13,424, sleeve 11,008. Target 25,000 |
| Download | 350,978 bytes: model 312,248, pose data 4,194, two detail maps 34,536. Target 1 MB |
| Grip slip while held | 0.000 mm. The hand is fixed to the record, so this is by design |
| Gap at each finger while held | −0.03 to 0.14 mm |
| Deepest overlap with the record | 0.1 mm |
| Overlap with platter, turntable base, console, sleeve | None |
| Wrist while holding | Bent back 31° to 56°, sideways 4° to 14° |
| Wrist, whole movement | Up to 57° back and 20° sideways; forearm twist up to 70° |
| Largest change of step between two frames | Wrist 3.8 mm, elbow 6.6 mm, at 3.25 s, where the record itself brakes |

Every frame at 60 per second, on the vertices the browser draws. The lamp, tonearm, amplifier and wall were not in the overlap check; I saw no contact in the frames.

Frame rate: production build, M2, 1440 × 900 at 2×, high quality, eight changes with and eight without the hand, alternating in one page. Other workers were using the machine.

| Run | At display rate, with / without | Limit off, median ms, with / without |
|---|---|---|
| 1, before the fix below | 59.9 / 59.9 fps, no slow frames | 11.7 / 11.8 |
| 2 | 59.9 / 59.9 fps, 3 / 49 frames over 20 ms | 12.1 / 12.1 |
| 3 | 59.9 / 59.9 fps, no slow frames | 11.8 / 10.9 |

Run 1 also showed a 711 ms freeze when the hand first appeared. Drawing it once out of sight during loading removed it: the worst first change was 48 ms in runs 2 and 3.

## Not checked

- Safari, Firefox, a real phone, low quality, memory use.
- Interrupting or skipping the change while the hand is in view.
- Any other beat, the right hand, the darker skin, the cue and TV poses.
- The room after the next bake. This used the published v0.2 room with the ritual's records and sleeves added.

## For the integrator and task C

Only if hands go ahead:

- The hand needs the running timeline, to look ahead and to know the beats. `RitualPlayer.timeline` is private; the harness reads it anyway. The player would need to expose it.
- `record-down` asks for `flat-edges` with the fingers pointing at the record's centre. This test used `pinch-edge` at the near left of the rim (238°), because a single hand has to grip.
- In the contract the left hand holds the sleeve until the instant it should hold the record. It needs about 0.7 s to change over.

Separately: the site's `next build` failed once and then passed unchanged. Google Fonts had returned a font address without a file extension, which Next 14.2.3 cannot read. It could hit any build, including a deploy.

## Films and files

In `AH_ASSETS/reviews/hands/`: `turntable-`, `cabinet-` and `phone-full-speed.mp4`, `turntable-` and `cabinet-slow-quarter.mp4`, three contact sheets, close stills, and the raw measurements. The films are exact frames stepped through the timeline, not screen recordings, and nothing is interpolated.

| Script | Does |
|---|---|
| `make_hand.sh <work> <out>` | Builds the hand from its sources, no GPU. About four minutes, or seconds when it reuses an earlier sleeve |
| `make_harness.sh <commit> <model.glb> <hand> <new folder>` | Copies the site at a ritual commit and adds the hand |
| `harness/run.sh <harness> check_motion.mjs <port> <out.json>` | The measurements. Start the harness's server first |
| `harness/run.sh <harness> capture.mjs …`, `harness/film.sh` | Frames, then films |
| `harness/run.sh <harness> perf_hand.mjs <port> <out.json>` | Frame rate; needs a production build |
| `harness/hand.mjs`, `harness/HandLayer.jsx` | The movement and the drawing |

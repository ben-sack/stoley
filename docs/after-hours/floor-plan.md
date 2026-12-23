# After Hours floor plan

For Ben, to choose one. Everything here is a proposal. The listening corner and its opening stay exactly as built in all three options.

## Summary

**The question is what you want to see through the opening: the pool table, the TV or the bar.**

**I recommend A, pool ahead.** On arrival you see lit green cloth, a few balls and the low lamp above the chair, so there is an obvious reason to walk through. The TV lounge and bar sit in the same room behind the brick wall, and appear as you step in.

| | **A. Pool ahead** | **B. TV lounge ahead** | **C. Bar ahead** |
|---|---|---|---|
| On arrival you see | Pool lamp, cloth, bottles behind | A small glowing screen, partly behind the floor lamp | Counter and bottles, close to today |
| Hidden until you walk in | TV, sofa, bar | Pool, bar | Pool, TV, sofa |
| New room | One, 7.7 x 6.7 m | One, 11.35 x 4.3 m | Three: 5.3 x 4.3, 4.4 x 3.7, 3.4 x 3.8 m |
| New floor area | 51 m² | 49 m² | 52 m² |
| Extra first-view download, estimated | 0.4 to 1.0 MB | 1.0 to 2.5 MB | 0.3 to 0.8 MB |
| Fits the 1.3 MB left before the 12 MB limit | Yes, if the table stays simple | Doubtful | Yes |
| New lightmaps, estimated | 3 to 4 | 4 | 4 to 5 |
| Main risk | The table is part of the first view, so it cannot load later | The TV has to be finished first, and the pool is easy to miss | The two new things are both out of sight |

**What applies to all three**

- Today's space beyond the opening is 4.4 x 3.7 m. A 7 ft table with normal cues needs 5.2 x 4.2 m on its own, so the space has to grow whichever you choose. In B and C it grows sideways behind the brick wall, where the arrival view cannot see it.
- The opening fills only about 9% of the arrival picture on a laptop. It is a glimpse in every option, not a second scene.
- **On a phone the arrival view does not show the opening at all.** Phones need a zone menu whichever you choose.

**If you would rather keep the arrival view almost as you approved it, choose C.** I would not choose B first: it puts the heaviest new object in the first view and the pool where nobody sees it.

**Decision needed from you:** A, B or C.

| A | B | C |
|---|---|---|
| ![A, arrival](plans/massing-a-arrival.jpg) | ![B, arrival](plans/massing-b-arrival.jpg) | ![C, arrival](plans/massing-c-arrival.jpg) |
| ![A, from the opening](plans/massing-a-threshold.jpg) | ![B, from the opening](plans/massing-b-threshold.jpg) | ![C, from the opening](plans/massing-c-threshold.jpg) |

Top: the real arrival camera. Bottom: standing in the opening. These are quick 800 px renders with plain blocks for the new furniture, to judge space only. The corner is the real one, but these renders are darker than the site. The back-room lighting is a placeholder, so do not compare brightness between options.

---

## The options

All drawings are to the same scale, seen from above, with the arrival camera at the bottom.

### A. Pool ahead (recommended)

![Option A plan](plans/option-a.svg)

- The table stands end-on, straight through the opening. You can see all of its top from the chair.
- A 0.94 m route turns left behind the brick to the TV lounge, then along to the bar. It stays clear of the cue space, so nobody has to wait for a shot.
- The TV backs onto the brick wall. From the sofa you face it, with the opening off to one side.
- The right-hand wall continues the corner's own wall line.
- **Weak points.** The TV cannot be seen until you walk in. The bar is the longest walk of any view, 12.2 m. The table has only 4 mm to spare against the right wall, so it cannot move right or grow.

### B. TV lounge ahead

![Option B plan](plans/option-b.svg)

- The set faces the opening, so its glow draws you in. You can see 86% of the screen from the chair, past the floor lamp.
- The pool table is to the left behind the brick, and the bar to the right.
- **Weak points.** The TV is only 0.4% of the arrival picture, and the floor lamp's pole and shade stand right in front of it. Moving the TV about 0.5 m left would clear the lamp, but then it no longer lines up with the sofa. The room is long and low, 11.35 m by 4.3 m, and the most unlike a small bar. The lounge is a crossing point between the other two zones.

### C. Bar ahead

![Option C plan](plans/option-c.svg)

- The bar stays where today's sketch has it, but the counter comes 0.8 m closer so a person fits behind it.
- Pool is through a door to the left, the TV lounge through a door to the right. Each is a closed room, so each can be lit, baked and loaded alone. It is also the easiest to build in stages.
- **Weak points.** Neither pool nor TV can be seen on arrival or from the chair. It feels like three small rooms more than one bar. The pool room has no space outside the cue area, so there is nowhere to stand and watch.

## Clearances

| | Used | Source |
|---|---|---|
| Table | 7 ft: playing surface 1.98 x 0.99 m, outside 2.36 x 1.37 m, 0.81 m high | [Dimensions.com](https://www.dimensions.com/element/7-foot-billiards-pool-table); same surface at [PoolTables.com](https://www.pooltables.com/room-size) |
| Bed height | 0.76 m | [WPA](https://wpapool.com/wp-content/uploads/2024/01/RECOMMENDED-EQUIPMENT-SPECIFICATIONS.pdf): 0.743 to 0.787 m |
| Cue | 1.47 m (58 in) | [Brunswick](https://www.brunswickbilliards.com/blogs/buying-guides-inspiration/room-size-requirements): most cues |
| Back swing | 0.15 m (6 in) | [Dr. Dave](https://drdavepoolinfo.com/?p=2610) |
| **Clear space past the cushions** | **1.63 m in every direction** | Cue plus back swing |
| Pool lamp | Underside at 1.80 m, 1.04 m above the bed | WPA: at least 1.016 m if the light can be moved aside |
| Walking route | 0.90 m | Creative brief |

- **How this compares.** The shops ask for less. Brunswick's minimum for a 7 ft table is 4.88 x 3.96 m, and PoolTables.com says 5.03 x 4.04 m. The plans allow 5.23 x 4.24 m.
- **Not tournament standard.** WPA covers 8 and 9 ft tables, and wants 1.83 m from the outside of the rail to any obstacle. These plans give 1.44 m. That is fine for a bar.
- **An 8 ft table** needs 0.18 m more width and 0.36 m more length, so A would have to grow. I recommend 7 ft.
- **Short cues** would save space, but Dr. Dave notes that many people dislike them. There is no reason to accept that in a room we can draw larger.

[`plans/plan.py`](plans/plan.py) holds the three layouts, draws the plans and runs the checks. All 57 pass: cue space on every side and at the corners, route widths, routes staying out of the cue space, camera paths staying 0.25 m or more from every object, and each end view facing its subject. The first draft failed six of them, which is how several of the sizes and paths were set. Results: [`plans/checks.md`](plans/checks.md).

## What you can see

Share of the arrival picture, measured by tracing the plans from the real camera:

| | A | B | C |
|---|---|---|---|
| Everything beyond the opening, 16:10 laptop | 9.3% | 9.3% | 9.3% |
| The same, 16:9 | 11.9% | 11.9% | 11.9% |
| Pool table and lamp | 1.2% | 0 | 0 |
| TV and sofa | 0 | 1.1% | 0 |
| Bar and bottles | 0.5% | 0 | 3.2% |
| Any of it on a phone (390 x 844) | 0 | 0 | 0 |

From the chair, looking at the opening:

| | A | B | C |
|---|---|---|---|
| Pool table top | 100% | 0 | 0 |
| TV screen | 0 | 86% | 0 |

The chair hides a lot of the opening. These figures use the v0.2 chair, 1.08 m high. A lower new chair would show more of the table, and an ottoman must stay out of the route on its right.

## Walking there

Lengths from the arrival camera:

| To | A | B | C |
|---|---|---|---|
| Pool | 7.1 m | 8.8 m | 10.1 m |
| TV lounge | 10.7 m | 10.5 m | 11.5 m |
| Bar | 12.2 m | 10.0 m | 6.3 m |

Every path passes to the right of the chair and lamp and through the opening. Today's camera moves in a straight line for 1.7 s, which would go through the chair or the wall, so it has to follow several points instead. I suggest about 2.5 to 4 s, skippable. Reduced motion cuts straight to the end view.

## Cost

Only the 10.7 MB first view and the published file sizes are measured. The rest are estimates.

**Download**

- Brick, plaster, floor, timber and walnut textures are already loaded, so a larger room costs little. Today's sketched space is 0.16 MB in total.
- **A** adds the table to the first view. In the shared walnut and plain cloth it should be 0.4 to 1.0 MB with its lightmap. Balls, cue, controls and sounds can wait until someone walks over.
- **B** adds the TV and sofa. The two Poly Haven sets are 0.5 and 1.2 MB before compression at their smallest texture size, and a convincing leather sofa is probably as much again.
- **C** adds bar details only.

**Lighting**

- Each lightmap takes roughly 1.3 minutes for a final bake, from the v0.2 run of three in about 4 minutes.
- A and B are single open rooms. Moving a lamp in one zone means baking its neighbours again. C's closed rooms avoid that.
- Moving balls need one real light over the table. Every real light is calculated for every baked surface in view, so the frame rate must be measured. In A that light is on from the first view; in B and C it can wait.

## Risks

| Risk | Options | What to do |
|---|---|---|
| The table pushes the first view past 12 MB | A | Give the table a 1.0 MB limit now. If it misses, show a simpler table until someone walks over |
| The back room draws the eye from the records | A, B | Keep the pool lamp dimmer than the light on the sleeves. Ben judges from captures |
| Frame rate falls with a sixth real light | All, first in A | Measure before adding detail |
| Baked areas do not match where zones meet | A, B | Put each join under a beam or behind furniture, and bake each zone with its neighbours present |
| DJ booth and posters stand in the corner's zone | All | See below |

## DJ booth and posters

They have the same place in every option, so they do not affect your choice. Both use the empty strip at the front right, which the arrival view never shows, even when it turns right.

- The booth is 1.7 x 0.7 m. It leaves 0.8 m for a DJ behind it and more than 0.9 m for the route in front.
- The posters hang on the right wall, on the way to the opening.
- That strip belongs to the finished corner, and the contracts allow an object in only one zone. The integrator must either split off a new zone or bake the corner again.
- The artist story is the zine on the lounge table, so it needs no floor.

## If you choose A

1. The integrator replaces the sketched `beyond` space with the new room shell. Suggested zones: `beyond` (room, table and lamp), `lounge` (TV, sofa, story table) and `bar`.
2. The pool table is centred at x 2.375, y 5.785 in Blender, runtime `(2.375, 0, -5.785)`, long side running away from the opening.
3. The TV screen's centre is at x −2.01, y 2.795, facing away from the brick.
4. All positions are in [`plans/layout.json`](plans/layout.json), in Blender axes.

## What is not confirmed

- **Assumed:** the TV's size, from Poly Haven's [Television_01](https://polyhaven.com/a/Television_01) (0.60 x 0.47 x 0.46 m). The TV task may choose another.
- **Assumed:** sofa, counter, stool and booth sizes are ordinary furniture sizes, not from a source.
- **Simplified:** the chair is a solid cylinder in the checks. The real one hides slightly less.
- **Not tested:** any of this in the browser. No frame rate, download or final light has been measured for the new rooms.

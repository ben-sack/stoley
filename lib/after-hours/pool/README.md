# Pool free play

I recommend the local solver for the 16 balls. No new dependency. No sound or playback imports.

| Concern | Local solver | Rapier alternative |
| --- | --- | --- |
| Size | About 5.9 KB gzip for TypeScript's ES2020 CommonJS output of physics, drop, table and dimensions combined, before minification | Additional JS and WebAssembly for a general rigid body engine. No package installed or downloaded to measure it |
| Repeatability | Fixed ticks and substep choice, stable rack order and no random input. Tests compare full states and contacts on one JS runtime | Would still require fixed stepping, stable insertion order, build selection and replay tests |
| Spin | Solid sphere inertia, cloth slip, rolling resistance, side spin, tangential transfer on rails and balls | A planar disc has only one spin axis. Cloth slip and rolling would still require custom state or a constrained 3D simulation |
| Tunnelling | At the maximum launch energy, travel is below one third of a radius per substep. Iterated contact projection handles the tight rack. Grazing contacts and point jaws are approximations | Continuous collision detection is attractive for faster or more varied shapes, with additional tuning and CPU cost |
| Effort | Small contact model, explicitly tested for these exact dimensions and speeds | Less collision code, more lifecycle, loading and tuning work. Reconsider for airborne balls or moving obstacles |

This is an engineering comparison, with no Rapier benchmark. Friction, restitution, cue pitch and launch speeds are gameplay tuning. No jumps, massé, pocket shelf, draw control or rules. Spin affects collisions and the 3D ball orientations. Flat labels stay upright. Frame-rate tests cover 30, 60 and 120 Hz. No cross-engine bit identity is claimed.

## Integration

- Allocate one `PoolGame` per table. Keep it while changing views. Mount **one** driver, either `PoolScene` inside Canvas or `FlatPool` in a sized container, plus `PoolControls` in HTML. All take `game`. Pass the driver `active` from the room camera/view state and optionally `reduced` to override the system preference. For touch gestures set touch-action to none on the 3D interaction surface. The flat view imports no Three modules.
- The scene group is at floor level centred on the table, long axis Z. The scene supplies no lights. Pass the loaded nodes `pool_ball_0` through `pool_ball_15` in rack order (0 is white) and `pool_cue` (pivot at tip, +Z to butt). The shared dimensions file documents nose endpoints and pocket centres.
- `game.onContact(fn)` returns an unsubscribe function. Convert table-local positions to world coordinates in the parent. Contact types are cue, ball, cushion and pocket. Strength is 0..1. Ignore or coalesce quiet contacts for sound. No music state is read or written.
- The cue player is `game.player`. Attach it to the existing stats timeline slot only during pool review. Seek holds the cue and freezes play. It does not rewind ball physics. `game.frame` exposes the current cue node and grips including the ready position. Beat names are cue-back, cue-strike and cue-away. No hand layer is needed.
- Cue clearance uses the cushion profile and collar rise from task F. The shaft pivots around the contact line, and follow-through shortens near cloth or a rail. This does not model obstacles above the table or other balls behind the cue.
- A pocket contact sets `down` immediately for physics. While `ball.drop` exists, draw the ball at `sampleDrop(ball.drop, step)` without its contact shadow. After 200 ms the object ball stays hidden. Scratch replacement waits for all motion to finish. Keep this drawing step when replacing the plain meshes.
- Clean up host subscriptions and release the game reference on teardown. The driver removes its animation request, observers, media listener, document listener and subscriptions. Fiber owns the declarative meshes, geometries and materials. No extra renderer or audio context.
- Run the tests from the worktree root with Node 22.

```sh
out=$(mktemp -d)
node_modules/.bin/tsc --target es2020 --strict --module commonjs --resolveJsonModule --esModuleInterop --skipLibCheck --outDir "$out" lib/after-hours/pool/*.ts
node --test "$out"/pool/*.test.js
```

## Aiming and timing

Tap or drag on the cloth. Fine gives the entire Aim slider to ±3° around the current angle. It adjusts in 0.02° steps and recentres on release without moving the cue. Toggle it off for the full 360°. Power moves the cue back. Shoot is the only way to strike. Center resets the break angle. After the break, Hint tries up to eight short, relatively straight routes to pockets at the current power and spin. It leaves aim alone if none works.

Both views use `game.guide()`. Once per aim, `predict` plays a silent copy through the same fixed ticks. The white ring marks the cue ball's centre at first contact or rest. Dots sample its ensuing path for about 25 cm, stopping earlier at the next contact or rest. A close second collision can leave no space for dots. Gold shows up to 35 cm of the struck ball's direction and ends by the next contact, rest or pocket lip. Pocket predictions stay internal to Hint and the tests.

After the stroke, below 20 cm/s with no drops, the display clock gradually takes up to five solver steps per 1/600 s of playback. It always plays the first second after break impact and every pocket drop at normal speed. Contact order, momentum and final positions stay the same. One live region announces the shot result, including a scratch or a cleared table. Reduced motion uses the same result with no sounds.

Compared with 7f9d193, the 101 breaks below kept the same spread, contacts, pots and scratches. Time from impact to the next shot fell from 4.14 to 3.63 s on average (longest 4.89 to 4.35 s). Hint found a direct pot on 94 of 101 resulting tables.

`guide.test.ts` plays 12 shots each at 0°, 15°, 30° and 45°, with 35% power towards both side pockets. All 48 potted before and after. The old geometric white line missed the actual centre at contact by up to 4.05 mm and had no object line. All 48 new contact and pocket entry points matched the solver exactly on Studio. Mean time after impact fell from 2.69 to 2.17 s.

## Earlier break comparison

The old solver applied each pair's impulse immediately. In a tight triangle the first neighbour took most of the momentum before the second got a turn. On the straight shot, 125 ms after the cue struck, the fastest object ball was moving at 6.66 m/s and six were below 0.30 m/s. The new peak is 3.38 m/s, with three below 0.30 m/s.

To isolate contact order, I kept the exact ball positions from `9fd1f32` and changed only the order of the object balls in memory. Processing by ball number cut the average cluster count from 5.74 balls to 1.07. This also broke up the cluster on the perfectly straight shot. The same 101 shots with each of the following changes alone still left 4.49 to 5.90 balls clustered.

- Increase ball restitution from 0.95 to 0.99 or cushion restitution from 0.76 to 0.88.
- Reduce the sliding coefficient from 0.20 to 0.12 or the rolling coefficient from 0.018 to 0.009.
- Raise launch speed from 9 to 11 m/s.

`f779b1b` keeps the original speed, restitution and friction. Each pass computes impulses from the same incoming velocities, limits their combined energy per connected set of impacts, then applies them together. Sequential position correction still uses rack order. The triangle has a fixed 0.2 mm gap between neighbours. No random input is needed. Above 5 m/s, four substeps per tick reduce the penetration at impact. The apex stays on the foot spot. Use the runtime rack positions when loading F's ball nodes, since the back corners now sit 0.8 mm farther from the apex.

### Results

Both versions played the 101 breaks in `break.test.ts`, with full power, no spin and aim from −0.020 to +0.020 radians in 0.0004 radian steps. Times start at cue impact and include any pocket drop. The mean spread for each shot is the mean pairwise centre distance of the remaining object balls. Near-touching means a gap below 1 mm. A cluster consists of at least three balls connected by gaps below half a ball diameter. Counts include each qualifying object ball once. Rail contacts include the cue ball and repeated rebounds.

| Metric | Before | After |
| --- | ---: | ---: |
| Mean spread | 0.510 m | 0.792 m |
| Near-touching balls per break | 0.80 | 0.06 |
| Clustered balls per break | 5.74 | 0.33 |
| Rail contacts per break | 17.16 | 19.61 |
| Object balls pocketed per break | 0.43 | 1.38 |
| Breaks pocketing one or two | 36/101 | 68/101 |
| Scratches | 6/101 | 13/101 |
| Mean settle time | 3.92 s | 4.14 s |
| Longest settle time | 4.62 s | 4.89 s |

The straight break now pockets two balls with 24 rail contacts and no scratch. All 101 shots reached all four sides. Scratches were more frequent over this sweep. These figures describe the tested inputs and are not predictions for all players.

A separate check compared 90 two-ball shots at 10–35% power with five aim angles and three spin settings. Contact events, final states and tick counts matched exactly.

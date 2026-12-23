# Pool free play

I recommend the local solver for the 16 balls. No new dependency. No sound or playback imports.

| Concern | Local solver | Rapier alternative |
| --- | --- | --- |
| Size | About 4 KB gzip for TypeScript's ES2020 CommonJS output of physics, table and dimensions combined, before minification | Additional JS and WebAssembly for a general rigid body engine. No package installed or downloaded to measure it |
| Repeatability | Fixed ticks and substep choice, stable rack order and no random input. Tests compare full states and contacts on one JS runtime | Would still require fixed stepping, stable insertion order, build selection and replay tests |
| Spin | Solid sphere inertia, cloth slip, rolling resistance, side spin, tangential transfer on rails and balls | A planar disc has only one spin axis. Cloth slip and rolling would still require custom state or a constrained 3D simulation |
| Tunnelling | At the maximum launch energy, travel is below one third of a radius per substep. Iterated contact projection handles the tight rack. Grazing contacts and point jaws are approximations | Continuous collision detection is attractive for faster or more varied shapes, with additional tuning and CPU cost |
| Effort | Small contact model, explicitly tested for these exact dimensions and speeds | Less collision code, more lifecycle, loading and tuning work. Reconsider for airborne balls or moving obstacles |

This is an engineering comparison, with no Rapier benchmark. Friction, restitution, cue pitch and launch speeds are gameplay tuning. No jumps, massé, pocket shelf, draw control or rules. Spin affects collisions and the 3D ball orientations. Flat labels stay upright. Frame-rate tests cover 30, 60 and 120 Hz. No cross-engine bit identity is claimed.

## Integration

- Allocate one `PoolGame` per table. Keep it while changing views. Mount **one** driver, either `PoolScene` inside Canvas or `FlatPool` in a sized container, plus `PoolControls` in HTML. All take `game`. Pass the driver `active` from the room camera/view state and optionally `reduced` to override the system preference. For touch gestures set touch-action to none on the 3D interaction surface. The flat view imports no Three modules.
- The scene group is at floor level centred on the table, long axis Z. Transform its parent into the chosen room. Pass `plainTable` only for review with host lighting. The scene supplies no lights. Replace the preview ball and stick meshes with F's art at integration. Use `pool_ball_0` through `pool_ball_15` (0 is white) and `pool_cue` (pivot at tip, +Z to butt). The shared dimensions file documents nose endpoints and pocket centres.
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

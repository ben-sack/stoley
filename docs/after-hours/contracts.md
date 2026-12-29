# After Hours contracts

What parallel workers may rely on. Only the integrator edits this file; ask for a change instead of working around it. Types: `lib/after-hours/zones/types.ts`, `timeline.ts`, `sound.ts`.

## Axes and units

- Metres, kilograms, seconds, radians. Degrees only in authored camera `fov`.
- Blender is Z-up, and +Y points away from the arrival camera. The runtime is Y-up: `(x, y, z)` becomes `(x, z, -y)`.
- An object's front faces Blender −Y, which is runtime +Z.
- Rotation about Blender Z by `a` is rotation about runtime Y by `a`. Rest angles are what the model exports; the runtime adds to them.
- Origin: floor level, near the middle of the listening corner. The rug is centred at runtime `(0.05, 0, -0.12)`.

## Zones and boundaries

| Zone | Runtime x | Runtime z | Contents |
|---|---|---|---|
| `corner` | −2.40 to 4.50 | 4.00 to −2.30 | Listening corner, with its front wall behind the arrival camera. Required, first view |
| `entrance` | −1.46 to 1.14 | 4.15 to 3.36 | Door, mat, coats and wall light in the front wall. Optional, first view, at most 250 KB. Its lamp is baked only and lights the corner |
| `cornerwalls` | −2.40 to 4.50 | 4.00 to 1.30 | What stands and hangs along the front wall and the left wall, behind the arrival camera. On demand, second in `QUEUE`, right behind `bar`; if it arrives in sight it fades in. No moving nodes. Its two lamps are baked only, without bounce, and faded by direction so that nothing of them reaches the arrival view; their light on plaster and floor is in `corner` |
| `beyond` | −3.20 to 4.50 | −2.30 to −8.90 | The back room of floor plan A: shell, beams, lounge pendant, pool table and lamp, coarse balls. Optional, first view |
| `shelf` | inside `beyond` | | The bottles over the posters: all the arrival camera sees of the bar. Optional, first view |
| `bar` | inside `beyond` | | Counter, back bar, stools, pendants. Optional, fetched right after the first view (`next`), before every other on-demand zone. If it arrives in sight it fades in. Plan x −1.24 to −0.90, y 7.22 to 7.48 on the counter stays free for the booking cards |
| `posters` | inside `beyond` | | Nine posters on the far and right walls, with two small lamps whose light is only baked. Optional, first view. Group `posters`, no moving nodes |
| `wall` | inside `beyond` | | The lounge's left plaster wall: frames, loose prints, the shelf by the television, a crate and a pile of records. On demand, after `bar`; if it arrives in sight it fades in. Its three small lamps are baked only and light `beyond` and `lounge` |
| `games` | inside `beyond` | | The wall by the bar: cues, chalkboard, ledge, Stoley's name in neon, papers. On the floor a flat rug, crates and a flight case. On demand, no moving nodes. The neon's light on the plaster is in `beyond` |
| `tvcorner` | inside `beyond` | | Two rugs before the sofa, and the things on the brick behind the television, with two flyers and a string of bulbs. On demand, no moving nodes. Its lamps are only baked, and they light `beyond` and `lounge` |
| `lounge` | inside `beyond` | | Television and stand. On demand |
| `pool` | inside `beyond` | | Sixteen balls and the cue. On demand, nothing baked |

Ceiling height is 2.80. The back wall's face is at z −2.00 and it stops at x 1.32; the opening runs from there to the right wall, under a header (x 1.30 to 2.80) whose underside is at 2.38.

The zones meet at z = −2.30 (`ZONE_Y` in `scene/kit.py`), where the floor boards already had a joint. The ceiling and right wall cross that line, so each zone builds its own side of them with `room_shell.through()`. One exception: the far face of the brick wall, at z −2.22, belongs to `beyond`, because only the back room shows it.

`bar`, `lounge` and `pool` hold furniture only. They stand in `beyond`'s shell, so there is no surface to match between them. `beyond` is baked with them present and carries their shadows.

**The sofa** (zone `lounge`) stands at runtime x −2.95 to −0.95, z −4.73 to −5.67. There is no story table: it would block the view of the television.

**A new piece:** give its solids to `AWAITED` in `plan.py` (they count as soon as its module exists) and run it, so that the walkable map has it. Then add the zone as below, and bake it and the zones its light or shadow reaches.

The opening for the entrance is x 0.05 to 1.05, 2.13 high, in the wall face at runtime z 4.00 (`DOOR` in `room_shell.py`). The skirting leaves x −0.04 to 1.14 free.

Modules built at the origin are placed by `PLACE` in `scene/zones.py`: the pool table at runtime `(2.375, 0, −5.785)`, the television stand at `(−2.088, 0, −2.535)` turned 180°. `POOL_TABLE` and `TV_STAND` in `scene-manifest.ts` repeat them; change both together.

An object belongs to one zone. It must not stick out into another, because each zone is baked, loaded and removed on its own.

## Node names and pivots

Static objects are joined into `static_<group>`. The group picks the lightmap: `shell`, `hifi` and `props` in `corner`, and `beyond` in `beyond`. The new zones add `pool` (in `beyond`), `rugwall` (in `tvcorner`), `cornerwalls`, `games`, `bar`, `shelf`, `posters`, `wall` and `tv` (in `lounge`). Group names are unique within a zone, and none may be the start of another.

Keep thin layers at least 0.4 mm apart (stickers, papers): publishing rounds positions to 1/16384 of a zone's longest side, 0.36 mm in the back room.

After adding a lamp, check that no lightmap is cut off: a surface brighter than its `white` in `zones.py` loses its colour. Raise `white`, or, where a lamp stands right at a wall, list the group in `hue`, for all of it or past a runtime z: then only the brightness is cut. Neon is listed in `pureGlow` in `registry.ts`. Its red is `NEON` in `materials.ts`; the emissive picture only says where the tubes are.

Moving parts keep a named node whose origin is the pivot. World positions, runtime axes:

| Node | Parent | Pivot | Moves |
|---|---|---|---|
| `tt_platter` | `turntable` | −0.655, 0.820, −1.700 | turns about Y; clockwise from above is negative |
| `tt_record` | `tt_platter` | −0.655, 0.846, −1.700 | underside of the record; turns with the platter |
| `tt_tonearm` | `turntable` | −0.440, 0.868, −1.785 | order `YXZ`; Y swings, X lifts. Angles in `TONEARM` |
| `vu_needle_0`, `vu_needle_1` | `amplifier` | −0.073 / 0.023, 0.809, −1.563 | turn about Z |
| `record_<item id>` | `tt_record` | see `records.py` | one disc per release and test pressing, with child `label_<item id>` |
| `tumbler` | none | 0.914, 0.570, −1.058 | no. It is a node only so that real lights and reflections reach the glass |
| `candle` | none | −0.505, 0.380, 0.135 | no |
| `candle_flame` | `candle` | −0.505, 0.446, 0.135 | slight flicker in the overview; the pivot is the foot of the flame |
| `pool_ball_0` to `pool_ball_15` | none | ball centres; 0 is white | placed every frame from `PoolGame`, which starts from `rack()` |
| `pool_cue` | none | the tip; butt along +Z | placed by the cue timeline |
| `pool_balls_far` | none | table centre | hidden once `pool` is loaded |
| `tv_knob_power`, `tv_knob_channel`, `tv_knob_volume` | `tv` | dial centres | turn about their own Z |
| `tv_screen` | `tv` | a mesh, not an empty | shown while the tube is warm |
| `sleeve_<release id>` | none | −0.500 + (i − 2) × 0.345, 1.212, −1.937 | bottom edge of the sleeve, leaning back 8° |

Children of a sleeve are `card_<id>` and `cover_<id>`. A module lists its moving parts in `PIVOTS`. The runtime lists the nodes it needs in the zone's `nodes`, so a missing one fails the load rather than an animation.

Record geometry: 0.3016 across, 0.0021 thick at the label, spindle hole radius 0.0036. The platter surface is 0.0263 above its pivot. A sleeve is 0.315 square.

## Blender modules

`art/after-hours/scene/modules/<name>.py`, one owner each.

| Name | Meaning |
|---|---|
| `build()` | Required. Builds everything the module owns, at its final place, including its lights |
| `GROUP` | Required. Lightmap group, or a dict from top-level object name to group. In these dicts a key ending in `_` is a prefix and `''` matches the rest |
| `PIVOTS` | Names of nodes that stay separate at runtime, usually because they move. An empty, or a mesh that is also in `SEPARATE` (`tv_screen`) |
| `SEPARATE` | Pivot prefixes whose child meshes stay separate instead of being joined |
| `KEEP` | Object name to the one visible direction, or a test on the face normal. Other faces are deleted before the bake |
| `BOUNCE_ONLY` | Objects that reflect light in the bake but are not exported |
| `HIDE_IN_BAKE` | Pivots whose parts must not leave a baked shadow |
| `before_export()` | Last change before the GLB is written |
| `PREVIEW` | `hide` prefixes and `angle` for the neutral preview |

- **Materials.** Use `mat()`. Put a material in `scene/materials.py` only if several modules use it; the integrator owns that file. Material names are global, and the first definition of a name wins.
- **Random numbers.** Use `rng` inside `with stream('<your name>'):`. `build()` already runs inside a stream named after the module. Numbered streams reproduce v0.2; leave them on approved objects and do not use them for new work.
- **Scanned textures** (`mat(tex=...)`, from `AH_ASSETS/tex`) are published once in `public/after-hours/textures/shared/` and used by every zone. Other textures are embedded in the zone's GLB.

## Runtime zones

`ZoneManager` in `components/after-hours/zones/loader.ts` implements `ZoneStore`.

| Call | Does |
|---|---|
| `load(id)` | Loads the model, lightmaps and textures. Repeat calls are ignored while loading or ready, and try again after an error. Never rejects |
| `get()`, `subscribe(fn)` | State per zone: absent (idle), `loading`, `ready` with the zone, or `error` |
| `dispose(id)` | Frees everything the zone brought. Shared textures go when their last zone does. A load still under way is dropped when it arrives |
| `fail(id, error)` | Same, but leaves the zone in `error` |

- `data-ready` is set when every `first-view` zone has settled and the reflections are in. Nothing appears later than that. A failed optional zone is left out for the rest of the visit. One that stalls after the required zones are in counts as failed.
- A `required` zone that fails sends the visitor to the simple view. So does one that stalls. A download counts as dead when it had begun and nothing more of it came for 20 s, when nothing at all came for 20 s, or when it never began within 60 s while others were arriving (`zones/stalls.ts`). Any other failure, in loading or in its component, removes that zone and those that stand in it (`within`).
- An on-demand zone loads when one of its `loadOn` views opens. It must be hidden from every view that can be open before it is ready, or its `View` must fade it in. If a view cannot do without a zone, name it in `NEEDS` in `registry.ts`: the camera then waits in the opening until the zone is ready or has failed. One that stalls for 20 s counts as failed.
- If `lounge` or `pool` fails, the page shows the flat television or the flat table in its place.
- A zone's `View` gets `ZoneViewProps`, draws `zone.root`, and moves only its own nodes. It must free anything it creates itself.
- Lights in a zone's JSON are information. Only `corner/LightRig.tsx` makes real ones. Each real light affects every baked surface in the room and adds to every shader, so a new one is the integrator's decision. There are six: five in the corner and one over the pool table, whose cone ends at the table. All exist from the start, because a light that came later would rebuild every shader.
- A `View` also gets `loaded` (the zones drawn in the same render), `sound`, and the visit's one `tv` and one `pool`.
- With `?stats=1`, `window.__afterHoursZones` offers `load`, `dispose`, `states` and `memory` for tests, `__afterHoursCamera()` the camera's position and `__afterHoursPoint(node)` where a node is on the page.

### Views and camera

| View | Reached from | Way |
|---|---|---|
| `overview`, `cabinet`, `deck` | each other | straight, 1.7 s, as approved |
| `pool`, `lounge` | anywhere | the routes in `lib/after-hours/walk.ts`, 2.5 to 4 s |

- `walk.ts` is pure. `walk.test.ts` flies every route, and every change of mind on the way, at wide and phone size, and fails if the camera comes within 0.25 m of a wall or a piece of furniture. Add new furniture to its list. From the records the way passes over the low table, never less than 0.8 m above the candle.
- The television's view is in front of the sofa, at the height of somebody sitting. Keep the floor between the sofa and the television free.
- A walk can be skipped. Reduced motion cuts. Controls for the table and the television appear on arrival. Focus that the press left nowhere goes to Skip walk, then to those controls.
- The corner's lamps cast no shadows at runtime. Zones behind the brick set `behindWall`, which lets those lamps in only through the opening.
- `across` in `VIEWS` is the narrowest a phone may show, in degrees. The vertical `fov` opens up to keep it.
- The bar is not a destination until it is modelled properly.

### Adding a zone

1. Write its module or modules in `scene/modules/`.
2. Add it to `ZONES` in `scene/zones.py`, with the zones it needs light from as `context`. If its light reaches them, they need a new bake too.
3. Bake and publish it (below). That writes `public/after-hours/zones/<id>/` and `lib/after-hours/zones/<id>.json`.
4. Add the id to `ZoneId` and an entry to `components/after-hours/zones/registry.ts`. An interactive zone also names its `View`.

Two lightmap traps:

- `white` in `zones.py` fixes the brightest value a lightmap can hold. Without it the value depends on what else is in the group, so adding an object changes the highlights on its neighbours.
- A face about one texel wide in the lightmap has hardly any light of its own. If a thin, bright edge goes dark, give the zone more pixels (`lightmap`).

Every lightmap is denoised after the bake (`scene/denoise.py`), because Cycles' own switch does nothing for bakes. Tested on the corner's three whole atlases at 512 px and 96 samples against 1024 samples: less error than the old median filter in every group, near the edges of islands as well as inside them, and brightness within about 1%.

Budget: 6 MB for each further zone, counting shared textures it is the first to use. The first view stays at or under 12 MB. It stood at 10.84 MB on 2026-12-23 with trial lightmaps. Of what is left, `entrance` may use 250 KB; the clutter zones `cornerwalls`, `wall`, `games` and `tvcorner` get nothing in the first view. They load after it: `bar` first, then `cornerwalls`, which is behind whoever has just arrived, then `wall` and `games`, then `tvcorner`, then the rest. That order is `QUEUE` in `registry.ts`, and holds when walking freely; the rest joins after 2.5 s at the latest, because it opens the back room. The fixed views fetch `bar`, and the others when they are opened.

## Commands

Run from the worktree root. `B` is `/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python`.

| Task | Command |
|---|---|
| One module, neutral light, 800 px, 20 samples | `$B art/after-hours/preview.py -- lamps out.png [--only floor_lamp] [--angle 30,20] [--own-lights]` |
| The room from a site camera | `$B art/after-hours/build_scene.py -- preview arrival,cabinet a.png,b.png 20 800` |
| Trial bake | `$B art/after-hours/bake_export.py -- corner 128 2`. Zones: `corner`, `beyond`, `bar`, `shelf`, `posters`, `lounge`, `pool` |
| Final bake (integrator) | `$B art/after-hours/bake_export.py -- corner 1024 96 build/full`, then the same for `posters`, `beyond`, `bar`, `lounge` and `pool`. A lamp moved in one means baking them all, except `pool` |
| Publish a bake | `art/after-hours/postprocess.sh corner build/full` |
| Servers | `npm run dev -- -p 3111`, `npm run build`, `npm start -- -p 3111` |
| Checks | `node art/after-hours/smoke.mjs 3111`, and the same for `zones.mjs` and `perf.mjs` |
| Unit tests | `art/after-hours/unit.sh`, or with a test's name |
| Frame times on a walk through the whole room | `node art/after-hours/perf-free.mjs 3111` |
| Loudest possible mix | `node art/after-hours/limiter.mjs`. Rendered offline, nothing is heard |
| Captures | `node art/after-hours/shoot.mjs 3111 <out dir> 'overview=@1440x900' 'cabinet=view=cabinet@1440x900'` |
| Anything else that uses the GPU | `python3 art/after-hours/gpu_lock.py --label "why" -- <command>` |
| Who has the GPU | `python3 art/after-hours/gpu_lock.py --status` |

- `PORT` works in place of the port argument. The checks have no default port, so they cannot test another worktree by mistake. Port 3000 is Ben's.
- A production build and a dev server in one worktree share `.next`. Do not run both.
- `AH_ASSETS` is the shared source folder, default `~/Projects/stoley-assets`. Its files are read by every worktree: add to it, and never change a file that is there. Python with Pillow and numpy is `$AH_ASSETS/venv/bin/python`.
- Baking, Cycles previews and `perf.mjs` take the GPU lock themselves and wait their turn. `shoot`, `smoke` and `zones` do not, so check `--status` first: they would spoil a frame-rate run.
- Never commit `cache/` or `build/`.

## Asset manifest

`docs/after-hours/asset-manifest.csv`, one row per asset. The row comes before the asset enters the scene. Workers send rows to the integrator, who adds them.

| Field | Content |
|---|---|
| `asset_id` | Stable, lower case, hyphens |
| `priority` | `P0` needed for the zone to make sense, `P1` improves it |
| `node_or_path` | Runtime node, material, or public path |
| `origin` | Authored in Blender, licensed model, scanned PBR, photograph, synthesised, or repository artwork |
| `source_url` | The asset's own page. Blank for own work |
| `creator` | As credited there |
| `license_or_permission` | As stated on that page, read there and not in a search result. For Stoley's material, who approved it |
| `source_file` | Module, or path under `AH_ASSETS` written `AH_ASSETS/...` |
| `dimensions_m` | Real size, and any scale applied |
| `movable_parts` | Pivot nodes, or `none` |
| `quality_status` | `hero`, `baseline`, `PLACEHOLDER` or `BLOCKER`, then known flaws |

## Who owns what in wave 1

A file has one owner. A new file belongs to the task whose row covers its folder.

| Task | Owns |
|---|---|
| A chair | `scene/modules/lounge_chair.py` |
| B hands | `art/after-hours/hands/`. Out of this round |
| C ritual | `scene/modules/records.py`, `components/after-hours/corner/RecordRitual.tsx` and `Turntable.tsx`, `lib/after-hours/ritual/` |
| D TV model | `scene/modules/tv.py` |
| E TV behaviour | `components/after-hours/tv/`, `lib/after-hours/tv/` |
| F pool model | `scene/modules/pool.py`, `lib/after-hours/pool/dimensions.json` |
| G pool play | `components/after-hours/pool/`, `lib/after-hours/pool/` except `dimensions.json` |
| H plan | `docs/after-hours/roadmap.md`, `floor-plan.md` |
| I flaws | `scene/modules/lamps.py`, `props.py`, `turntable.py` |
| J effects | `public/after-hours/audio/sfx/`, `art/after-hours/make_sfx.py` |
| Integrator | Everything else: `scene/kit.py`, `materials.py`, `zones.py`, `cameras.py`, `room_shell.py`, `beyond.py`, `cabinet.py`, `speakers.py`; the bake and test scripts; `components/after-hours/zones/`, `ListeningCorner.tsx`, `LightRig.tsx`, `Meters.tsx`, `Target.tsx`, `Scene.tsx`, `Experience.tsx`, `CameraRig.tsx`, `Controls.tsx`; `playback.ts`, `sound.ts`, `timeline.ts`, `scene-manifest.ts`; everything in `public/after-hours/` except `sfx/`; `package.json`; these contracts |

- I owns the turntable's shape and C its behaviour. I must keep the pivots, `TONEARM` geometry and platter height above. If one has to change, tell C and the integrator.
- `pool/dimensions.json` holds the ball, pocket, cushion and table measurements once, in metres. Python and TypeScript both read it.
- D and F can use `preview.py` as soon as their module file exists. They need no entry in `zones.py` until integration.

## Free walking (`?move=free`, prototype)

Visitors get this at `/room`, without a flag. `/after-hours/lab` is for tests and has the fixed views; with `?move=free` it leads to `/room`.

Walking and looking through somebody's eyes. Without the switch nothing changes. Decided by Ben on 2026-12-23; it replaces the brief's "no free roaming".

| File | Holds |
|---|---|
| `lib/after-hours/free/config.ts` | Every number of how it feels: pace, lens, look speed, scroll thresholds |
| `lib/after-hours/free/room.json` | The one walkable map, written by `docs/after-hours/plans/plan.py`. Never edit it by hand |
| `lib/after-hours/free/map.ts` | Collision, sliding, ways round things |
| `lib/after-hours/free/things.ts` | What can be used, as data |
| `lib/after-hours/free/walker.ts` | The person. Pure: inputs in, `step(dt)`, `pose()` out |
| `components/after-hours/FreeRig.tsx` | Mouse, touch, wheel, keys, camera, label |

- **New furniture** goes into `as_built()` in `plan.py`, then run it. `free.test.ts` walks round everything.
- **A new thing to use** is one entry in `THINGS`: an id, a label, boxes to point at, where to stand, what opens. The comment on `Thing` shows a book. A new sort of panel is a new kind of `Opens`.
- **Hooks** (`FreeHooks`): `onFocusPoster(id | null)` opens and closes `PosterPanel`, `onTurntablePov(active)` with `TURNTABLE_POV` for hands, `onOpen(opens | null)` for anything. They are connected in `Experience.tsx`.
- While something is in use, `view` is that thing's view, so its controls, sounds and tests work as with the fixed views. Otherwise `view` is `overview` and `free` is true.
- The way in needs no click: `Loader.tsx` stays until the whole room has been drawn once (at most 6 s after the first view), then the visitor is walked up to the records. `?stay` leaves them standing at the arrival view, for tests. On glass a tap on the floor walks nowhere.
- **Books** (`lib/after-hours/books/`, `components/after-hours/books/`): the two on the low table are things like any other and open a reader over the room, which exists only while its book is in use. Photos are fetched with their spread. The simple view lists both.
- `walker.setZones()` hears which zones failed: their furniture no longer blocks the way or the view, and their things cannot be used. The list from zone to solids is `furniture` in `things.ts`; it follows `plan.py`, so a new zone with solids needs a line there.
- If `beyond` fails, `walker.shutGate()` keeps the opening closed for the rest of the visit. Its things cannot be pointed at, and their buttons open the flat versions where the visitor stands.
- Something clicked returns you to where you stood. Something reached with a button lets you go one step back from it.
- **Poster panels:** words and pictures are in `lib/after-hours/posters/content.ts`. The panel shows exactly as long as its poster is in use: the cross, Escape, Back and scrolling out are all `walker.leave()`. The lens shifts, so the poster stays square in the space the panel leaves free (`beside()` in `things.ts`; its sizes repeat those of `posters.module.css`). The simple view has the same content in `PosterList`.
- Before launch: `npm run check:launch` fails while a date or credit is still to come.
- **Looking is dragging,** with the mouse and with a finger (Ben, 2026-12-23; following the mouse made Ben dizzy). Dragging right turns right, dragging up looks up. The mouse alone never moves the view, not even slightly while something is in use.
- One scroll gesture, with its momentum, does one thing. Over a panel, list or slider the wheel belongs to that.
- All zones load right after the first view. Until they have, nobody can get to where the television could be seen (`GATE`).
- With `?stats=1`: `__afterHoursFree` is the walker and `__afterHoursSpot(id or [x, z])` where something is on the page.

## Baking a single zone, on any machine

Nothing else has to be baked first: the zones in its `context` are built from their modules and only light it.

1. **Needs:** the same commit; Blender 5.3.1 (a Mac, or Studio, see below); Node 22 with `npm ci` done; an `AH_ASSETS` folder with everything the zone and its context read, plus its `venv` with Pillow and numpy. If it is not at `~/Projects/stoley-assets`, set `AH_ASSETS` for both commands.
2. **Bake,** from the worktree root. Trial 512 px, final 1024 px, both 96 samples. The build folder is taken from `art/after-hours/`:

```
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python art/after-hours/bake_export.py -- lounge 512 96 build/trial
```

3. **Publish:** `art/after-hours/postprocess.sh lounge build/trial`. If the bake failed, do not run it: an older bake in that folder would be published.
4. **Bring back** `public/after-hours/zones/<id>/`, `lib/after-hours/zones/<id>.json` and any new file in `public/after-hours/textures/shared/`. The model, its lightmaps and the JSON belong together: never mix two bakes. `build/` stays where it is.
5. **Then bake the zones it lights or shades,** if a lamp or a shape changed: those with this zone in their `context` in `scene/zones.py`. After a change of material only, the zone itself is enough, unless it is large and close enough to colour its surroundings.

**On Studio** (Windows, RTX 4080) step 2 goes through a wrapper that swaps Metal for OptiX and takes Studio's own GPU lock. The checkout stays as it is:

```
python ~/Projects/stoley-tools/ah-blender.py art/after-hours/bake_export.py -- lounge 512 96 build/trial
```

The wrapper replaces two exact pieces of `gpu()` in `scene/kit.py` and stops with an error if they have changed, so tell the orchestrator before touching those lines. `postprocess.sh` is a bash script and looks for `venv/bin/python`; set `PY` if Python is elsewhere, or bring `art/after-hours/build/<folder>/<id>/` to the Mac and publish there.

The GPU lock is one per machine. Two machines may bake different zones at once, from the same commit. **The final bake stays on the Mac.** It is the integrator's, on the orchestrator's word.

## Interaction timeline

Used by the record ritual, the TV and the pool cue. Types in `lib/after-hours/timeline.ts`.

**Beats.** A timeline is a list of named beats, each with `start` and `duration` in seconds. Beats may overlap. Names are part of the contract: hands, sounds and captures refer to them. For the ritual, in order: `sleeve-out`, `record-out`, `old-record-off`, `old-record-home`, `record-down`, `sleeve-home`. Aim for 3 to 4 seconds in total.

**`at(time)`** returns the whole state of the interaction at that time: which beats are active, where each node is, and the grips. It is pure. It reads no clock, no earlier frame and no random number, so calls can come in any order. It clamps to `0..duration`. `at(duration)` is exactly the resting state for the goal.

**Building.** A timeline is built by a pure function from a starting frame and a goal. The starting frame can be the middle of another timeline.

**Player.** One per interaction, and the only part with a clock. It writes `frame.nodes` to the scene.

| Call | Behaviour |
|---|---|
| `seek(t)` | Shows `at(t)` and holds. Fires no sounds. With `?stats=1` it is on `window.__afterHoursTimeline` for captures |
| `skip()` | Shows `at(duration)` now. Fires no further sounds |
| `interrupt(goal)` | Builds a new timeline from the current frame. Nothing jumps, the latest goal wins, and nothing queues. Interrupting towards the current goal does nothing |
| Leaving the view | The interaction finishes on its own; leaving the 3D room skips it |
| Reduced motion | `play` and `interrupt` go straight to the end state, with at most a 150 ms fade. No grips |

**State of the music.** Choosing a record never starts sound. `playback.select()` runs at once, so the interface and the audio never wait for the animation. The arm goes to the groove only when the audio element reports `playing`, and not before `record-down` has ended (in first person it is the other way round, see below). If Play is pressed earlier, the timeline skips to its end. A release without approved audio gets the whole ritual, and the arm stays at rest.

**The change in first person** (Ben, 2026-12-23). With `?move=free`, a record chosen at the records or at the turntable is changed by the visitor's own two hands. Without `?move=free` the ritual above plays, as always.

- `ritual/pov/player.ts` is the only clock. `PACE` there is the one number for how fast it plays: 1 is the approved 12 s, needle included.
- The movement is data and pure functions in `art/after-hours/hands/pov/` (`change.mjs`, the `*-pov.json` tracks), shared by the site and the tools that make it. The site fetches it, and the hands (`public/after-hours/hands/`, 277 KB), when somebody comes to the records or the turntable.
- On a narrow screen (`NARROW` in `Controls.tsx`) the controls fold to one line meanwhile: title, Skip change, Mute. They stay in the page, and focus goes to Skip and back.
- **Beats** are called `pov-` and the step's name: `pov-tonearm-off`, `pov-old-record-off`, `pov-sleeve-and-record-out`, `pov-record-down`, `pov-sleeve-home`, `pov-tonearm-on`. Sounds are in `ritual/pov/sounds.ts`.
- The ritual's player already stands at the end when a change begins, and the change is shown over it. So whatever ends one early shows the resting state: Skip, Escape, Back, walking off, the simple view, less motion. Another record ends the change first; if nothing but the needle has been touched, the old record simply stays the old record.
- **The needle comes first.** Here Play waits (`playback.beforeSound`) until the needle is on the record, then the music starts, and the platter turns when the audio element says so. Going on after a pause lowers the lifted needle first, without a hand.
- The skin's shader is drawn once, under the floor, while the room loads. Built later it would stop the room for a second. It comes only with `?move=free`.
- With `?stats=1`: `__afterHoursChange` is the player, `__afterHoursNodes(names)` reads the scene.

The ritual's own timelines still publish grips, which nothing draws.

**Grips.** Each beat publishes at most one target per hand:

- `hand`: `left` or `right`.
- `pose`: a name from `PoseName`.
- `node`: the object held. `position` and `rotation` (quaternion, x y z w) are in its local space, runtime axes, so the hand follows the object.
- The point is the middle of the grip, between the pads of thumb and fingers. With an identity rotation the fingers point along −Z and the back of the hand faces +Y.

A hand layer reads `grips` and moves hands to them, including the reach before a beat and the release after it. It may use the beats to look ahead. **Objects never depend on hands**, in the first-person change either: no timeline, player or object may check whether hands exist, wait for them or be parented to them. With the hand layer removed, every frame's `nodes` are the same.

## Sound

`lib/after-hours/playback.ts` is the only code that creates an audio element, an `AudioContext` or a connection to the speakers. TV and effects go through it. `soundOwner()` gives them the interface in `lib/after-hours/sound.ts`.

```
record <audio> ─┐
                ├─ programme gain (room distance) ── analyser (VU meters) ──┐
TV <video> ─────┘                                                                          ├─ limiter ── output
effects ───────── effects gain (own mute) ───────────────────────────────────┘
```

**Programme.** The record and the TV are one programme: only one sounds at a time.
- Starting one pauses the other. The one that was paused stays paused until the visitor presses Play.
- `playing` is only ever set by the element's own events, for the TV as for the record.
- The TV may show a picture without sound at any time. Its `<video>` is created `muted` and the TV component never unmutes it; the owner does, inside a user gesture.
- Turning the TV off, changing channel to static, or losing the TV zone pauses it through the owner. The TV zone calls the function `attach` returned when it is removed.
- The existing Mute covers the whole programme. The TV's volume knob is a separate gain in front of it.

**Clips on the television.** Fields in `channels.ts`: `src`, `title`, `clearance`, and optionally `poster` (local JPG) and `silent: true`.
- A clip with sound follows the rules above and starts only with Play.
- A silent clip never calls `sound.tv`, so the record plays on and the programme does not change. It loads when it is chosen and somebody is looking, starts once by itself, muted and looping, and rests while the set is off, the tab is hidden or the visitor is elsewhere. The controls say Silent instead of offering volume, and offer Play only when the clip is paused or could not start by itself, never while it loads.
- The poster is on the screen until the first frame, if the file fails, if the browser refuses to start the clip, and with reduced motion until Play is pressed. A missing file shows as Unavailable.
- The set comes on with the first clip. Test pattern and static are the last channels.
- Real clips carry no placeholder label. With `?stats=1`, `window.__afterHoursStations` lets a test add a stand-in.

**Effects.**
- Short files in `public/after-hours/audio/sfx/<id>.m4a`, decoded once and played as buffers.
- Their own gain and their own mute. Muting the music does not mute effects, and the reverse.
- They bypass the analyser, so the meters show only music.
- They never create or resume the `AudioContext`. They are silent until the visitor asks for sound: the first Play, TV power-on or Shoot (Ben, 2026-12-23). `SoundOwner.unlock()` is for those last two. It starts no record and no clip. Aiming, the sliders and Rack again do not count. Effects off still silences a shot.
- Their gains are in `ritual/sounds.ts`, `pool/sounds.ts`, `Turntable.tsx` and `playback.ts`. Seek, skip and reduced motion are silent.
- Their files load after that first gesture, not with the room. The pool's nine are fetched when its controls appear (`prepare`), because the cue strikes 0.42 s after Shoot.
- A missing or failed effect is silent and never blocks an animation.
- Run-in crackle is an effect. It ends when the music's `playing` event arrives.

**Limiter** (`limiter.ts`). Everything below −1 dB passes unchanged, 6 ms later. Nothing leaves above 0.99 of full scale, whatever goes in.

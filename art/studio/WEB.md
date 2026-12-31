# The room on the web

What the page loads is in `public/studio/`; `scene.json` says everything about it. The whole room, in this order (`B` is `python ~/Projects/stoley-tools/ah-blender.py`, `N` is `STUDIO_NODE=<checkout with node_modules> node`, `<raw>` and `<mine>` are work folders):

    STUDIO_LITE=1 B art/studio/web.py -- <raw> model               room, console and live deck; faces nobody sees left out, coordinates for the light
    N art/studio/pack.mjs <raw> <raw>/pack                         also writes <raw>/*-plain.glb, which the desk's light needs
    STUDIO_LITE=1 B art/studio/web.py -- <raw> night|neon 2048 384      two bakes, may run side by side
    the desk's own files, see below, in <mine>
    N art/studio/table/publish.mjs <raw> <raw>/pack public/studio && N art/studio/desk/pack.mjs <mine> public/studio      models and maps, night only (`light.mjs` is the older way, with day)
    N art/studio/stills.mjs <address of the page> <png folder> (from the live room; stills.py renders in Blender) && N art/studio/encode.mjs <png folder> public/studio/stills
    B art/studio/manifest.py -- <raw>/light.json                   scene.json, last: it reads all of the above
    N art/studio/proof.mjs public/studio/scene.json public/studio <out> night:room:wide,...      the room in a headless Chrome

Counted on the page in a headless Chrome, `room` view, against the page before the new desk and console:

| | Triangles | Draw calls | Everything under `/studio/` |
|---|---:|---:|---:|
| Desktop, 1440 wide | 122,883 (before 104,123) | 70 (65) | 4.07 MB (2.86) |
| Phone, 390 wide | 115,123 (89,319) | 48 (45) | 2.70 MB (2.78) |

The two bakes took five minutes together, the light on the desk's pieces one and a half.

**Light.** `lightmaps.<group>.night|neon|day` with `url` and `scale`, second coordinates, as the live zones: `lightMapIntensity = PI * scale`. `neon` is the neon's light alone, to be added to `night` in linear light; leave it out and the sign is off (then also its emission). On crt, deck and monitors it is worth under a hundredth and already part of `night`. Groups and meshes: `room_shell`, `room_desk`, `room_rest`, `static_tv`, `static_deck`, the two monitors, and `room_table` for the DJ console (`table/NOTES.md`). A lamp that light linking keeps to one piece shines on everything in a bake, so `web.py` leaves it out and `desk/web.py` gives it a turn of its own.

**Never seen:** `eyes()` in `web.py` lists where a camera can be, with the high ones of the phone's record change. The first of them sit in the chair and lean a little (`cams.SEAT`). What none of them sees is not exported. A new camera belongs in there, or it may look through a hole.

**At the machines.** The first eyes in the list also stand before the console: (-0.36, 1.62, -0.62) and half a metre to each side, and the way there from the chair. From there the window looks past the end of the street, so to the right it hangs once more, mirrored (`MORE` in `shell.py`).

**Print.** `table_color` and `table_glow` hold the players' and the mixer's lettering. They are AVIF with full colour for every point, on phones 1536 and 768 wide instead of half (`PRINT` in `pack.mjs`). What looks up takes the picture from above, what stands takes a plain colour; an outline drawn clockwise used to be inside out at that moment, so the players' display housings had lost all their print and keys, and the fader caps their line.

**From the chair.** `cameras.start` is the view of somebody sitting there: eyes at (0.72, 1.20, -0.20), on the middle of the television's glass. `seat` in `scene.json` has the eyes and three things to look at, television, console and desk, each with the turn of the chair that goes with it. `chair.glb` has one pivot: (0.72, 0, -0.20), the foot of its column on the floor, which is the file's origin; its front is +z there. `placements.chair` is turned to the television. Its light and its shadow on the rug were baked in that position, so another turn is for when nobody sees it, or for a short moment.

**Reflections.** three.js looks for +x in the middle of the picture. `room-night.hdr` used to have -z there, so the television shone on the keys from the wrong side. It is taken without the chair.

**Phones** (narrower than 900 px) load `<name>-small.glb` where there is one: the same shapes, pictures half as wide (the desk's colour and roughness stay full: bolts and edges blurred). Light maps are the same for all.

**Plaster** is so faint that even webp at 98 made blocks of it. Its two pictures are lossless.

**No shadow stays behind:** records, sleeves and tonearm were not there in the bake. So the sleeves throw none on the wall, as they do in the stills. Platter, CRT knobs and the STOLEY-01 were: they turn or sink where they stand and never uncover anything.

**Lamps.** Blender's watts / 4 pi, checked on a white card; a sun keeps its strength. `bakedOnly` lamps are in the maps and in the reflection picture; as runtime lamps they would shine through walls. `bounce` is the soft light from above and below at sleeves, deck, machine and CRT, as irradiance / pi, for things without a map.

**Tone.** The stills use Blender's AgX with Medium High Contrast. three.js has the same curve without the look and with another last step. Two changes to its `AgXToneMapping` make them meet; put the changed copy into `CustomToneMapping`, so that the live pages keep theirs (`proof.mjs` does it):

    after   color = ( color - AgxMinEv ) / ( AgxMaxEv - AgxMinEv );
    add     color = ( color - pivot ) * contrast + pivot;
    and     pow( ..., vec3( 2.2 ) )  becomes  vec3( gamma )

Over 9,216 colours this brings the mean difference from 12.3 to 5.1 of 255.

**Day** also needs `outside.day` as the emissive picture of the node `outside`, times `strength`. **`hide`** lists what the deck file holds but the room does not show.

**Browser beside still**, same camera, sRGB: plaster by the CRT 77 53 35 against 75 53 35, plaster in the middle 146 115 89 against 145 109 77, record spines 83 58 38 against 82 57 34, neon's glow 218 114 93 against 231 131 115. Differences one can see: the CRT's frame lacks its blue rim and the glass is duller, dark reds (panel, straps) are redder, black plastic is a little deeper.

# The desk, the television and the chair as files of their own

`desk/web.py` makes them, apart from the rest of the room, so that the record side can change without redoing them and the other way round.

    B art/studio/desk/web.py -- <mine> shape && N art/studio/desk/simplify.mjs <mine> && B art/studio/desk/web.py -- <mine> model       1.5 minutes
    B art/studio/desk/web.py -- <mine> paint gear|keys|chair|crt|monitor       two at a time, 3 minutes
    B art/studio/desk/web.py -- <mine> glb                         after all five have been painted
    B art/studio/desk/web.py -- <mine> light <raw> gear,keys,chair,crt,monitor_l,monitor_r 512       <raw> of ../web.py: what the browser has of the room and the console
    N art/studio/desk/pack.mjs <mine> public/studio

| File | Holds | Triangles | Draw calls | KB |
|---|---|---:|---:|---:|
| `gear.glb` | `room_gear` (desk gear, headphones, notebook, mug, flight case), `display`, `glow_desk`, `vu_la2a`, `vu_1176` | 18,565 | 5 | 536 |
| `keys.glb` | `room_keys`: `keys`, the piano's 49 keys | 3,749 | 1 | 97 |
| `chair.glb` | `room_chair` (atlas and cloth) | 7,553 | 2 | 168 |
| `crt.glb` | `tv`: `static_tv`, `tv_screen` (same corners as before), three empty `tv_knob_` nodes | 3,277 | 2 | 84 |
| `monitor.glb` | `monitor`, placed twice | 7,893 | 2 | 163 |

`room_gear` has its light in the group `gear`, `room_chair` in `chair`, the others as before. One set of coordinates serves an atlas and its light; the cloth and the perforated steel have pictures that repeat. Colours, roughness, glow and relief are baked from the full models; narrow gaps are darkened, because the light map is too coarse for them. Half of every metal counts as paint (`METAL`): the page has nothing for it to mirror. `WEB` in `web.py` holds the few parts that need a value of their own.

`vu_la2a` and `vu_1176` are the needles, turning about their own Y: 35 - 70 v degrees, at rest .735 and .55. `components/studio/Meters.tsx` moves them on the steps of the beat, for which the page draws a frame anyway.

**The piano plays.** `keys.glb` holds the 49 keys of the Launchkey as one mesh `keys`, one draw call, under the node `room_keys`, where the page looks for the light group `keys`. Every point carries its key's MIDI number, 36 (C2) to 84 (C6), in `_KEY`, a plain float; `desk/pack.mjs` reads the packed file back and stops if a number is missing or a triangle joins two keys. three.js knows the attribute as `_key`: its loader writes unknown names in small letters.

The file's own axes are made for turning: x runs along the hinge, which is the line y = z = 0 at the keys' back end, and places are plain metres. A key goes down by turning `position` and `normal` about x by a positive angle:

    y' = y cos a - z sin a        z' = y sin a + z cos a        a = scene.keys.angle for 10 mm at the front of a white key; the same for a black one

`scene.json` has under `keys` the hinge's two ends, axis (right-handed, positive is down) and angle in the room's axes, and for every key `middle` (what a finger can press: of a white key the wide part before the black ones), `width`, `length` to the hinge and `black`. Under the keys lies a dark bed from wall to wall that falls to the front like a pressed key, with a front wall before it. Sides that show only while a neighbour is down got their light from two bakes with every other white key down (`above()` says which points those are). `lk_dark` closes the gaps in stills and bakes and is not in the file.

**The outermost points of an island** see past the edge what lies behind it, and came out as hair-thin dark lines on the flight case and the loudspeakers. `rim()` drops them, and they are filled from inside. A bolt that stands higher than where the paint's rays start is sunk a little for the picture, or it is missed.

**Together with the rest.** `../web.py` leaves these pieces out of the picture files (`AWAY`) but not out of the light: they throw their shadows and colours on wall, floor and wood. If the room or the console changes shape, `light` and `desk/pack.mjs` run once more. `../manifest.py` takes the light's scales from `desk/light.json`. `desk/prep.mjs` was for the preview before the joint bake and is no longer needed.

# Four pieces as web models (gate G2)

The pieces in `export/`. `public/studio/` holds the same ones with coordinates for the light.

    ah-blender.py art/studio/export.py -- <raw folder> [crt,neon,monitor,deck]
    STUDIO_NODE=<checkout with node_modules> node art/studio/pack.mjs <raw folder> art/studio/export
    ah-blender.py art/studio/proof.py -- piece|room <raw folder> ...

Metres, Y up, webp, meshopt, quantised, as the live files. Plain colours sit in one 32 px palette per piece (colour, roughness and metal, glow); nearest filter, no mipmaps. `export/placements.json` says where each piece stands, `export/report.json` lists every node.

| File | Triangles | Draw calls | KB | Pictures | Nodes |
|---|---:|---:|---:|---|---|
| `crt.glb` | 8,324 | 6 | 58 | palette | `tv`: `static_tv`, `tv_screen`, `tv_knob_power`, `tv_knob_channel`, `tv_knob_volume` |
| `neon.glb` | 6,420 | 3 | 54 | palette | `neon`: `neon_glass_mesh` (material `neon_glass`, emissive, switch it by name), `neon_mounts`, `neon_lead` |
| `monitor.glb` | 3,634 | 1 | 23 | palette | `monitor`, placed twice |
| `deck.glb` | 30,384 | 18 | 255 | palette, walnut 3 x 1K, vinyl 2 x 1K | `turntable`: `static_deck`, `tt_platter` (`tt_record`, seven `record_<id>`), `tt_tonearm` |

The proof reads the packed files after pack.mjs has undone meshopt and quantisation again (`<piece>-plain.glb`): Blender does not read them packed. That the browser reads the packed ones is not checked here.

**deck.glb against the live corner:** all node names, parents, triangle counts and world positions are equal (0.000 mm). Differences: the fixed part is `static_deck` under `turntable`, where the live file has it inside `static_hifi`; platter, tonearm and labels use `deck_palette` in place of `aluminium`, `chrome`, `black_satin`, `rubber`, `steel_dark`, `cartridge`, `record_label`. `vinyl` keeps its name. Not in the file: sleeves and ledge.

**crt.glb against the live lounge:** same names, the same corners of picture and mesh on `tv_screen`; the set stands elsewhere, so its origin is under its feet.

# What the hands touch

`hands.py -- <data> <out> <moments> 0` measures it: within 2 mm, desktop and phone alike.

| Moment | Touches | Close, not touching |
|---|---|---|
| Grab | both hands the sleeve; right fingers also the edge of the next sleeve (Annie) and, by 1.1 mm, the wall | left hand to the wall 4 mm |
| Carry | left hand the sleeve, right hand the record's edge | nothing within 6 cm |
| Laying down | both hands the record's edge | right hand to the headshell 4 mm, left to the platter 3 mm |
| Needle | right fingers the finger lift of the headshell | headshell 4 mm |
| Putting back | both hands the sleeve; right fingers Annie's edge | wall 3 and 5 mm |

Nothing sinks deeper than 0.5 mm. Nothing new in this room is touched. Awkward in the frame: on the phone the carry cuts off the left hand and part of the right; in the needle moment the hand hides the needle.

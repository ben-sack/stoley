# The DJ console

A built-in console in place of the record bench. The stills use the full models; the page uses lighter ones, see "On the page".

    Blender -b --factory-startup --python look.py -- <out> <oak|walnut|now> <views> [width] [samples]
    Blender -b --factory-startup --python clear.py -- <sweep.bin> [oak|walnut|now]
    Blender -b --factory-startup --python count.py
    Blender -b --factory-startup --python one.py -- <player|mixer|deck> <out.png> <camera>

On Studio these go through `stoley-tools/ah-blender.py`. No file here may be called `kit.py`.

| File | What |
| --- | --- |
| `tools.py` | touched surfaces, lettering, knobs, planks, the two wordmarks |
| `player.py` | Pioneer DJ CDJ-2000NXS2 |
| `mixer.py` | Pioneer DJ DJM-900NXS2 |
| `deck.py` | Technics SL-1200MK2, silver: the live deck and the second one |
| `extras.py` | records, plant, dish |
| `console.py` | wood, places, cables; `build(kind)` after `room.build()` |
| `lite.py` | the console for the browser |
| `publish.mjs` | models, light maps and `light.json` into `public/studio`, night only |
| `sweep.mjs` | where the arms pass if the shelf stands elsewhere beside the live deck, and whether the grips hold |
| `../desk/genelec.py` | loudspeaker, by ss-room, unchanged (e262ac8). No longer on the console |

## Oak, plant, label
- The oak is procedural: growth rings, pores and end grain in world position, so nothing repeats. Top and front are long boards, cut only at the machines. Walnut still uses the scan.
- The plant is a rubber fig of our own drawing in a stoneware pot.
- The live record's label is made from the release's cover and its row in `lib/releases.ts`, nothing else. On the page it follows the chosen record.

## Sources
Sizes and layouts were measured on the makers' published plan views and data sheets, by eye. Every mesh, letter, mark and screen is drawn in these scripts. No outside picture, logo file or model is in a texture, a render or Git. The slipmat prints and covers are the site's own files. The oak and walnut scans are the two CC0 sets the room already uses.

## Places (metres, room axes)
Wood top z .8145, machine faces z .8175, front of the rail y 1.495, cut-outs from y 1.5235. Left to right:

| Piece | x | Real size, mm |
| --- | --- | --- |
| Console | -1.465 .. .745 | 2,209 long, 40 of wood outside each player |
| Player 1 | -1.425 .. -1.105 | 320 x 414, 396 without the sockets behind |
| Live turntable | -1.030 .. -.577 | 453 x 353 |
| Mixer | -.527 .. -.194 | 333 x 414, 397 without the sockets |
| Turntable 2 | -.144 .. .310 | 453 x 353 |
| Player 2 | .385 .. .705 | as player 1 |

Mixer, shelf and framed photo share the middle x -.360 (`C` in `console.py`). Against the page today the shelf and the photo stand 14.0 cm further right (`HUNG`), the live deck with hands, arm, record and eyes 19.5 cm further left (`GROUP`). `records` looks at the console's middle, `deck` goes with the deck; `room` stays.

The flight case (from x .751) stops the console going further right. So the left player loses about 2 cm of its front corner in `room-wide`. The crate stands on the bare floor before the console. The plant is in the left corner, where no camera of the page sees it.

On the page the shelf's sleeves are placed by a number, `slotX`. In the deck's own frame it becomes 33.5 cm larger. `sweep.mjs` compared every held frame, 4,520 hands: grips move 0.000 mm, fingers turn by at most .17 degrees, forearm and upper arm up to 9.

## What is not true to life
- The live deck keeps its platter, spindle, pivot, record and finger lift, because the hands are fitted to them. So its platter is 307 mm wide instead of 332, stands about 5 mm taller, and the arm's foot is 18 mm too far right. The second deck has the real measures. Making the live one true needs new poses for laying the record down and for the needle.
- Both decks stand the normal way round. In the reference both are turned a quarter.
- The wood lies 3 mm under the machines' faces.

## Clearance
Smallest distance in mm over the whole record change: all five records, desktop and phone, with the shelf in its new place, 844,358 points (`sweep.mjs`, then `clear.py`). 120 means 120 or more.

| Piece | Hand | Cloth | Record | Sleeve |
| --- | --- | --- | --- | --- |
| Player 1 | 22.6 | 31.2 | 107 | 120 |
| Mixer | 51.5 | 78.9 | 120 | 120 |
| Rail | 27.4 | 23.9 | 16.6 | 120 |
| Other wood | 4.7 | 21.1 | 42.2 | 120 |
| Records below | 110.7 | 120 | 96.6 | 120 |
| Crate | 120 | 62.3 | 120 | 120 |
| Shelf, on which the sleeves stand | 23.2 | 19.2 | 120 | 1.0 |
| Turntable 2, player 2, plant, bag, television, flight case | 120 | 120 | 120 | 120 |
| Live deck, plate and arm foot | 2.3 | 29.6 | 22.1 | 120 |
| The same on the page today | 2.3 | 35.5 | 24.2 | 120 |

Hand and record touch the live platter, and the hand its arm, at the same places as on the page today: laying the record down and lifting the arm.

## Parts to move or light later
`cdj1`, `cdj2`: `_jog` (turns), `_jogdisplay`, `_jog_ring`, `_wave`, `_overview`, `_readout`, `_screen`, `_cue_ring`, `_play_ring`, `_buttons`, `_lamps`, `_tempo` (slides).
`djm`: `_meter_1` to `_4`, `_meter_L`, `_meter_R`, `_fader_1` to `_4`, `_cross`, `_cues`, `_fx`, `_display`, `_tap_ring`.
`tt2`: `_platter`, `_tonearm`, `_pitch`, `_strobe`. The live deck's names are unchanged: `turntable`, `tt_platter`, `tt_tonearm`, `arm_headshell`, `tt_record`.

## On the page
`lite.py` builds the console a second time for the browser: the same builders, with plain bodies in place of the fine ones. All that can be read, every knob's top and every record's spine is one picture of 2048 px, rendered from the full models with the shade in their corners. `../web.py` calls it, and puts console, shelf, photo, crate and bag into `table.glb` with a light map of their own (group `table`). The old bench, shelf, framed photo, crate and bag cannot get into `room.glb` any more.

| File | Triangles | Draw calls | KB |
| --- | ---: | ---: | ---: |
| `table.glb` | 22,877 | 10 | 968 |
| `table-small.glb`, for phones, pictures half as wide | the same | the same | 537 |
| `deck.glb`, the live deck | 22,100 | 17 | 179 |

`cdj1_screen`, `cdj2_screen`, `cdj1_jog_ring`, `cdj2_jog_ring` and `djm_meters` are meshes of their own on one small shining picture (`table_light`). They stand still for now. `table_crate` hangs under `room_table` and shares its material. The plant is not exported: no camera sees it.

`SPINES` in `lite.py` lifts the record spines: the shade between them is in their picture and in the light map.

**Places.** `lib/studio/views.ts` has the two numbers the page needs: `station.x`, how far deck, hands and eyes went (`GROUP`), and `station.shelf`, how far the shelf moved within the hands' own frame (`HUNG - GROUP`). The cameras in `../cams.py` stand at the new places already.

**Label.** `components/studio/label.ts` draws it from the cover and the catalogue row whenever a sleeve is printed. Its small lines are 2.7 mm high, not 2.0 as in the stills, or nobody could read them on a screen.

## The backpack

- `sew.py` sews it from pattern pieces (front, back, the band between them, pocket, two straps) and drops it with Blender's cloth: contents to three quarters of its height, floor, and the shelf 6 degrees askew. Coarse triangles of 13 mm on purpose: they fold as coated 600D does, fine ones fold like silk. It writes `bag.npz` (90 KB). Run it again only to change the shape, with the output in a folder of its own; then copy `bag.npz` here.
- `bag.py` gives that net a smooth surface and sews on everything else by pattern coordinates: piping, zips, label, webbing. `gear.record_bag` calls it and draws as many random numbers as the old bag did, so nothing built after it moves.
- Shape keys start at 1 in Blender 5: the pattern key has to be set to 0, or the cloth is pulled back into the flat pattern.
- The label is on the main panel, just above the pocket, as on the real one.

### The backpack on the page

`bagweb.py` and `bagweb.mjs` exchange the bag inside `table.glb` and touch nothing else in it: the 19,209 other triangles of the console's part, the crate, the photo, all nodes and their places are the same numbers as before. The commands stand at the top of `bagweb.py`.

| | Bag before | Bag now | File before | File now |
| --- | ---: | ---: | ---: | ---: |
| `table.glb` | 2,089 triangles | 7,292 | 998,164 bytes | 1,022,044 |
| `table-small.glb` | 2,089 | 5,312 | 593,948 | 642,156 |
| `light/table-night.avif` | | | 66,903 | 76,084 |

- Draw calls as before: the material `room_bag` stands in the place of `room_canvas`. Label, pulls and buckles are in the console's picture, in the empty rows under the single colours.
- `room_bag`: a weave of 256 px that repeats, and relief and shade of 1024 and 512 px, once for the whole bag. The three share one set of coordinates; the weave takes it 18.5 times as large (KHR_texture_transform).
- The page has no sheen of cloth: the baked light takes the soft light of the room away before three.js would use it for sheen. So it is in the colour of the material (.106 times the weave's .42). Without it the front was a black hole at night.
- Light: old and new bag are baked in the same room, and only the difference is added to the last map. Where nothing changed the map keeps its points. The bag has 625 points a metre there, wood and crate about 70.
- What is sewn on takes the light of the cloth beneath it and is left out while that is baked. Otherwise the label stands in its own shadow.
- The bag's shadow on floor and rug is in the room's maps, `shell-night.avif` and `rest-night.avif`, not in the console's.
- Nothing of the bag may lie below the floor, not by half a millimetre: the file's box grows, and all its places are rounded anew.

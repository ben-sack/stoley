# STOLEY-01: nodes, axes, travel and the web model

`art/studio/export/stoley01.glb` holds the empty `stoley01` and 85 nodes below it, all direct children, each with its origin on the pivot or the travel axis. `model.build()` makes the same tree in Blender. Metres; Blender is Z up with the front to −Y; the GLB and the runtime are Y up: `(x, y, z)` becomes `(x, z, −y)`. The origin is the middle of the underside, the feet stand on 0. 440 × 290 × 75 mm without the controls.

STOLEY-01 is a working label. The instrument is fictional and copies no product.

## Moving nodes

The playing surfaces tilt 5° towards the player, and each control carries that tilt. **Move and turn it in its own space.**

| Node | Count | Moves | Travel |
|---|---|---|---|
| `pad_<track>_<step>`, track 0 to 3, step 00 to 15 | 64 | press | 3.3 mm |
| `mute_0` to `mute_3` | 4 | press | 1.2 mm |
| `transport_play`, `transport_stop` | 2 | press | 2.0 mm |
| `knob_track_0` to `knob_track_3` | 4 | turn | ±140° |
| `knob_tempo`, `knob_swing`, `knob_level` | 3 | turn | ±140° |

Tracks: 0 KICK (back step), 1 HAT, 2 CLAP, 3 BASS (front step). Step 00 is step 1 to the player; 1, 5, 9 and 13 are printed.

- **Press:** down the node's local −Y (Blender: −Z). A pad stands 3.9 mm above the metal, so .6 mm stays visible when it is down.
- **Turn:** about local Y (Blender: Z). For a value `v` from 0 to 1 the angle is `140° × (1 − 2v)`; clockwise is negative. Set it, do not add to it. In three.js: `knob.rotation.set(tilt, angle, 0)` with `tilt` = 5° in radians and the usual XYZ order.
- **Scales:** TEMPO runs over 60 to 180 BPM, SWING over 50 to 75 %. The file's knobs stand at 128 BPM, 54 % and level .70, as its display says.

These numbers are also in the file, on `stoley01` (`userData` in three.js): `tiltDegrees`, `sweepDegrees`, `travel` in metres, `tempo`, `swing`, `tracks`, `looks`, `display`.

## Looks of pads and mutes: one material, no texture for each state

All 68 share the material `s01_pad`. Its emissive map is one small grey picture, bright in the middle and a third as bright at the edge. Its emissive colour is black, so in the file every pad is off. A look is three numbers from `userData.looks`: `color` and `emissive` (linear) and `intensity`.

| Look | For | Intensity |
|---|---|---|
| `off` | pad, mute | 0 |
| `on` | pad, amber | 1.9 |
| `playing` | an `on` pad, only while its step sounds | 5.5 |
| `muted` | mute, red | 3.5 |

Clone `s01_pad` four times when loading, then give a pad another material when its look changes:

```js
const m = pad.material.clone(); m.color.setRGB(...look.color); m.emissive.setRGB(...look.emissive); m.emissiveIntensity = look.intensity
```

An off pad does not light when the playhead passes; the marks on the display show the position. PLAY has no lit look.

## Display

`display` is one plain rectangle, 69 × 23 mm, **3 to 1**, texture coordinates 0 to 1. Draw on a canvas of 1536 × 512 in white on black, with `rgb(93, 93, 93)` for the marks that are not sounding, and put it in `emissiveMap` of `s01_display`: `flipY = false`, `colorSpace = SRGBColorSpace`. The material adds the amber colour and the strength 3.2. The file carries a 768 × 256 sample: 128.0 BPM, swing 54, first step. `screen.py` draws the same picture in Blender. The dark frame round it is `display_glass`, fixed.

## Fixed nodes

`chassis`, `end_plates`, `sockets`, `feet`, `display_glass`, `lettering`, `logo`. The lettering and the logo are flat geometry .08 mm above the metal, so they stay sharp at any distance: 3,181 triangles and no texture.

## Materials and draw calls

| Material | On | Textures |
|---|---|---|
| `s01_metal` | chassis | tiling brushed normal map, 512 × 1024, one tile is 400 × 100 mm |
| `s01_parts` | everything of one plain colour | palette, 4 × 4 pixels: colour, and roughness with metal. Keep its NEAREST filter |
| `s01_pad` | pads, mutes | glow map, 96 × 96 |
| `s01_display` | display | sample, 768 × 256 |

Without instancing 86 draw calls. These nodes share a mesh and can be instanced:

| Mesh | Nodes |
|---|---|
| pad | 48: steps other than 00, 04, 08, 12 |
| pad with a moulded bar | 16: steps 00, 04, 08, 12 |
| mute | 4 |
| track knob | 4 |
| SWING and LEVEL knob | 2 |

With one instanced mesh for each mesh the count is 17 while every pad is off. three.js has no emissive colour for each instance, so use one instanced mesh for each mesh **and look**: at most 22. All fixed nodes except the metal and the display share `s01_parts` and could be joined, which saves 6 more; they are separate here so that every name above exists.

## Making it again

```
python ~/Projects/stoley-tools/ah-blender.py art/studio/stoley01/export.py      # model.py -> GLB, needs node_modules
python ~/Projects/stoley-tools/ah-blender.py art/studio/stoley01/glb.py         # GLB against model.py: names, pivots, sizes
```

meshopt, WebP and quantised normals, as in `art/after-hours/postprocess.sh`. Positions stay floats: quantising them would rewrite the node transforms, and these nodes are pivots. Not carried over from the Blender materials: the fine grain of the dark end plates, the slight variation in the roughness of the metal, the light that scatters inside the pads, and the clear coat on the glass.

## Sources

Modelled in this repository. Lettering: Special Gothic, the site's own typeface (SIL Open Font License 1.1). Logo: outline of `public/logo.png`. Textures are computed by `export.py`. No downloaded asset is in the file.

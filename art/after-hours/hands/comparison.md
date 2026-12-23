# Hands: comparison and one test

Checked 22 and 23 December 2026. Ben decides on the look.

**Recommendation: go ahead with the MakeHuman hand, as a skinned model in dark knit sleeves.** In a still at the turntable camera it belongs in the room. It is not yet proven in the browser or in motion, so treat this as a pass for the next step, not for shipping. The ritual still works without hands.

![Test at the turntable camera](images/turntable-hold.jpg)

## Candidates

Each was downloaded without an account and loaded in Blender with scripts disabled. The licences were read at the linked source, except where noted. Triangles are for one hand.

| Candidate | Licence and creator | Triangles, rig | Surface | Download | Verdict |
|---|---|---|---|---|---|
| **MakeHuman base mesh**, read as data from the [MPFB repository](https://github.com/makehumancommunity/mpfb2), with [skins from pack 02](https://static.makehumancommunity.org/assets/assetpacks/skins02.html) | [CC0 for core assets](https://static.makehumancommunity.org/about/license.html); MakeHuman team. Both skins tested: CC0, Mindfront | 3,656 with forearm, before smoothing; 22 bones | 2048 px colour and normal for the whole body, about 1 pixel per mm on the hand. Creases, veins, nails | 7 MB data, 76 MB skins | **Best.** Only one with a forearm, full finger rig and believable skin |
| [Rocketbox Business Male 01](https://github.com/microsoft/Microsoft-Rocketbox) | [MIT](https://github.com/microsoft/Microsoft-Rocketbox/blob/master/LICENSE.md), Microsoft. Notice must be kept | 922 with cuff; full finger rig | Best photographic skin, about 1.4 pixels per mm | 26 MB | Good at a distance. Fingertips are visibly angular in close-up |
| [FPS arms (rigged only)](https://opengameart.org/content/fps-arms-rigged-only) | CC0, para. Made from MakeHuman | 3,236; full finger rig. More than a rig: it has a mesh and texture | 1024 px, soft, no normal map | 1.4 MB | An older, softer version of the winner |
| [WebXR generic hand](https://github.com/immersive-web/webxr-input-profiles/tree/main/packages/assets/profiles/generic-hand) | [MIT](https://github.com/immersive-web/webxr-input-profiles/blob/main/packages/assets/LICENSE.md), Amazon notice | 2,314; 25 joints | No texture or nails, faceted wrist | 0.1 MB | Looks like a mannequin |
| Blender Human Base Meshes 1.4.1, [Hand - Realistic](https://download.blender.org/demo/asset-bundles/human-base-meshes/) | CC0, Dan Ulrich, according to the asset's own metadata. Blender's web page refused my request, so I have not read it there | 6,596 at full detail; no rig | No texture, smooth surface | 51 MB | Good shape, but needs skin and a rig |
| [Mint human hand](https://mint.gg/free-3d-models/human-hand-model) | CC0 according to the page. No named creator; the site sells generated models | 19,990; no rig | 2048 px, waxy, pink | 1.3 MB | Cannot be posed |
| [SteamVR glove](https://github.com/ValveSoftware/steamvr_unity_plugin) | [BSD 3-clause](https://github.com/ValveSoftware/steamvr_unity_plugin/blob/master/LICENSE), Valve. Notice must be kept | 4,899; full finger rig | Good normal map; colour texture not used here | 2.9 MB | A tactical glove, wrong for a listening bar |

![Seven candidates, two MakeHuman skins](images/candidates.jpg)

Looked at, not downloaded:

- [Low Poly Arms](https://opengameart.org/node/156502) (CC0, DevMops) and [PSX First Person Arms](https://drillimpact.itch.io/psx-first-person-arms-free) (CC0, Drillimpact): deliberately low detail.
- Sketchfab scans need an account to download, and I judged them only from their listing data: [Aniwaa](https://sketchfab.com/3d-models/scan-of-human-hand-f0df895d9ddf405c922a2cc5299ece99) (CC BY, no texture), [eyesCloud3D](https://sketchfab.com/3d-models/hand-591444fa1f0a46ef948fcb9453b7be46) (CC BY, 215,198 faces), [deep3dstudio](https://sketchfab.com/3d-models/female-hand-3e9b8ad1942048e3a267d92fb1124d46) (non-commercial, so unsuitable).
- Paid scans exist, for example at [3D Scan Store](https://www.3dscanstore.com/hand-3d-model). I did not assess their terms, and nothing here needs a purchase.

The MPFB extension is not needed: I read its CC0 mesh, weights, rig and shape files directly.

## The test

A left hand holds the 30 cm record 6 cm above the platter, with the thumb on the edge and the fingers under the outer centimetre. This is the contract's `pinch-edge` pose; `flat-edges` was not tried. The room, lights and camera are the project's own. It is a Cycles render at 800 px and 20 samples. The skin uses nothing three.js cannot draw. The sleeve is simulated cloth with a ribbed cuff.

Next to the scene around it:

- **Holds up:** size, proportions, skin colour under the warm light, shadows, and the grip. The cuff hides the wrist, and the knit suits the room.
- **Weaker than the brick and walnut:** the skin has no pores and looks smooth at high-resolution screen size ([close crop](images/turntable-hold-close.jpg)). The view shows about 5 to 6 pixels per mm there, against about 1 in the texture. A fine tiling skin detail map should help.
- **Small errors:** fingertip pads sit within about 1.5 mm of the record. The thumb tip sinks through it by up to 4 mm, which shows only from below.
- **Framing:** the hand sits at the left edge of the picture, and a phone crop would probably lose it.

## What this does not show

- **The browser.** Skin, shadows and frame rate in three.js are untested.
- **Motion.** One pose works. Reaching, gripping and letting go are where hands usually start to look false.
- **The right hand.** The solver finds a grip, but the thumb overlaps the record by up to 13 mm. In an earlier position its forearm crossed in front of the turntable camera, and the tonearm is on that side. Plan the turntable shots around the left hand, or change the camera.
- **Lowering the record fully.** Fingers under the edge will meet the platter and deck. They must let go a few centimetres up, or change to a grip on the rim.
- **The cue and TV.** The rig should suit both, but neither pose was tried.

## Next step, if Ben agrees

1. Export a skinned left hand, forearm and sleeve, with the hand's part of the skin texture cropped out. My estimate is under 1 MB and 15,000 to 25,000 triangles; neither is measured.
2. Play one beat, `record-down`, in the browser. Stop there if it looks false in motion.
3. Replace the simulated sleeve with a skinned one, since cloth cannot be simulated live.

**For Ben:** which skin tone? Both tested skins work ([the other one](images/turntable-hold-other-skin.jpg)).

## Manifest row, for the integrator

Only when hands enter the scene:

`hands,P1,hand_left,Licensed model,https://static.makehumancommunity.org/about/license.html,"MakeHuman team; skin by Mindfront",CC0,"AH_ASSETS/hands/mpfb2-data, AH_ASSETS/hands/makehuman-skins02",0.19 hand length,finger bones,"baseline; skin soft in close-up"`

## Files

Sources are in `AH_ASSETS/hands/`, one folder each. Run the scripts from the worktree root with `/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python`.

| Script | Does |
|---|---|
| `test_turntable.py -- out.png` | The test above. `--skin african` gives the other one |
| `lineup.py -- <folder>` | The candidates in neutral light |
| `fit_check.py` | Fits both hands and prints the contact errors, no GPU |
| `debug_view.py -- <folder>` | Quick views of a fit from four sides |
| `sources.py`, `grip.py`, `holds.py`, `sleeve.py` | Loading, grip solver, positions, sleeve |

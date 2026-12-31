# The whole room for the web

**Built (gate G3):** 121,701 triangles, 5.2 MB for the night, 1.6 MB more for the day, 65 draw calls without the STOLEY-01. Files: room 39,847 triangles and 2.2 MB, deck 30,384, CRT 8,324, neon 6,032, two monitors 7,388, STOLEY-01 29,726. The table below is the plan it was built from. Since then desk and record side were made anew: today's numbers are in `WEB.md`.

Aim: at most 150,000 triangles and about 5 MB for the first scene, at night. Counted 288,918 triangles now. Rows marked "done" are measured; all other web figures are estimates.

| Object | Triangles now | On the web | KB | Bake | Can go |
|---|---:|---:|---:|---|---|
| Turntable with records | 30,384 | 15,000 | 255 | done: `deck.glb`; light baked with the room | file holds 30,384: only the record on the platter is drawn, six discs hidden |
| Sleeves, ledge | 1,326 | 1,300 | 350 | as live; five covers 512 px | nothing |
| CRT | 8,324 | 8,324 | 58 | done: `crt.glb` | back of the tube could go (about 400) |
| Neon sign with box and lead | 6,420 | 6,420 | 54 | done: `neon.glb`; its glow on the wall belongs in the light map, twice (on, off) | nothing |
| Two nearfields | 7,268 | 7,268 | 23 | done: `monitor.glb`, one file placed twice | nothing |
| STOLEY-01 | 38,538 | 29,726 | 392 | done by ss-instrument: `stoley01.glb`; 86 draw calls, join what does not move | light version for the wide view, about 8,000 |
| Chair | 43,952 | 9,000 | 90 | wool as one 1K tile; seat and back from the dense mesh as normals | piping 21,108 to 1,600 (four sides, longer steps); seat, back and shell at a quarter |
| Leads on the hooks | 58,544 | 5,000 | 45 | plain colours | leads 53,740 to 3,600: five sides, a third of the steps |
| Headphones | 12,880 | 4,000 | 35 | plain colours | band and pad 8,184 to 1,600 |
| Controller keyboard | 9,600 | 6,500 | 55 | panel print in a 512 px picture | dials 2,016 to 900; undersides |
| Typing keyboard, mouse | 3,324 | 1,900 | 20 | plain colours | key bevels down to one step |
| Racks, preamplifier | 8,300 | 4,500 | 45 | fronts share one 1K picture | knobs to 16 sides; backs and undersides |
| Desk, bridge | 1,264 | 1,068 | 60 | walnut 1K, shared with the bench | nothing |
| Record bench with records | 12,376 | 4,500 | 60 | spines in one 1K picture | spines 11,440 to 3,000: no bevels, backs left out |
| Flight case | 5,680 | 2,600 | 30 | plain colours | corners, edges, wheels to half; far side |
| Record crate | 1,734 | 900 | 70 | covers in one 1K picture | backs of the records |
| Record bag | 9,896 | 3,200 | 60 | canvas 1K tile, folds as normals | body and pocket to a third |
| Desk lamp | 2,784 | 1,500 | 15 | plain colours | jaw and clamp under the desk |
| Picture light, frame, photograph | 1,538 | 900 | 190 | photograph 1K | arm to 10 sides |
| Display | 514 | 300 | 90 | screen 1K | back |
| Mug, notebook, pencil | 2,764 | 1,100 | 45 | page 512 px | handle to half |
| Rug with fringe | 8,952 | 2,600 | 330 | colour and weave 1K, 2K for the phone foreground | fringe 4,200 to strips with cut-out picture, 400; far end |
| Window, sill, pull | 1,928 | 1,300 | 25 | plain colours | outer side |
| Acoustic panels | 972 | 600 | 80 | wool shared with the chair | battens and backs |
| Cables along desk and wall | 6,528 | 2,400 | 20 | plain colours | five sides; everything under the desk |
| Walls, ceiling, joists, floor, skirting | 2,226 | 1,900 | 420 | floor 1K tile with one 512 px tone picture; plaster 1K normal tile | front and left wall, joists behind the camera |
| Sockets, conduit | 88 | 100 | 5 | plain colours | nothing |
| Street | 2 | 2 | 420 | done: two plates in `plates/`, one loaded at a time | nothing |
| Door | 812 | 0 | 0 |  | all of it: behind the camera |
| Light maps of the room | 0 | 0 | 1500 | three 2K at night (room, desk, neon as its own); the day set is loaded on demand |  |
| **Together** | **288,918** | **123,908** | **4,842** | | |

Not counted: the visitor's arms and sleeves, which the site loads as today, and sound. The texture sizes assume webp; as KTX2 the light maps would be larger in the download and smaller in memory.

## The desk and the television as real products 

Estimates for the web; "stills" is what the proof pictures use, where every printed letter is a mesh. On the web the printing, small screws, ticks, meshes and key edges go into one colour and one normal picture per piece. Room to spend for this half: +30,000 triangles, +0.9 MB.

| Piece (`art/studio/desk/`) | Stills | On the web | KB | Replaces |
|---|---:|---:|---:|---|
| Two Genelec 8040B, one file | 64,000 each | 9,000 | 60 | 7,268 / 23 KB |
| Sony PVM | 31,000 | 7,000 | 110 | 8,324 / 58 KB |
| Launchkey 49 | 84,000 | 9,500 | 170 | 6,500 / 55 KB |
| Pro Display XDR with its picture at 2K | 2,200 | 800 | 190 | 300 / 90 KB |
| Magic Keyboard and Mouse | 20,600 | 1,200 | 45 | 1,900 / 20 KB |
| 1176LN | 15,700 | 2,400 | 75 | about 3,000 / 30 KB |
| Teletronix LA-2A | 29,500 | 2,800 | 85 | with the row above |
| Apollo Twin X | 13,500 | 1,800 | 60 | new |
| Anglepoise | 36,400 | 5,000 | 30 | 1,500 / 15 KB |
| Sennheiser HD 25 | 52,700 | 3,500 | 45 | 2,000 / 10 KB |
| Chair, new cloth | 326,000 | 5,500 | 90 | 5,000 / 40 KB |
| Notebook and pencil | 9,000 | 900 | 30 | 400 / 15 KB |
| Leads | | 4,500 | 25 | 2,400 / 20 KB |
| A sharper light map for the desk | | 0 | 270 | |
| **Together** | | **53,900** | **1,285** | **38,600 / 376 KB** |

Net: about +15,000 triangles, +0.9 MB, some 12 draw calls more before joining.

Measured since, on the page: 11,650 triangles and 0.67 MB more than before, no more draw calls. What each file weighs is in WEB.md.

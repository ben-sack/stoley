# Studio room: where things come from

The room is fictional. It is not a picture of his studio, and nothing in it says so.

| What | Source |
|---|---|
| Turntable, records, sleeves, ledge | `art/after-hours/scene/modules/turntable.py`, `records.py`, built unchanged at their own places |
| Neon sign | `art/after-hours/neon_stoley.json`, tube from `wall_games.py`, a third thicker |
| CRT | tube, glass, dials and `tv_screen` from `tv.py`; case and plate recoloured here |
| STOLEY-01 | `codex/ss-instrument` efaa381, unchanged, chassis `alu`, step 5 sounding |
| Street outside, dusk and rain | modelled and lit in `street.py`, its cloud in `street_sky.py`, put together by `street_mix.py` into `plates/street-*.png` and `street-night.jpg`. No place in particular, no borrowed photograph. Brick and stucco of the houses are the scans `red_brick_03` and `white_plaster_02` below; stains, cracks, wet patches, cars, plants, cloud and everything else are made by the scripts |
| Street outside by day | `plates/street-day.jpg`, from `street.py` as it was in d6f6f8a; no scan |
| Arms in the hand pictures | the site's own, read from `codex/ah-bedroom`'s data by `hands.py`, not copied here |
| `export/*.glb` | made from the above by `export.py` and `pack.mjs`; only `walnut` (`walnut_veneer`, CC0) and the live `vinyl` carry pictures |
| `public/studio/` | made from the same sources by `web.py`, `pack.mjs`, `light.mjs`, `stills.py`, `manifest.py`; its pictures are the scans named below, smaller, and what the scripts draw |
| Everything else | modelled in `gear.py` and `shell.py`, no maker's product |
| Desk and television as real products | modelled in `desk/` from published measurements and by looking at the makers' pages, manuals and photographs: Genelec 8040B, Sony PVM (M4 front), Novation Launchkey 49 MK3, Apple Pro Display XDR, Magic Keyboard and Mouse, Universal Audio 1176LN, Teletronix LA-2A and Apollo Twin X, Anglepoise 1227, Sennheiser HD 25. No photograph, logo file, texture or model of theirs is used; every marking is drawn by the scripts from the site's own typeface or by hand |
| Picture on the computer screen | `desk/screen.webp`, drawn by `desk/screen.mjs`: a music program of our own, no maker's interface |
| Writing in the notebook | `public/studio/ink.webp`, drawn by `desk/pages.py` with the typeface Reenie Beanie by James Grieshaber (SIL Open Font License 1.1, from github.com/google/fonts, not copied here), every letter shifted; titles from `lib/after-hours/books/content.ts`. Not his handwriting |
| Rain on the window | `public/studio/drops.avif`, simulated by `drops.py`; no picture, no borrowed shader |
| Helpers | copied from `codex/ah-bedroom` 9bd01d1, see `common.py` |

Pictures, all from this repository: `public/site/press/stoley-pinnacle-bw.jpg` (main piece), `public/site/tv/brooklyn.webp` (on the CRT, cropped, brighter), `public/site/covers/*.webp` (crate, bag). The photograph `stoley-gunnersbury-park.jpg` is no longer used.

Drawn by the scripts, no source: the arrangement on the display, the rug and its weave, the trowelled plaster, the notebook.

## Scans, CC0, Poly Haven, fetched 2026-12-30

In `AH_ASSETS/tex/studio/<id>/`, by `fetch_textures.py`. Each page is `https://polyhaven.com/a/<id>` and says CC0.

| Id | Author | Used for |
|---|---|---|
| `smooth_concrete_floor` | Dimitrios Savva | floor, comparison only |
| `poly_wool_herringbone` | colormass, Rico Cilliers | weave of the acoustic panels, chair, bag |
| `hessian_380` | colormass, Rico Cilliers | canvas of the record bag |
| `oak_veneer_01` | Jenelle van Heerden | floor boards, stained dark in the material; worktop, comparison only |
| `concrete_wall_007` | Dario Barresi, Rico Cilliers, Charlotte Baglioni | wall, comparison only |
| `black_walnut_veneer_02`, `beige_wall_001`, `caban`, `wool_boucle` | see page | fetched, not used |
| `white_plaster_02` | see page | stucco of the houses in the street |

Already in the shared folder and reused: `walnut_veneer`, `fabric_leather_02`; `red_brick_03` (Rob Tuytel, `https://polyhaven.com/a/red_brick_03`, CC0, see `docs/after-hours/asset-manifest.csv`) for the brick houses in the street.

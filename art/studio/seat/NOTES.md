# His own arms, from the chair

`seat.mjs` gives the arms at the STOLEY-01 and at the keyboard in the form of `change.now`, so `components/after-hours/corner/Hands.tsx` draws them as they are. Arms, sleeves and wrists come from the record change's own solver; there is no second model and no clip. To the page go `seat.mjs`, `hand.mjs`, `rests.mjs`, `rests.json`, `tips.json`, `flex.mjs`, `shade.mjs` and `public/studio/hands/relief.webp`. The remote's files (`remote.*`, `grip.mjs`, `poses.json`, `tip.*`) are no longer used.

## In the page

```tsx
const seat = createSeat({ calm })                        // calm: reduced motion, nothing moves
<Hands change={seat as unknown as ChangePlayer} near desk />  // it only reads .now and calls .setHands(); room axes, no group round it
seat.show('desk' | 'keys' | null)                        // they come up, go over in one move, or sink; second argument true: at once
const t = targetOf(box.getObjectByName('key_60'))        // once, while nothing is pressed; or keyOf(60) without a mesh
seat.hover(t); seat.hover([a, b, c, d]); seat.hover(null)// one control, a whole chord, nothing
seat.down(t); seat.up(t)                                 // several down() before the next advance() are one chord
const more = seat.advance(delta)                         // once a frame, after the events; false: nothing moves
```

- `seat.now.press` is a list `{ name, hand, finger, depth }`: `finger` 1 thumb to 5 little finger, `depth` in metres, of a key at its **front end**. Move pads and keys by it: without `hover` the finger comes after the sound.
- Over a chord button call `hover` with all its notes; then all four land 50 ms after `down`.
- `show` may come before the arms are loaded; they come up once `setHands` has been called.
- Call `show` when the eyes have arrived. From desk to keys takes 1.8 s; a press during it is played on arrival.
- Whoever clicks faster than a hand can travel leaves notes out: a press that was let go before the hand came gives way to a newer one. The sound is the page's and is never late.

## Numbers (`check.mjs`)

| | |
|---|---|
| With hover, every pad and key | touched after 67 ms at most, fully down after 75 |
| Without | 375 ms at most at the pads, 558 at the keys (the far ends); chords from rest about 305 |
| Wrist | never above 0.78 m/s; at the machine's knobs and in all presses bent 24 degrees at most, at rest 19 |
| Held | at least 120 ms after a journey, 60 when the finger was there already; release 120 |
| Repeats every 135 ms | all go down fully, the hand moves 0.7 mm sideways |
| Fingertip on its control | 1.1 mm off its height at most, except the little finger in Am9 (C4 to B4, 139 mm): 1.5 mm above its key |
| After a press | stays 1.5 s, then drifts home |
| Hand and finger give | the hand sinks 2 to 5 mm with the pressing finger and the forearm turns up to 6 degrees; neighbours follow by up to 1.6 mm |
| One frame with a chord | 0.7 ms in node on this PC, without the cloth. What `desk` adds has not been measured in the page |

Clearance, 870 moments of all presses and ways (`look.py` with samples 0): knobs 1.6 mm at least, mutes 3.0, case 0.1. A finger on a pad overlaps the edge of the pad beside it by up to 3 mm, because it is as wide as the pad. A fingertip at the front of a key can reach 2 mm into the bar below the keys. While the arms leave, sleeves pass through the chair below the picture.

## Resting hands

Ben's choice, `desk` and `keys` in `rests.mjs`. `fit.mjs` finds the joints so that from the page's eyes the outer segments of the three long fingers stay in sight. Black keys 2.2 mm away, right wrist on the keys 19 degrees. There the hand points a little outwards: turned inwards, the fingers disappear behind their knuckles from eyes at z -0.40.

## `desk`: what Hands.tsx does differently here

Without the property nothing changes: same shader texts, same cloth bit for bit in 2,134 sleeves of the record change. 76 pictures of it in /room's lab (`ah-site.py smoke "sleeves: frames"`), old build against new, differ no more than the old build does from itself: the platter, the dust and the settling camera are never quite the same twice. Set it once, when the component is made. The record change's `<Hands>` stays as it is, so the page has two; the files come from the browser's cache, but skin pictures lie on the graphics card twice.

- **One skin.** The desk lamp is orange and near: skin was pale at the keys and orange at the pads, cotton brown. `DESK` brings every lamp's light on the arms to the hue of the record change's lamps and lets it rise more gently close by. The shelf's extra light is off. sRGB of the middle skin tone, arms alone:

  | | before | now |
  |---|---|---|
  | keys | 236 191 156 | 199 151 119 |
  | pads | 201 142 102 | 192 141 107 |
  | record change | 191-197 144-150 110-116 | unchanged |

- **A back of the hand that moves.** `relief.webp` (11 KB, made by `relief.mjs` from the arm's own shape) holds two states: stretched, with tendon and slack folds, and bent, with a round knuckle and tight, paler skin. `flex.mjs` says how far each finger is bent, the shader blends.
- **Cuff and elbow.** `drape(..., worn)` in `cloth.mjs`: the cuff lies 1 to 2 mm over the back of the wrist (it stood 7 mm off) and hangs about 1 cm below; the skin darkens at its edge. The crook of the elbow folds, more the further it bends.

## Shadow (`shade.mjs`)

```tsx
const shade = createShade(scene.lamps.night.find((l) => l.name === 'L_desk'))
shade.patch(material)                                    // LAST: after bake(), the piano and anything else that changes the shader; every clone by itself
seat.advance(delta); shade.set(seat.now)                 // each frame; set(null) without hands
```

- Materials: `keys_atlas` (keys), `gear_atlas` (Launchkey, small devices), `room_walnut` and `room_palette` of `room_desk` (desk top); of the STOLEY-01 `s01_metal`, `s01_parts`, `s01_pad`, `s01_display`, with every clone per state.
- **The STOLEY-01 has no light map**: the runtime desk lamp lights it. So the patch also dims that lamp, which it knows by its place. On light maps it takes away the lamp's own share, worked out from place, cone and strength in `scene.json`; on the white keys the map holds 1.0 to 1.1 times that, so both use the same unit. What is dark in the map already gets no darker.
- A hand is 16 tapered pieces between 17 balls. Middle and radius come from the skin (`round` in `tips.json`): the bones themselves run up to 9 mm beside the middle of a finger. Rim: as wide as the lamp's bulb makes it at that distance. Under the hand the rest of the light goes down too, tinted by the skin.
- One bounding ball a hand is tested first. **Frame cost not measured.**
- Without hands, the two rest views differ from unpatched materials by one level of 255 at most, in 22 values at most.

Against traced stills of the same view (light with hands / without, luminance of the finished picture): shapes and rims agree on pads and keys. Pads: mean difference 0.13, 12 % of the shadowed places off by more than 0.25. Keys: the same where the desk lamp lights them, but 0.32 and 45 % elsewhere, 0.27 and 37 % in all. The shadow on white keys is a little lighter than traced (sRGB about 140 against 115 in red). **Not covered:** light of other lamps. The front faces of desk and key bed, which the desk lamp does not reach, stay lit where the traced arms darken them, and so do the floor and the chair.

## What still looks artificial, best effect first

Judged with the page's real shader, lamps and desk files, in stills.

1. **Thumb web and thumb base** stay smooth when the thumb moves. Would fit into `relief.webp`.
2. **Nails** have hardly an edge or a shine. Needs the colour and roughness pictures in `arm.glb`. Small effect.
3. **Front of the desk** below the hands gets no shadow, see above.

The red edge on the shaded side of the hands is gone: under `desk` the light past the edge of the shadow is less red, the light from below more even.

Done with poses alone: place and angle of the hands, straighter forearms, fingers together instead of fanned out, a different bend in every finger, thumbs beside the index finger, no finger in a black key.

## Making and checking it

```
W="python ~/Projects/stoley-tools/ah-blender.py"
$W art/studio/seat/room.py -- room.blend controls.json [checkout to build from]     # once
node art/studio/seat/tips.mjs                                      # tips.json: skin that can touch, and the balls for the shadow, from arm.glb
node art/studio/seat/fit.mjs [name]                                # rests.json, a process for each hand
node art/studio/seat/relief.mjs                                    # relief.webp, from arm.glb
node art/studio/seat/check.mjs controls.json                       # timing, places, speed, chords, interruption, reduced motion
node art/studio/seat/dump.mjs controls.json OUT rests|play|film|taps
$W art/studio/seat/look.py -- room.blend OUT PICTURES [names] [samples] [scale] [bare]     # samples 0 measures instead; bare: the same without arms
node art/studio/seat/sheet.mjs out.jpg 620 3 still.png ...
```

In stills made with a room from before the movable keys, pressed keys look black: the bed below them did not give way yet.

Knobs: `pinch.mjs` solves how thumb and index finger hold each of the seven knobs at its own width (14, 24 and 38 mm across), open and at five angles of one turn, and writes `grips.json`; `seat.mjs` plays those poses. `knobs.mjs` measures the hold as played (42 positions), `sight.mjs` how much of each knob's top his eyes see past the hand, `box.mjs` loads the machine without a browser. After a change to the machine, the arms or `rests.json`:

```
node art/studio/seat/pinch.mjs && node art/studio/seat/knobs.mjs && node art/studio/seat/sight.mjs
```

The two hands stay out of each other: `apart` moves whichever hand is free, by the real shape of both arms. `clash.mjs` plays the beat he builds (`all` adds random pads) and prints the smallest gap, the frames inside each other and how late the presses are. Two pads pressed at once next to each other can still touch.

## The piece he plays

`piece.mjs` is the score with fingering (an original demo, not Stoley's music), `perform.mjs` turns it into both hands' whole movement and writes `public/studio/hands/demo.json`: notes, 31 numbers a hand sixty times a second, and how deep each key is, taken from where the fingertip's skin is. `seat.perform(track, t)` shows moment `t`; the sound's clock leads (`lib/studio/keys.ts`). `node art/studio/seat/perform.mjs` takes about 10 s; `WHY=1` lists notes that are not held. `--rest` writes the hands waiting at the keyboard.

For a song of Stoley's: a MIDI file with the two hands on separate tracks, up to about 16 bars. It needs a fingering for each note, no more than an octave in one hand, and MIDI notes 36 to 84.

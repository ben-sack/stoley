// The record's way on to the platter, as plain data: record-down-pov.json, written by bake_track.mjs. No three.js, no hands, no clock.
// Record and hands both read this. The record needs nothing else, so it plays the same with no hands loaded.
/** Same time, same answer. `position` is relative to the spindle and `rotation` is x y z w, both as in the ritual's nodes. Ends exactly at rest. */
export function recordAt(track, time, step = track.step) {
  const { position: P, rotation: Q } = track, last = P.length - 1, x = Math.max(0, time) / step
  if (x >= last) return { position: [...P[last]], rotation: [...Q[last]], landed: true }
  const i = Math.floor(x), t = x - i, t2 = t * t, t3 = t2 * t
  // a smooth curve through the samples, so speed has no steps in it
  const curve = (A) => A[i].map((b, c) => { const d = A[i + 1][c], a = i ? A[i - 1][c] : 2 * b - d, e = i + 2 <= last ? A[i + 2][c] : d; return b + 0.5 * ((d - a) * t + (2 * a - 5 * b + 4 * d - e) * t2 + (3 * b - a - 3 * d + e) * t3) })
  const q = curve(Q), n = Math.hypot(...q)
  return { position: curve(P), rotation: q.map((v) => v / n), landed: false }
}
/** The tonearm's angles for its step: `x` lifts, `y` swings, as in Turntable.tsx. `needle` is the angle at which the needle is, or shall go down. */
export function armAt(track, time, needle) {
  const x = Math.min(track.swing.length - 1, Math.max(0, time / track.step)), i = Math.min(track.swing.length - 2, Math.floor(x)), k = x - i, mix = (a) => a[i] + (a[i + 1] - a[i]) * k
  return { x: mix(track.lift) * track.up, y: mix(track.swing) * needle }
}
const line = (a, step, time) => { const x = Math.min(a.length - 1, Math.max(0, time / step)), i = Math.min(a.length - 2, Math.floor(x)); return a[i] + (a[i + 1] - a[i]) * (x - i) }
/** Sleeve and record for the steps at the shelf. `slotX` is where the sleeve lives, as in ritual/paths.ts. Positions as in the ritual's nodes. */
export function sleeveAt(track, time, slotX) {
  const add = (r) => ({ ...r, position: [r.position[0] + slotX * line(track.slot, track.step, time), r.position[1], r.position[2]] }), i = Math.min(track.slot.length - 1, Math.round(Math.max(0, time) / track.step))
  return { sleeve: add(recordAt(track.sleeve, time, track.step)), record: track.record ? { ...add(recordAt(track.record, time, track.step)), visible: !!track.record.visible[i] } : null }
}
/** The eyes: at the turntable, at the shelf in front of that sleeve, or on the sleeve held in both hands, and between them while the head turns. */
export function eyesAt(track, time, aspect, slotX, deck) {
  const rad = Math.PI / 180, wide = (fov, across) => Math.max(fov, (2 * Math.atan(Math.tan((across * rad) / 2) / aspect)) / rad), a = track.shelf ? line(track.shelf, track.step, time) : 0, b = track.hold ? line(track.hold, track.step, time) : 0, c = 1 - a - b
  const S = { at: [slotX, 1.6, -1.16], pitch: -17.5, fov: wide(43, 38) }, H = { at: [-0.54, 1.6, -1.13], pitch: -40, fov: wide(50, 52) }, mix = (f) => f(S) * a + f(H) * b + f(deck) * c
  const at = [0, 1, 2].map((i) => mix((v) => v.at[i])), pitch = mix((v) => v.pitch) * rad
  return { position: at, target: [at[0], at[1] + Math.sin(pitch), at[2] - Math.cos(pitch)], fov: mix((v) => v.fov) }
}

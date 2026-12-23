// The record's way on to the platter, as plain data: record-down-pov.json, written by bake_track.mjs. No three.js, no hands, no clock.
// Record and hands both read this. The record needs nothing else, so it plays the same with no hands loaded.
/** Same time, same answer. `position` is relative to the spindle and `rotation` is x y z w, both as in the ritual's nodes. Ends exactly at rest. */
export function recordAt(track, time) {
  const { step, position: P, rotation: Q } = track, last = P.length - 1, x = Math.max(0, time) / step
  if (x >= last) return { position: [...P[last]], rotation: [...Q[last]], landed: true }
  const i = Math.floor(x), t = x - i, t2 = t * t, t3 = t2 * t
  // a smooth curve through the samples, so speed has no steps in it
  const curve = (A) => A[i].map((b, c) => { const d = A[i + 1][c], a = i ? A[i - 1][c] : 2 * b - d, e = i + 2 <= last ? A[i + 2][c] : d; return b + 0.5 * ((d - a) * t + (2 * a - 5 * b + 4 * d - e) * t2 + (3 * b - a - 3 * d + e) * t3) })
  const q = curve(Q), n = Math.hypot(...q)
  return { position: curve(P), rotation: q.map((v) => v / n), landed: false }
}

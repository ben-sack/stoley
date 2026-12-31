// What moves under the skin of a hand: how far each finger is bent, and which part of the hand that concerns. Shared by components/after-hours/corner/Hands.tsx, which draws it, and by
// relief.mjs, which makes the picture for it. Runtime axes, metres; a left hand is a right one mirrored.
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
const unit = (a) => { const n = Math.hypot(...a) || 1; return a.map((v) => v / n) }
export const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t) }
const FINGERS = ['f2', 'f3', 'f4', 'f5']
/** Per joint, in degrees from the model's own rest, in which fingers are a little bent already: where a bend begins to show and where it shows fully. While playing they reach 56, 32 and 16. */
const SHOWS = [[3, 42], [2, 32], [0, 18]], LIFTED = [26, -2]
/** The skeleton of the back of a hand: per finger its three joints and its tip, the way out of its back, and where its tendon leaves the wrist. */
export function rays(data) {
  const at = Object.fromEntries(data.bones.map((b) => [b.name, b.head])), out = unit(data.palm.map((v) => -v)), side = unit(data.side), rest = data.hands.right.poses.rest
  return FINGERS.map((f, i) => {
    const [a, b, c] = [1, 2, 3].map((j) => at[f + j]), end = c.map((v, k) => v + (c[k] - b[k]) * 1.25), hinge = [1, 2, 3].map((j) => (j === 1 ? side : unit(rest[f + j].slice(0, 3))))
    const backs = [[a, b], [b, c], [c, end]].map(([p, q]) => { const d = unit(sub(q, p)), n = unit(sub(out, d.map((v) => v * dot(out, d)))); return n })
    // tendons come out of the wrist close together and fan out to the knuckles
    const across = dot(sub(a, at.f31), side), root = [0, 1, 2].map((k) => at.f31[k] * 0.12 + side[k] * across * 0.36)
    return { joints: [a, b, c], end, backs, hinge, root, out, index: i }
  })
}
/** For every point of the hand at rest, `ray`: how much it belongs to index, middle, ring and little finger; `spot`: how close it lies to the back of the knuckle, the middle and the outer
 *  joint, and whether it is on the hand (0) or a finger (1). `sign` -1: the points of a left hand. */
export function digits(data, position, normal, sign = 1) {
  const R = rays(data), n = position.length / 3, ray = new Float32Array(n * 4), spot = new Float32Array(n * 4), SIZE = [0.0105, 0.0085, 0.0065]
  const near = (p, a, b) => { const e = sub(b, a), t = Math.min(1, Math.max(0, dot(sub(p, a), e) / dot(e, e))); return Math.hypot(...sub(p, a.map((v, k) => v + e[k] * t))) }
  for (let i = 0; i < n; i++) {
    const p = [position[i * 3] * sign, position[i * 3 + 1], position[i * 3 + 2]], N = [normal[i * 3] * sign, normal[i * 3 + 1], normal[i * 3 + 2]], w = R.map((r) => { const l = [r.root, ...r.joints, r.end]; let d = 9; for (let k = 0; k < 4; k++) d = Math.min(d, near(p, l[k], l[k + 1])); return Math.exp(-((d / 0.009) ** 2)) + 1e-9 }), all = w.reduce((a, b) => a + b, 0)
    w.forEach((v, k) => { ray[i * 4 + k] = v / all })
    const best = R[w.indexOf(Math.max(...w))]
    for (let j = 0; j < 3; j++) { const d = Math.hypot(...sub(p, best.joints[j])); spot[i * 4 + j] = Math.exp(-((Math.max(0, d - 0.006) / SIZE[j]) ** 2)) * ss(-0.1, 0.55, dot(N, best.backs[Math.min(2, j)])) }
    spot[i * 4 + 3] = ss(0.004, 0.013, dot(sub(p, best.joints[0]), unit(sub(best.joints[1], best.joints[0]))))
  }
  return { ray, spot }
}
/** How far the fingers of a pose are bent, 0 to 1 each. `bent`: knuckle, middle, outer joint, for each of the four fingers in turn. `lift`: how much its tendon stands out. */
export function createFlex(data) {
  const hinges = rays(data).map((r) => r.hinge)
  return (bones, side, out = { bent: [0, 1, 2].map(() => new Float32Array(4)), lift: new Float32Array(4) }) => {
    const m = side === 'left' ? -1 : 1
    FINGERS.forEach((f, i) => { for (let j = 0; j < 3; j++) { const q = bones[f + (j + 1)].q, h = hinges[i][j], s = q.w < 0 ? -1 : 1, a = 2 * Math.atan2((q.x * h[0] + q.y * m * h[1] + q.z * m * h[2]) * s, q.w * s) * 57.29578; out.bent[j][i] = ss(SHOWS[j][0], SHOWS[j][1], a); if (!j) out.lift[i] = ss(LIFTED[0], LIFTED[1], a) } })
    return out
  }
}

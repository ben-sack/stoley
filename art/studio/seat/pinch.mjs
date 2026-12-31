// Finds how thumb and index finger hold each knob of the STOLEY-01 and writes grips.json for seat.mjs: the whole hand open over the knob, and closed on it at a few angles of one turn.
//   node art/studio/seat/pinch.mjs [part of a name]
// The skin that touches is the point of the fingertip nearest to the knob's axis. It has to lie on the knob's side, as wide as the knob is there, the two facing each other.
import fs from 'fs'
import { execFile } from 'child_process'
import { fileURLToPath } from 'url'
import * as THREE from 'three'
import { data } from './arm.mjs'
import { box, names, outline } from './box.mjs'
import { createHands, seated } from './hand.mjs'
import { SEATS, KNOBS } from './rests.mjs'
import { sight } from './sight.mjs'
const { targetOf } = await import('./seat.mjs')
const json = (f) => JSON.parse(fs.readFileSync(new URL(f, import.meta.url))), tips = json('tips.json'), H = createHands(data, tips), rests = json('rests.json'), file = new URL('grips.json', import.meta.url)
export const TURNS = [-28, -14, 0, 14, 28]
const V = (a) => new THREE.Vector3(...a), hinge = (x) => Math.max(0, x), N = V(data.palm), RAD = Math.PI / 180, seat = seated(SEATS.desk)

function solve(A, b) { const n = b.length, m = A.map((r, i) => [...r, b[i]]); for (let i = 0; i < n; i++) { let p = i; for (let r = i + 1; r < n; r++) if (Math.abs(m[r][i]) > Math.abs(m[p][i])) p = r; [m[i], m[p]] = [m[p], m[i]]; for (let r = i + 1; r < n; r++) { const k = m[r][i] / m[i][i]; if (k) for (let c = i; c <= n; c++) m[r][c] -= k * m[i][c] } } const x = Array(n); for (let i = n - 1; i >= 0; i--) { let s = m[i][n]; for (let c = i + 1; c < n; c++) s -= m[i][c] * x[c]; x[i] = s / m[i][i] } return x }
/** Least squares with a little damping. */
function least(f, x, rounds = 60) {
  let r = f(x), c = r.reduce((a, v) => a + v * v, 0), damp = 1e-2
  for (let n = 0; n < rounds; n++) {
    const J = x.map((_, i) => { const h = SCALE[i] * 1e-3, y = x.slice(); y[i] += h; return f(y).map((v, k) => (v - r[k]) / h) }), A = J.map((a) => J.map((b) => a.reduce((s, v, k) => s + v * b[k], 0))), g = J.map((a) => -a.reduce((s, v, k) => s + v * r[k], 0)); let won = false
    for (let t = 0; t < 7 && !won; t++) { const d = solve(A.map((a, i) => a.map((v, j) => (i === j ? v * (1 + damp) + 1e-9 : v))), g), y = x.map((v, i) => v + d[i]), q = f(y), e = q.reduce((a, v) => a + v * v, 0); if (e < c) { won = true; const gain = c - e; x = y; r = q; c = e; damp = Math.max(1e-6, damp / 4); if (gain < c * 1e-6) return { x, c } } else damp *= 5 }
    if (!won) break
  }
  return { x, c }
}
// what is solved for: wrist 0-5, index 6-9, thumb 10-13, the other three fingers' knuckles 14-16, the way the pinch lies 17
const SCALE = [0.01, 0.01, 0.01, 5, 5, 5, 5, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10]
const NEAR = { index: [0, 32, 34, 20], thumb: [0, 0, 0, 14] }
function full(x, home) {
  const s = home.slice(); for (let i = 0; i < 6; i++) s[i] = x[i]; for (let i = 0; i < 4; i++) s[6 + i] = x[6 + i]
  for (let i = 0; i < 3; i++) { s[22 + i] = home[22 + i] + x[10 + i]; s[25 + i] = home[25 + i] + x[13] * H.thumb[i]; s[28 + i] = home[28 + i] + 0.7 * x[13] * H.thumb[i] }
  for (let f = 0; f < 3; f++) { s[11 + f * 4] = home[11 + f * 4] + x[14 + f]; s[12 + f * 4] = home[12 + f * 4] + 0.6 * x[14 + f]; s[13 + f * 4] = home[13 + f * 4] + 0.3 * x[14 + f] } return s
}
function fit(name) {
  const node = box.getObjectByName(name), t = targetOf(node), R = outline(node), side = t.position[2] > -0.05 ? 'right' : 'left', home = rests.desk[side], out = side === 'left' ? -1 : 1
  const P = seat.toHand(t.position, side), up = seat.wayToHand(t.up, side), far = seat.wayToHand([t.up[1], -t.up[0], 0], side), over = seat.wayToHand([0, 0, 1], side).multiplyScalar(out), Y = V([0, 1, 0]), tall = R.length / 2000, wide = R[8] || R[10], deep = Math.min(0.0055, tall * 0.5)
  const knobs = KNOBS.map(([x, z, top, r]) => ({ p: seat.toHand([x, top, z], side), r })), own = knobs.reduce((a, k) => (k.p.distanceTo(P) < a.p.distanceTo(P) ? k : a))
  const face = P.clone().addScaledVector(up, -tall), away = (l) => far.clone().multiplyScalar(Math.cos(l * RAD)).addScaledVector(over, Math.sin(l * RAD)), v = V([0, 0, 0])
  // what his eyes see of it: the way from them to the middle and the near half of the knob's top stays free of the hand
  const eye = seat.toHand(SEATS.desk.eyes[0], side), seen = [[0, 0], [-0.7, 0], [0, 0.6], [0, -0.6]].map(([a, b]) => P.clone().addScaledVector(far, a * wide).addScaledVector(over, b * wide))
  const nearest = (a, b, c, d) => { const u = b.clone().sub(a), w = d.clone().sub(c), r = a.clone().sub(c), A = u.dot(u), B = u.dot(w), C = w.dot(w), D = u.dot(r), E = w.dot(r), q = A * C - B * B; let m = q > 1e-12 ? (B * E - C * D) / q : 0; m = Math.max(0, Math.min(1, m)); let n = Math.max(0, Math.min(1, (B * m + E) / C)); m = Math.max(0, Math.min(1, (B * n - D) / A)); return a.clone().addScaledVector(u, m).distanceTo(c.clone().addScaledVector(w, n)) }
  const see = side === 'left' ? 2 : 1, free = side === 'left' ? 1.3 : 1, shows = []      // the small knobs hide behind a hand more easily: there it may leave its usual place further
  /** `turn`: degrees the pinch has gone round, `open` how far the fingers stand off, `rise` how much higher, metres. */
  const cost = ({ turn = 0, open = 0, rise = 0, from = null, lie = null }) => (x) => {
    const s = full(x, home), a = (lie ?? x[17]) - turn, r = []
    for (const [f, d] of [['f2', away(a)], ['f1', away(a + 180)]]) {
      const got = H.touch(s, d, [f])[f].sub(P).addScaledVector(up, deep - rise), side_ = v.crossVectors(up, d).clone()
      r.push((got.dot(d) - (wide - 0.0003 + open)) / 0.00008, got.dot(up) / 0.0008, got.dot(side_) / 0.0008)
      // the pad, not the tip's edge, lies on the knob
      const q = H.turned(s), b = H.joints(s, [f]), n = N.clone().applyQuaternion(b[f + 3]).applyQuaternion(b[f + 2]).applyQuaternion(b[f + 1]).applyQuaternion(q); if (f === 'f2') r.push((1 - n.dot(d.clone().negate())) * 1.6)
      // the finger beside the knob or well over it, never on its top
      const c = H.chain(s, f), end = got.clone().add(P).addScaledVector(up, rise - deep); for (const k of [0, 0.35, 0.7, 1]) for (const [A, B, w] of [[c[1], c[2], 0.0085], [c[2], end, 0.0075]]) { const p = A.clone().lerp(B, k * (B === end ? 0.7 : 1)).sub(P), h = p.dot(up), ρ = p.clone().addScaledVector(up, -h).length(); r.push(hinge(Math.min(wide + w + 0.0005 - ρ, w + 0.004 - h)) / 0.001) }
    }
    // the rest of the hand clear of the machine
    const low = H.touch(s, Y, ['f3', 'f4', 'f5']); for (const f of ['f3', 'f4', 'f5']) { const h = low[f].clone().sub(face).dot(up); r.push(hinge(0.009 - h) / 0.0012, hinge(h - 0.03) / 0.006) }
    let palm = 0; for (const p of H.under(s)) { const h = p.clone().sub(face).dot(up); palm = Math.max(palm, 0.005 - h); for (const k of knobs) if (k !== own && Math.hypot(p.x - k.p.x, p.z - k.p.z) < k.r + 0.004) palm = Math.max(palm, k.p.y + 0.003 - p.y) } r.push(palm / 0.001)
    const wrist = V(x.slice(0, 3)), I = H.chain(s, 'f2'), T = H.chain(s, 'f1'), M = H.chain(s, 'f3'), parts = [[wrist, I[0], 0.017], [wrist, M[0], 0.017], [I[0], I[1], 0.0105], [I[1], I[2], 0.009], [M[0], M[1], 0.01], [M[1], M[2], 0.009], [T[0], T[1], 0.013], [T[1], T[2], 0.0105], [wrist, T[1], 0.015], [I[0], T[1], 0.012], [I[0], T[0], 0.014], [I[0].clone().lerp(I[1], 0.5), T[1], 0.007]]
    seen.forEach((q, i) => { let most = 0; for (const [a, b, w] of parts) most = Math.max(most, w + 0.001 - nearest(eye, q, a, b)); shows[i] = most; r.push(most * see / (i ? 0.006 : 0.0025)) })
    // a hand as people have it
    const calm = -70 * (x[0] - home[0]); r.push((x[3] - home[3] - Math.max(-16, Math.min(16, calm))) / 14 / free, (x[4] + 4) / 14 / free, (x[5] - home[5]) / 12 / free)
    NEAR.index.forEach((n, i) => r.push((x[6 + i] - n) / [7, 14, 14, 12][i])); NEAR.thumb.forEach((n, i) => r.push((x[10 + i] - n) / 16)); for (let i = 14; i < 17; i++) r.push((x[i] - 12) / 12); r.push((x[17] - 62) / 22 / free)
    for (const [i, lo, hi] of [[7, 0, 80], [8, 4, 95], [9, 0, 60], [13, -25, 60]]) r.push(hinge(lo - x[i]) / 2, hinge(x[i] - hi) / 2)
    if (from) for (let i = 0; i < 17; i++) r.push((x[i] - from[i]) / [0.007, 0.007, 0.007, 11, 11, 9, 9, 13, 13, 13, 13, 13, 13, 13, 4, 4, 4][i])
    return r
  }
  let best = null
  for (const lie of [10, 45, 85]) for (const pitch of [-5, -25]) for (const wide_ of [0.03, 0.07]) {
    const thumb = 10
    const x0 = [P.x + wide_, P.y + 0.055, P.z + 0.125, home[3], pitch, home[5], ...NEAR.index, thumb, 0, 0, 14, 12, 12, 12, lie], got = least(cost({}), x0); if (!best || got.c < best.c) best = got
  }
  const lie = best.x[17], at = (o, x = best.x) => least(cost({ lie, from: best.x, ...o }), x), T = {}; T[0] = best
  for (const way of [1, -1]) { let x = best.x; for (const turn of TURNS.filter((n) => n * way > 0).sort((a, b) => Math.abs(a) - Math.abs(b))) { T[turn] = at({ turn }, x); x = T[turn].x } }
  const open = at({ open: 0.0065, rise: 0.004 })
  const hid = TURNS.map((n) => { cost({ turn: n, lie })(T[n].x); return shows.map((m) => (m * 1000).toFixed(0)).join('/') }).join(' ')
  console.log(name, 'seen', TURNS.map((n) => (100 * sight(name, full(T[n].x, home))).toFixed(0)).join(' '), 'hidden mm', hid, side, 'radius', (wide * 1000).toFixed(1), 'lies', lie.toFixed(0), 'cost', TURNS.map((n) => T[n].c.toFixed(1)).join(' '), 'open', open.c.toFixed(1), '| wrist', best.x.slice(3, 6).map((n) => n.toFixed(0)).join(' '), 'index', best.x.slice(6, 10).map((n) => n.toFixed(0)).join(' '), 'thumb', best.x.slice(10, 14).map((n) => n.toFixed(0)).join(' '), 'others', best.x.slice(14, 17).map((n) => n.toFixed(0)).join(' '))
  const tidy = (x) => full(x, home).map((n, i) => +n.toFixed(i < 3 ? 5 : 2)); return { lie: +lie.toFixed(1), open: tidy(open.x), turns: TURNS.map((n) => tidy(T[n].x)) }
}
if (process.argv[2] === '--one') { const x = fit(process.argv[3]); process.stdout.write('\n#' + JSON.stringify(x)) } else {
  const out = fs.existsSync(file) ? json('grips.json') : {}
  await Promise.all(names.filter((n) => n.includes(process.argv[2] ?? '')).map((n) => new Promise((ok, no) => execFile(process.execPath, [fileURLToPath(import.meta.url), '--one', n], { maxBuffer: 1e8 }, (e, o) => { if (e) return no(e); const [log, x] = o.split('\n#'); console.log(log.split('\n').filter((l) => !/texture/.test(l)).join('\n')); out[n] = JSON.parse(x); ok() }))))
  fs.writeFileSync(file, '{\n' + names.filter((n) => out[n]).map((n) => ` ${JSON.stringify(n)}: ${JSON.stringify(out[n])}`).join(',\n') + '\n}\n')
}

// Fits the right hand round the remote and writes the result into poses.json: where the remote lies in the hand, `grip` with the thumb just above the keys, `press` with the thumb on one.
//   node art/studio/seat/grip.mjs [tries]
import fs from 'fs'
import * as THREE from 'three'
import { data, rest, owner } from './arm.mjs'
const file = new URL('poses.json', import.meta.url), P = JSON.parse(fs.readFileSync(file)), V = (a) => new THREE.Vector3(...a), RAD = Math.PI / 180, FINGERS = ['f2', 'f3', 'f4', 'f5']
const S = V(data.side), F = V(data.fwd), N = V(data.palm), plain = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(V([-1, 0, 0]), V([0, 0, -1]), V([0, -1, 0])).multiply(new THREE.Matrix4().makeBasis(S, F, N).transpose()))
const H = Object.fromEntries(data.bones.map((b) => [b.name, V(b.head)])), curl = {}; for (const f of FINGERS) for (const j of [1, 2, 3]) { const q = data.hands.right.poses.rest[f + j]; curl[f + j] = f + j === 'f21' ? S : V(q.slice(0, 3)).normalize() }
// every third skin point, by the bone that carries it; the palm only where it can meet the remote
const groups = {}; owner.forEach((o, i) => { if (i % 3 || !/^(f\d|hand)/.test(o)) return; const p = V(rest.right.slice(i * 3, i * 3 + 3)); (groups[o] ??= []).push(p) })
const pulp = groups.f13.filter((p) => p.clone().sub(H.f13).dot(H.f13.clone().sub(H.f12).normalize()) > 0.012)
const HALF = [0.021, 0.0075, 0.074], ROUND = 0.0026
const box = (p) => { const d = [Math.abs(p.x) - HALF[0] + ROUND, Math.abs(p.y) - HALF[1] + ROUND, Math.abs(p.z) - HALF[2] + ROUND]; return Math.hypot(...d.map((x) => Math.max(0, x))) + Math.min(0, Math.max(...d)) - ROUND }
// x: remote place 3 (cm), turn 3 (10 deg), fingers 16 (10 deg), thumb 9 (10 deg)
function pose(x) {
  const q = {}; FINGERS.forEach((f, i) => { const b = x.slice(6 + i * 4, 10 + i * 4); [1, 2, 3].forEach((j) => { q[f + j] = new THREE.Quaternion().setFromAxisAngle(curl[f + j], b[j] * 10 * RAD); if (j === 1) q[f + 1].premultiply(new THREE.Quaternion().setFromAxisAngle(N, b[0] * 10 * RAD)) }) })
  for (let j = 0; j < 3; j++) { const [a, b, c] = x.slice(22 + j * 3, 25 + j * 3), r = S.clone().multiplyScalar(a).addScaledVector(F, b).addScaledVector(N, c), l = r.length(); q['f1' + (j + 1)] = new THREE.Quaternion().setFromAxisAngle(l ? r.divideScalar(l) : S, l * 10 * RAD) }
  const M = { hand: new THREE.Matrix4().makeRotationFromQuaternion(plain) }; for (const f of ['f1', ...FINGERS]) for (const j of [1, 2, 3]) { const up = j === 1 ? 'hand' : f + (j - 1); M[f + j] = M[up].clone().multiply(new THREE.Matrix4().compose(H[f + j].clone().sub(H[up]), q[f + j], V([1, 1, 1]))) }
  return M
}
const inv = new THREE.Matrix4(), p_ = new THREE.Vector3(), place = (x) => new THREE.Matrix4().compose(V(x.slice(0, 3).map((v) => v / 100)), new THREE.Quaternion().setFromEuler(new THREE.Euler(...x.slice(3, 6).map((v) => v * 10 * RAD), 'YXZ')), V([1, 1, 1]))
function near(M, back, name, pts = groups[name]) { const m = back.clone().multiply(M[name]), h = H[name]; let low = 9, at = null; for (const p of pts) { p_.copy(p).sub(h).applyMatrix4(m); const d = box(p_); if (d < low) { low = d; at = p_.clone() } } return { d: low * 1000, at } }
const want = { f23: 0, f33: 0, f43: 0, f53: 0, f32: 0, f42: 0, f52: 0, hand: 0 }
/** The thumb's key: a little ahead of its middle, on the upper face. gap in mm. */
function cost(x, x0, gap, stiff) {
  const M = pose(x), back = inv.copy(place(x)).invert().clone(); let c = 0
  for (const n of Object.keys(groups)) { const { d } = near(M, back, n), into = Math.max(0, -d - 0.3); c += 6 * into * into; if (n in want && d > 0) c += (n[2] === '3' || n === 'hand' ? 0.5 : 0.12) * d * d }
  const t = near(M, back, 'f13', pulp), tip = p_.copy(pulp.reduce((a, p) => a.add(p), V([0, 0, 0])).multiplyScalar(1 / pulp.length)).sub(H.f13).applyMatrix4(back.multiply(M.f13)).clone()
  c += 4 * (t.d - gap) ** 2 + 0.05 * ((tip.x * 1000) ** 2 + (tip.z * 1000 + 8) ** 2) + 0.4 * Math.max(0, 14 + gap - tip.y * 1000) ** 2
  // bent the way joints bend: fingers 5 to 95 degrees, the thumb's outer joints hardly to the side
  FINGERS.forEach((f, i) => { for (let j = 1; j < 4; j++) { const b = x[6 + i * 4 + j]; c += 30 * (Math.max(0, 0.5 - b) ** 2 + Math.max(0, b - (j === 2 ? 9.5 : j === 1 ? 8 : 6)) ** 2) } c += 6 * Math.max(0, Math.abs(x[6 + i * 4]) - 0.8) ** 2 })
  // neighbours bend alike, and the last joint follows the middle one
  for (let i = 0; i < 4; i++) { c += 3 * (x[9 + i * 4] - 0.6 * x[8 + i * 4]) ** 2; if (i < 3) for (let j = 1; j < 3; j++) c += 2.5 * (x[6 + i * 4 + j] - x[10 + i * 4 + j]) ** 2 }
  c += 8 * (x[26] ** 2 + x[27] ** 2 + x[29] ** 2 + x[30] ** 2) + 20 * (Math.max(0, -x[25] - 2) ** 2 + Math.max(0, x[25] - 5) ** 2 + Math.max(0, -x[28] - 1) ** 2 + Math.max(0, x[28] - 6) ** 2)
  return c + stiff * x.reduce((s, v, i) => s + (v - x0[i]) ** 2, 0)
}
let seed = 7; const rnd = () => { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296 }, gauss = () => Math.sqrt(-2 * Math.log(rnd() + 1e-12)) * Math.cos(2 * Math.PI * rnd())
function search(x0, gap, stiff, free, tries) {
  let x = x0.slice(), best = cost(x, x0, gap, stiff), step = 0.6
  for (let k = 0; k < tries; k++) { const y = x.slice(), one = rnd() < 0.5; if (one) { const i = free[Math.floor(rnd() * free.length)]; y[i] += gauss() * step * 2 } else for (const i of free) y[i] += gauss() * step * 0.5; const c = cost(y, x0, gap, stiff); if (c < best) { best = c; x = y; step = Math.min(1, step * 1.5) } else step = Math.max(0.003, step * 0.985) }
  return { x, best }
}
const tries = +(process.argv[2] ?? 5000), all = Array.from({ length: 31 }, (_, i) => i), thumb = all.slice(22)
const start = [-0.5, -3.4, -9.5, 0, 0, 15, 0, 3, 4, 2.5, 0, 3.6, 4.6, 2.8, 0, 4.2, 5, 2.8, 0, 4.6, 5, 2.8, 2, -2, 1, 1, 0, 0, 1.5, 0, 0]
let won = null; for (const [i, turn, up, side] of [[0, 15, 2, 1], [1, 16.5, 3, -2], [2, 14, 1, 3]]) { const x0 = start.slice(); x0[5] = turn; x0[22] = up; x0[24] = side; const r = search(x0, 4, 0.15, all, tries); console.log('start', i, 'cost', r.best.toFixed(1)); if (!won || r.best < won.best) won = r }
const down = search(won.x, 0, 0.05, thumb, tries), r1 = (v) => Math.round(v * 100) / 10, say = (x) => { const M = pose(x), b = place(x).invert(); return Object.keys(groups).sort().map((n) => `${n} ${near(M, b, n).d.toFixed(1)}`).join('  ') }
console.log('grip  mm:', say(won.x)); console.log('press mm:', say(down.x))
const named = (x) => ({ f1: [0, 1, 2].map((j) => x.slice(22 + j * 3, 25 + j * 3).map(r1)), ...Object.fromEntries(FINGERS.map((f, i) => [f, x.slice(6 + i * 4, 10 + i * 4).map(r1)])) })
P.fingers.grip = named(won.x); P.fingers.press = named(down.x); P.remote = { at: won.x.slice(0, 3).map((v) => +(v / 100).toFixed(4)), turn: won.x.slice(3, 6).map(r1) }
fs.writeFileSync(file, JSON.stringify(P, null, 1).replace(/\[\s+([^[\]]*?)\s+\]/g, (_, a) => '[' + a.replace(/\s+/g, ' ') + ']') + '\n'); console.log(JSON.stringify(P.remote), JSON.stringify(P.fingers.grip), JSON.stringify(P.fingers.press))

// How much of a knob's top his eyes see past the real skin of the hand that holds it.
import * as THREE from 'three'
import { data, points, faces } from './arm.mjs'
import { box, outline } from './box.mjs'
import { createHands, seated } from './hand.mjs'
import { SEATS } from './rests.mjs'
import fs from 'fs'
const { targetOf } = await import('./seat.mjs')
const seat = seated(SEATS.desk), H = createHands(data, JSON.parse(fs.readFileSync(new URL('tips.json', import.meta.url)))), eye = new THREE.Vector3(...SEATS.desk.eyes[0])
/** Share of the top in sight, 0 to 1, for the whole hand `s`. */
export function sight(name, s) {
  const node = box.getObjectByName(name), t = targetOf(node), R = outline(node), wide = R[8] || R[10], side = t.position[2] > -0.05 ? 'right' : 'left', got = points(H.pose(s, side, seat), side), P = got.arm, F = faces[side]
  const up = new THREE.Vector3(...t.up), far = new THREE.Vector3(t.up[1], -t.up[0], 0), over = new THREE.Vector3(0, 0, 1), top = new THREE.Vector3(...t.position), dots = []
  for (let i = -4; i <= 4; i++) for (let j = -4; j <= 4; j++) if (i * i + j * j <= 17) dots.push(top.clone().addScaledVector(far, i / 4.2 * wide).addScaledVector(over, j / 4.2 * wide).addScaledVector(up, 0.0003))
  // on the plane through the knob, seen from the eyes
  const ahead = top.clone().sub(eye), z = ahead.length(); ahead.divideScalar(z); const x = new THREE.Vector3().crossVectors(ahead, over).normalize(), y = new THREE.Vector3().crossVectors(x, ahead), v = new THREE.Vector3(), flat = (p) => { v.copy(p).sub(eye); const d = v.dot(ahead); return [v.dot(x) / d * z, v.dot(y) / d * z, d] }
  const D = dots.map(flat), hid = new Uint8Array(D.length), n = P.length / 3, Q = new Float32Array(n * 3); for (let i = 0; i < n; i++) Q.set(flat(v.fromArray(P, i * 3).clone()), i * 3)
  for (let i = 0; i < F.length; i += 3) {
    const [a, b, c] = [F[i] * 3, F[i + 1] * 3, F[i + 2] * 3], ax = Q[a], ay = Q[a + 1], bx = Q[b], by = Q[b + 1], cx = Q[c], cy = Q[c + 1], m = wide * 1.1
    if ((ax > m && bx > m && cx > m) || (ax < -m && bx < -m && cx < -m) || (ay > m && by > m && cy > m) || (ay < -m && by < -m && cy < -m)) continue
    const A = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax); if (!A) continue
    D.forEach(([px, py, d], k) => { if (hid[k]) return; const u = ((px - ax) * (cy - ay) - (py - ay) * (cx - ax)) / A, w = ((bx - ax) * (py - ay) - (by - ay) * (px - ax)) / A; if (u >= 0 && w >= 0 && u + w <= 1 && Q[a + 2] * (1 - u - w) + Q[b + 2] * u + Q[c + 2] * w < d) hid[k] = 1 })
  }
  return 1 - hid.reduce((a, b) => a + b, 0) / D.length
}
if (process.argv[1]?.endsWith('sight.mjs')) { const G = JSON.parse(fs.readFileSync(new URL(process.argv[2] ?? 'grips.json', import.meta.url))); for (const n in G) console.log(n.padEnd(14), [...G[n].turns, G[n].open].map((s) => (sight(n, s) * 100).toFixed(0).padStart(4)).join('')) }

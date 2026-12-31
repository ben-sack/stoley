// Finds whole-hand poses for the resting places in rests.mjs and writes rests.json: every fingertip where it belongs, each joint as near to a relaxed hand's bend as that allows.
//   node art/studio/seat/fit.mjs [part of a name]
import fs from 'fs'
import { execFile } from 'child_process'
import { fileURLToPath } from 'url'
import * as THREE from 'three'
import { data, rest, owner } from './arm.mjs'
import { createHands, seated, DIGITS } from './hand.mjs'
import { SEATS, RESTS, RELAXED } from './rests.mjs'
const tips = JSON.parse(fs.readFileSync(new URL('tips.json', import.meta.url))), H = createHands(data, tips), file = new URL('rests.json', import.meta.url), out = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file)) : {}, V = (a) => new THREE.Vector3(...a)
// the underside of palm and heel, which must stay clear of what lies below
const palm = [], dot = (p, a) => p[0] * a[0] + p[1] * a[1] + p[2] * a[2]; owner.forEach((o, i) => { if (o === 'hand' || o === 'cuff') { const p = Array.from(rest.right.slice(i * 3, i * 3 + 3)); if (dot(p, data.palm) > 0.012 && i % 6 === 0) palm.push(V(p)) } })
let seed = 11; const rnd = () => { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296 }, gauss = () => Math.sqrt(-2 * Math.log(rnd() + 1e-12)) * Math.cos(2 * Math.PI * rnd())
const SIZE = [0.004, 0.004, 0.004, 3, 3, 3, ...Array(4).fill([2, 5, 5, 4]).flat(), ...Array(9).fill(4)], sq = (x) => x * x, hinge = (x) => Math.max(0, x) ** 2
function fit(name, side, r) {
  const seat = seated(SEATS[r.seat]), h = r[side], eyes = SEATS[r.seat].eyes.map((e) => seat.toHand(e, side)), up = seat.wayToHand([0, 1, 0], side), want = DIGITS.map((f, i) => { const [x, z, y, loose, slack] = h.tips[i]; return { f, p: seat.toHand([x, y, z], side), loose: loose ?? 0.006, slack: slack ?? r.slack } }), along = seat.wayToHand([1, 0, 0], side), across = seat.wayToHand([0, 0, 1], side)
  const like = [...RELAXED.slice()]; for (const [k, v] of Object.entries(h.like ?? {})) like[k] += v
  const w = seat.toHand(h.wrist, side), start = [w.x, w.y, w.z, h.yaw, h.pitch, h.roll, ...like]
  const line = (x) => seat.toHand([x, 0, 0], side).dot(along), [near, far] = (r.far ?? [0, 0]).map(line)      // tips stay between these, away from him
  function cost(s) {
    const T = H.touch(s, up); let c = 0
    for (const { f, p, loose, slack } of want) { const d = T[f].clone().sub(p); c += sq(d.dot(across) / slack) + sq(d.dot(along) / loose) + 1.5 * sq(d.y / 0.0007); if (r.far) c += hinge((T[f].dot(along) - far) / 0.0007) + hinge((near - T[f].dot(along)) / 0.0007) }
    c += sq((s[0] - w.x) / 0.02) + sq((s[1] - w.y) / 0.007) + sq((s[2] - w.z) / 0.02) + sq((s[3] - h.yaw) / (h.stiff ?? 3)) + sq((s[4] - h.pitch) / 4) + sq((s[5] - h.roll) / 2)
    for (let i = 0; i < 4; i++) { const k = 6 + i * 4; c += sq((s[k] - like[k - 6]) / 2.5) + sq((s[k + 1] - like[k - 5]) / 7) + sq((s[k + 2] - like[k - 4]) / 8) + sq((s[k + 3] - 0.5 * s[k + 2]) / 4) + 0.5 * hinge(-s[k + 3]) + 0.5 * hinge(4 - s[k + 2]) }
    for (let i = 22; i < 31; i++) c += sq((s[i] - like[i - 6]) / ([23, 24, 26, 27, 29, 30].includes(i) && i > 24 ? 3 : 9))
    // from the page's eyes the two outer segments of the three long fingers are seen: as long as `show` on the picture, going on in the direction of the first one
    for (const f of ['f2', 'f3', 'f4']) { const [a, b, d] = H.chain(s, f); for (const e of eyes) { const ray = d.clone().sub(e).normalize(), flat = (x) => x.addScaledVector(ray, -x.dot(ray)), way = flat(d.clone().sub(a)).normalize(); c += 2 * hinge(((h.show ?? r.show)[0] - flat(d.clone().sub(b)).dot(way)) / 0.0015) + 2 * hinge(((h.show ?? r.show)[1] - flat(T[f].clone().sub(d)).dot(way)) / 0.0015) } }
    const q = H.turned(s), v = V([0, 0, 0]); let low = 9; for (const p of palm) low = Math.min(low, v.copy(p).applyQuaternion(q).y); c += 4 * hinge((h.heel - (low + s[1])) / 0.001)
    return c
  }
  let won = null
  for (let go = 0; go < 4; go++) {
    let x = start.map((v, i) => v + (go ? gauss() * SIZE[i] : 0)), best = cost(x), step = 1
    for (let k = 0; k < 9000; k++) { const y = x.slice(); if (rnd() < 0.6) { const n = 1 + Math.floor(rnd() * 3); for (let j = 0; j < n; j++) { const i = Math.floor(rnd() * 31); y[i] += gauss() * SIZE[i] * step * 1.5 } } else y.forEach((_, i) => { y[i] += gauss() * SIZE[i] * step * 0.35 }); const c = cost(y); if (c < best) { best = c; x = y; step = Math.min(1.5, step * 1.3) } else step = Math.max(0.004, step * 0.99) }
    if (!won || best < won.best) won = { best, x }
  }
  const T = H.touch(won.x, up), miss = want.map(({ f, p }) => { const d = T[f].clone().sub(p); return [d.dot(across), d.dot(along), d.y].map((v) => (v * 1000).toFixed(1)).join('/') })
  console.log(name, side, 'cost', won.best.toFixed(1), '| off mm (across/along/up)', miss.join('  '), '| wrist', won.x.slice(3, 6).map((v) => v.toFixed(0)).join(' '), '| bend', [0, 1, 2, 3].map((i) => won.x.slice(6 + i * 4, 10 + i * 4).map((v) => v.toFixed(0)).join(',')).join('  '), '| thumb', won.x.slice(22).map((v) => v.toFixed(0)).join(','))
  return won.x.map((v, i) => +v.toFixed(i < 3 ? 5 : 2))
}
// every hand in a process of its own, all at the same time
if (process.argv[2] === '--one') { const [name, side] = process.argv.slice(3), x = fit(name, side, RESTS[name]); process.stdout.write('\n#' + JSON.stringify(x)) } else {
  const all = Object.keys(RESTS).filter((n) => n.includes(process.argv[2] ?? '')).flatMap((n) => ['left', 'right'].map((side) => [n, side]))
  await Promise.all(all.map(([n, side]) => new Promise((ok, no) => execFile(process.execPath, [fileURLToPath(import.meta.url), '--one', n, side], (e, o) => { if (e) return no(e); const [log, x] = o.split('\n#'); console.log(log); (out[n] ??= { seat: RESTS[n].seat })[side] = JSON.parse(x); ok() }))))
  fs.writeFileSync(file, '{\n' + Object.entries(out).map(([k, v]) => ` ${JSON.stringify(k)}: ${JSON.stringify({ seat: v.seat, left: v.left, right: v.right })}`).join(',\n') + '\n}\n')
}

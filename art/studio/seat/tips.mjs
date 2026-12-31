// Writes tips.json, for seat.mjs. `round`, for the shadow: the middle of the flesh at tip, middle joint and knuckle of each finger, as an offset from the bones' own points, and its radius. The rest: for each finger the skin points of its end that can touch something first, in the arm model's own frame, and how much of it the last bone moves (the bone before it does the rest). The thumb also has its side edge, on which it plays a key.
//   node art/studio/seat/tips.mjs
import fs from 'fs'
import { data, rest, owner, share } from './arm.mjs'
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], sum = (...p) => [0, 1, 2].map((i) => p.reduce((s, [v, k]) => s + v[i] * k, 0)), out = {}
for (const f of ['f1', 'f2', 'f3', 'f4', 'f5']) {
  const P = [], pick = new Set(); owner.forEach((o, i) => { if (o === f + 3) P.push([...rest.right.slice(i * 3, i * 3 + 3), share(i, f + 3)]) })
  for (let a = -10; a <= 110; a += 8) for (let b = f === 'f1' ? -100 : -40; b <= (f === 'f1' ? 100 : 40); b += 10) { const [c, s, k, l] = [Math.cos(a / 57.2958), Math.sin(a / 57.2958), Math.sin(b / 57.2958), Math.cos(b / 57.2958)], d = sum([data.fwd, c * l], [data.palm, s * l], [data.side, k]); let best = 0; P.forEach((p, i) => { if (dot(p, d) > dot(P[best], d)) best = i }); pick.add(best) }
  out[f] = [...pick].map((i) => P[i].map((x) => +x.toFixed(5))); console.log(f, pick.size, 'of', P.length)
}
// the underside of the palm and of the thumb's two inner bones, a point every 9 mm: what has to stay clear of a knob
out.under = {}
for (const bone of ['hand', 'f11', 'f12']) { const cells = {}; owner.forEach((o, i) => { if (o !== bone) return; const p = Array.from(rest.right.slice(i * 3, i * 3 + 3)), low = dot(p, data.palm), k = [data.fwd, data.side].map((a) => Math.round(dot(p, a) / 0.009)).join(); if (!cells[k] || low > cells[k][1]) cells[k] = [p, low] }); out.under[bone] = Object.values(cells).map(([p]) => p.map((x) => +x.toFixed(4))); console.log('under', bone, out.under[bone].length) }
out.round = {}
for (const f of ['f1', 'f2', 'f3', 'f4', 'f5']) {
  const head = (b) => data.bones.find((o) => o.name === b).head, at = f === 'f1' ? [3, 3, 2] : [3, 2, 1], P = []; owner.forEach((o, i) => { if (o.startsWith(f)) P.push(Array.from(rest.right.slice(i * 3, i * 3 + 3))) })
  out.round[f] = at.map((j, k) => {
    const from = head(f + j), d = j === 3 ? sum([from, 1], [head(f + 2), -1]) : sum([head(f + (j + 1)), 1], [from, -1]), l = Math.hypot(...d), u = d.map((x) => x / l), end = Math.max(...P.map((p) => dot(sum([p, 1], [from, -1]), u)))
    // across the finger: one way as level as the palm, the other through it
    const s0 = sum([data.side, 1], [u, -dot(data.side, u)]), sl = Math.hypot(...s0), a = s0.map((x) => x / sl), b = [u[1] * a[2] - u[2] * a[1], u[2] * a[0] - u[0] * a[2], u[0] * a[1] - u[1] * a[0]]
    let along = k ? (j === 1 ? 0.004 : 0) : end - 0.009, r = 0, m = from
    const near = P.map((p) => sum([p, 1], [from, -1])).filter((p) => Math.abs(dot(p, u) - along) < 0.0035), span = (w) => { const v = near.map((p) => dot(p, w)); return [Math.min(...v), Math.max(...v)] }, [A, B] = [span(a), span(b)]
    r = (A[1] - A[0] + B[1] - B[0]) / 4; m = sum([u, along], [a, (A[0] + A[1]) / 2], [b, (B[0] + B[1]) / 2]); console.log('round', f, ['tip', 'middle', 'knuckle'][k], near.length, 'points, half', ((A[1] - A[0]) * 500).toFixed(1), 'by', ((B[1] - B[0]) * 500).toFixed(1), 'mm, off the bone', (Math.hypot((A[0] + A[1]) / 2, (B[0] + B[1]) / 2) * 1000).toFixed(1))
    return [...m, r].map((x) => +x.toFixed(4))
  })
}
fs.writeFileSync(new URL('tips.json', import.meta.url), JSON.stringify(out) + '\n')

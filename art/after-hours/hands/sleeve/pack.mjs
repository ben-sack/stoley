// Last step: the settled grids as offsets from the arm's middle line, thinned, with hem and lining. node pack.mjs <work folder> <sleeve.bin>
import fs from 'fs'
import { data } from './runs.mjs'
import { frames, sewing, unpack } from './cloth.mjs'
const [dir, file] = process.argv.slice(2), J = JSON.parse(fs.readFileSync(`${dir}/poses.json`)), cut = sewing(data), AROUND = 40, OUT = 55, UNIT = 5e-6, LINING = 0.05, FOLD = +(process.argv[4] ?? 1.25)
const conj = (q) => [-q[0], -q[1], -q[2], q[3]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], turn = (q, v) => { const t = cross(q, v).map((x) => 2 * x), u = cross(q, t); return [0, 1, 2].map((i) => v[i] + q[3] * t[i] + u[i]) }
const sub = (a, b) => a.map((v, i) => v - b[i]), mix = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k), len = (a) => Math.hypot(...a), unit = (a) => a.map((v) => v / len(a))
const load = (o) => { const name = `${o.side}-${o.name}`, i = JSON.parse(fs.readFileSync(`${dir}/${name}.cloth.json`)), b = fs.readFileSync(`${dir}/${name}.cloth.f32`), f = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), A = i.around
  let G = Array.from({ length: i.rows }, (_, r) => Array.from({ length: A }, (_, c) => [...f.subarray((r * A + c) * 3, (r * A + c) * 3 + 3)]))
  // before every second thread is left out: a light smoothing, so that none of the small creases turns into a jagged one
  const soften = () => { G = G.map((row, r) => row.map((_, c) => { const at = (x, y) => G[Math.min(i.rows - 1, Math.max(0, x))][(y + A) % A]; return [0, 1, 2].map((k) => { const s = (x) => (at(x, c - 1)[k] + 2 * at(x, c)[k] + at(x, c + 1)[k]) / 4; return r ? (s(r - 1) + 2 * s(r) + s(r + 1)) / 4 : s(0) }) })) }; soften(); soften()
  // the folds stand out a little more than they fell, so that they are read on black cloth; hem and overall shape stay
  const fell = G; for (let k = 0; k < 14; k++) soften(); const wide = G; G = fell.map((row, r) => row.map((p, c) => p.map((v, k) => v + (v - wide[r][c][k]) * (FOLD - 1) * Math.min(1, Math.max(0, (r - 5) / 6)))))
  return { ...o, ...i, name: o.name, G } }
const all = J.poses.map(load), n = all[0].rows, cloth = all[0].cloth, RIM = 0.0048, STEPS = [30, 60, 90, 135, 180]
const line = Array.from({ length: 1200 }, (_, i) => -0.05 + i * 0.0005), blur = (at, r, wide) => { if (wide < 0.05) return at(r); let sum = null, w = 0; const far = Math.ceil(wide * 3); for (let i = -far; i <= far; i++) { const q = r + i, k = Math.exp(-0.5 * (i / wide) ** 2), a = at(Math.min(n - 1, Math.max(0, q))); sum = sum ? sum.map((v, e) => v + a[e] * k) : a.map((v) => v * k); w += k } return sum.map((v) => v / w) }
// where each row came to lie along the arm, on average of the four, without going back anywhere
let settled = cloth.map((_, r) => { let sum = 0; for (const o of all) { const L = o.line ??= frames(cut, o.pose, line).rows, m = o.G[r].reduce((a, p) => a.map((v, k) => v + p[k] / o.around), [0, 0, 0]); let best = 0, d = 9; L.forEach(({ p }, i) => { const e = len(sub(p, m)); if (e < d) { d = e; best = i } }); sum += line[best] / all.length } return sum })
// Folds as they settle bend sharply along one thread, by 40 degrees and more in the poses at the deck, and at the elbow the cloth folds back on itself. A mesh this coarse shows that as a bent pipe, and
// breaks the print. So each bend is spread over SOFT metres of cloth, seen from the arm, where nothing shrinks. The cuff is short and stiff and keeps its shape.
// A knit edge never lies in one plane: it comes forward by WAVE metres on the back of the wrist and under it. Seen along its plane it would be a ruled line.
const WAVE = 0.0028, SOFT = +(process.argv[5] ?? 0.011), thread = cloth[1] - cloth[0], wide = cloth.map((c) => (0.15 + 0.85 * Math.min(1, Math.max(0, (c - 0.035) / 0.05))) * SOFT / thread)
settled = settled.map((_, r) => blur((q) => [settled[q]], r, wide[r])[0]); for (let i = 1; i < n; i++) settled[i] = Math.max(settled[i], settled[i - 1] + 0.0008)
for (const o of all) { const F = frames(cut, o.pose, settled).rows, near = o.G.map((row, r) => Array.from({ length: AROUND }, (_, j) => { const x = j * o.around / AROUND, i = Math.floor(x), p = mix(row[i], row[(i + 1) % o.around], x - i); return turn(conj(F[r].q), sub(p, F[r].p)) })); o.own = near.map((row, r) => row.map((_, j) => { const p = blur((q) => near[q][j], r, wide[r]); p[0] -= WAVE * Math.cos(4 * Math.PI * (j / AROUND - 0.82)) * Math.max(0, 1 - cloth[r] / 0.045); return p })); o.world = o.own.map((row, r) => row.map((p) => turn(F[r].q, p).map((v, e) => v + F[r].p[e]))) }
// how long the smoothed cloth is up to each row: the print and the knit are measured along this, so that neither is squeezed
const way = [0]; for (let r = 1; r < n; r++) { let sum = 0; for (const o of all) for (let j = 0; j < AROUND; j++) sum += len(sub(o.world[r][j], o.world[r - 1][j])) / AROUND / all.length; way.push(way[r - 1] + (cloth[r] < 0.0601 ? thread : sum)) }
// the rows that are kept lie evenly along the cloth where it is in sight, and further apart up the arm
let sum = 0; const dense = way.map((w, i) => (i ? sum += (w - way[i - 1]) * (settled[i] < 0.3 ? 1 : 0.4) : 0)), pick = Array.from({ length: OUT }, (_, i) => { const d = i / (OUT - 1) * sum; let r = 0; while (r < n - 2 && dense[r + 1] < d) r++; return r + Math.min(1, (d - dense[r]) / (dense[r + 1] - dense[r])) }), of = (a, r) => { const i = Math.min(n - 2, Math.floor(r)); return a[i] + (a[i + 1] - a[i]) * (r - i) }
const kept = pick.map((r) => of(settled, r))
// from inside to outside: lining, the inner half of the rolled edge, its outer half, cloth. The edge is a round bead as thick as two layers of folded rib, and the cloth curves into it over LONG metres.
const deep = [LINING, 0.02, 0.006], bead = STEPS.toReversed(), LONG = 0.007, s = [...deep.map((d) => kept[0] + d), ...bead.map(() => kept[0]), ...kept], v = [...deep.map((d) => -d - 0.005), ...bead.map((a) => (a > 90 ? -0.002 - (a - 90) / 90 * 0.003 : LONG * (1 - Math.sin(a * Math.PI / 180)) - 0.002)), ...pick.map((r) => of(way, r))].map((x, i) => (i === deep.length + bead.length ? LONG - 0.002 : x)), hang = { right: [], left: [] }, shapes = []
for (const o of all) {
  const out = [], seen = pick.map((r) => { const i = Math.min(n - 2, Math.floor(r)); return o.own[i].map((p, j) => mix(p, o.own[i + 1][j], r - i)) }), T = RIM / 2, puff = (p, h) => { const r = len([0, p[1], p[2]]); return [p[0], p[1] / r * (r + h), p[2] / r * (r + h)] }
  const along = (d, j) => { let i = 0; while (i < OUT - 2 && kept[i + 1] - kept[0] < d) i++; return mix(seen[i][j], seen[i + 1][j], Math.min(1, Math.max(0, (d - kept[i] + kept[0]) / (kept[i + 1] - kept[i])))) }
  deep.forEach((d) => { for (let j = 0; j < AROUND; j++) { const p = along(d, j), k = Math.min(1, Math.max(0, (d - 0.012) / (LINING - 0.012))), r = len([0, p[1], p[2]]), to = r - RIM + (0.019 - r + RIM) * k * k; out.push([p[0] * (1 - k), p[1] / r * to, p[2] / r * to]) } })
  bead.forEach((a) => { const q = a * Math.PI / 180; for (let j = 0; j < AROUND; j++) { const p = puff(along(a > 90 ? 0 : LONG * (1 - Math.sin(q)), j), 0.0007 - T + T * Math.cos(q)); p[0] += a > 90 ? -T * Math.sin(q) : LONG * (1 - Math.sin(q)) - T; out.push(p) } })
  // the cuff is two layers thick: it stands out a little, and ends in a step where it is sewn on
  seen.forEach((row, i) => { const c = of(way, pick[i]); row.forEach((p, j) => { const o = puff(i ? p : along(LONG, j), c < 0.0595 ? 0.0007 : 0); if (!i) o[0] += LONG - T; out.push(o) }) })
  hang[o.side].push(o.round); shapes.push({ side: o.side, name: o.name, points: Int16Array.from(out.flat(), (x) => { const y = Math.round(x / UNIT); if (Math.abs(y) > 32767) throw new Error('too far from the arm: ' + x); return y }) })
}
const round = (x) => +x.toFixed(5); let head = JSON.stringify({ rows: s.length, around: AROUND, unit: UNIT, elbow: data.forearm - 0.02, s: s.map(round), v: v.map(round), hang, shapes: shapes.map(({ side, name }) => ({ side, name })) }); while ((head.length + 4) % 2) head += ' '
const size = Buffer.alloc(4); size.writeUInt32LE(head.length); fs.writeFileSync(file, Buffer.concat([size, Buffer.from(head), ...shapes.map((x) => Buffer.from(x.points.buffer))]))
const b = fs.readFileSync(file), back = unpack(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); console.log(file, b.length, 'bytes;', back.rows, 'rows of', AROUND, '; triangles for both arms', 2 * (back.rows - 1) * AROUND * 2, '; rows at', s.map((x) => x.toFixed(3)).join(' '))

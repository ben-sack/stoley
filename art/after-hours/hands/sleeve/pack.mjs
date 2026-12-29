// Last step: the settled grids as offsets from the arm's middle line, thinned, with hem and lining. node pack.mjs <work folder> <sleeve.bin>
import fs from 'fs'
import { data } from './runs.mjs'
import { frames, sewing, unpack } from './cloth.mjs'
const [dir, file] = process.argv.slice(2), J = JSON.parse(fs.readFileSync(`${dir}/poses.json`)), cut = sewing(data), AROUND = 44, UNIT = 5e-6, LINING = 0.05, FOLD = +(process.argv[4] ?? 1.25)
const conj = (q) => [-q[0], -q[1], -q[2], q[3]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], turn = (q, v) => { const t = cross(q, v).map((x) => 2 * x), u = cross(q, t); return [0, 1, 2].map((i) => v[i] + q[3] * t[i] + u[i]) }
const sub = (a, b) => a.map((v, i) => v - b[i]), mix = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k), len = (a) => Math.hypot(...a), unit = (a) => a.map((v) => v / len(a))
const load = (o) => { const name = `${o.side}-${o.name}`, i = JSON.parse(fs.readFileSync(`${dir}/${name}.cloth.json`)), b = fs.readFileSync(`${dir}/${name}.cloth.f32`), f = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), A = i.around
  let G = Array.from({ length: i.rows }, (_, r) => Array.from({ length: A }, (_, c) => [...f.subarray((r * A + c) * 3, (r * A + c) * 3 + 3)]))
  // before every second thread is left out: a light smoothing, so that none of the small creases turns into a jagged one
  const soften = () => { G = G.map((row, r) => row.map((_, c) => { const at = (x, y) => G[Math.min(i.rows - 1, Math.max(0, x))][(y + A) % A]; return [0, 1, 2].map((k) => { const s = (x) => (at(x, c - 1)[k] + 2 * at(x, c)[k] + at(x, c + 1)[k]) / 4; return r ? (s(r - 1) + 2 * s(r) + s(r + 1)) / 4 : s(0) }) })) }; soften(); soften()
  // the folds stand out a little more than they fell, so that they are read on black cloth; hem and overall shape stay
  const fell = G; for (let k = 0; k < 14; k++) soften(); const wide = G; G = fell.map((row, r) => row.map((p, c) => p.map((v, k) => v + (v - wide[r][c][k]) * (FOLD - 1) * Math.min(1, Math.max(0, (r - 5) / 6)))))
  return { ...o, ...i, name: o.name, G } }
const all = J.poses.map(load), n = all[0].rows, OUT = 50, cloth = all[0].cloth, place = all[0].s
// which rows are kept: close together where the cloth is in sight, further apart up the arm
let sum = 0; const dense = cloth.map((_, i) => (i ? sum += place[i] < 0.05 ? 0.7 : place[i] < 0.31 ? 1.05 : 0.45 : 0)), pick = Array.from({ length: OUT }, (_, i) => dense.findIndex((d) => d >= (i / (OUT - 1)) * sum - 1e-6))
// where each row came to lie along the arm, on average of the four
const line = Array.from({ length: 1200 }, (_, i) => -0.05 + i * 0.0005), settled = pick.map((r) => { let sum = 0; for (const o of all) { const L = o.line ??= frames(cut, o.pose, line).rows, m = o.G[r].reduce((a, p) => a.map((v, k) => v + p[k] / o.around), [0, 0, 0]); let best = 0, d = 9; L.forEach(({ p }, i) => { const e = len(sub(p, m)); if (e < d) { d = e; best = i } }); sum += line[best] / all.length } return sum })
for (let i = 1; i < OUT; i++) settled[i] = Math.max(settled[i], settled[i - 1] + 0.001)
// from inside to outside: lining, turned edge, cloth
const deep = [LINING, 0.034, 0.02, 0.01, 0.003], rim = 1, s = [...deep.map((d) => settled[0] + d), settled[0], ...settled], v = [...deep.map((d) => -d), -0.001, ...pick.map((r) => cloth[r])], hang = { right: [], left: [] }, shapes = []
for (const o of all) {
  const F = frames(cut, o.pose, s).rows, step = o.around / AROUND, at = (r, j) => o.G[r][(j * step + o.around) % o.around], local = (row, p) => turn(conj(F[row].q), sub(p, F[row].p)), out = [], lift = deep.length + rim, seen = pick.map((r, i) => Array.from({ length: AROUND }, (_, j) => local(i + lift, at(r, j))))
  const along = (x, j) => { let i = 0; while (i < OUT - 2 && settled[i + 1] < x) i++; return mix(seen[i][j], seen[i + 1][j], Math.min(1, Math.max(0, (x - settled[i]) / (settled[i + 1] - settled[i])))) }
  deep.forEach((d) => { for (let j = 0; j < AROUND; j++) { const p = along(settled[0] + d, j), k = Math.min(1, Math.max(0, (d - 0.012) / (LINING - 0.012))), r = len([0, p[1], p[2]]), thin = 0.0022, to = r - thin + (0.019 - r + thin) * k * k; out.push([p[0] * (1 - k), p[1] / r * to, p[2] / r * to]) } })
  for (let j = 0; j < AROUND; j++) { const p = seen[0][j], r = len([0, p[1], p[2]]); out.push([p[0] - 0.0011, p[1] / r * (r - 0.0011), p[2] / r * (r - 0.0011)]) }
  // the cuff is two layers thick: it stands out a little, and ends in a step where it is sewn on
  seen.forEach((row, i) => row.forEach((p) => { const r = len([0, p[1], p[2]]), h = cloth[pick[i]] < 0.0595 ? 0.0007 : 0; out.push([p[0], p[1] / r * (r + h), p[2] / r * (r + h)]) }))
  hang[o.side].push(o.round); shapes.push({ side: o.side, name: o.name, points: Int16Array.from(out.flat(), (x) => { const y = Math.round(x / UNIT); if (Math.abs(y) > 32767) throw new Error('too far from the arm: ' + x); return y }) })
}
const round = (x) => +x.toFixed(5); let head = JSON.stringify({ rows: s.length, around: AROUND, unit: UNIT, elbow: data.forearm - 0.02, s: s.map(round), v: v.map(round), hang, shapes: shapes.map(({ side, name }) => ({ side, name })) }); while ((head.length + 4) % 2) head += ' '
const size = Buffer.alloc(4); size.writeUInt32LE(head.length); fs.writeFileSync(file, Buffer.concat([size, Buffer.from(head), ...shapes.map((x) => Buffer.from(x.points.buffer))]))
const b = fs.readFileSync(file), back = unpack(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); console.log(file, b.length, 'bytes;', back.rows, 'rows of', AROUND, '; triangles for both arms', 2 * (back.rows - 1) * AROUND * 2, '; rows at', s.map((x) => x.toFixed(3)).join(' '))

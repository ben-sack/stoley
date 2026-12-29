// The sleeve in numbers: how near the cloth comes to each thing, 30 times a second through whole changes, and whether any skin that is drawn is outside
// it above the cuff. node check.mjs <arm data folder> <run number, see runs.mjs> [report.json]
import fs from 'fs'
import { RUNS, build, data } from './runs.mjs'
import { drape, frames, plain, sewing, things, unpack, weave } from './cloth.mjs'
import { skinned } from './skin.mjs'
const [dir, run = '0', report] = process.argv.slice(2), b = fs.readFileSync(new URL('../../../../public/after-hours/hands/sleeve.bin', import.meta.url)), sleeve = unpack(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), cut = sewing(data), IDS = ['kilimanjaro', 'annie', 'seeking-pleasure', 'push-that', 'yesu'], COVERED = 0.075
const { skin, rest, index } = skinned(dir), change = build(RUNS[+run]), out = { left: weave(sleeve, 'left'), right: weave(sleeve, 'right') }, w = sleeve.around + 1, first = sleeve.v.findIndex((v) => v >= 0), near = {}, bare = [9, ''], jump = [0, ''], ends = []
// the skin that Hands.tsx still draws, above the hem
const drawn = {}; for (const s of ['left', 'right']) { const d = (i) => rest[s][i * 3] * cut.X[0] + rest[s][i * 3 + 1] * cut.X[1] + rest[s][i * 3 + 2] * cut.X[2], keep = new Set(); for (let i = 0; i < index.length; i += 3) { const t = [...index.subarray(i, i + 3)]; if (t.some((v) => d(v) < COVERED)) t.forEach((v) => d(v) > 0 && keep.add(v)) } drawn[s] = Uint32Array.from(keep) }
const conj = (q) => [-q[0], -q[1], -q[2], q[3]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], turn = (q, v) => { const t = cross(q, v).map((x) => 2 * x), u = cross(q, t); return [0, 1, 2].map((i) => v[i] + q[3] * t[i] + u[i]) }
/** What the eyes see of a point: is it inside the picture? */
const seen = (e, p, aspect) => { const f = e.target.map((v, i) => v - e.position[i]), l = Math.hypot(...f), z = f.map((v) => v / l), h = Math.hypot(z[0], z[2]), x = [-z[2] / h, 0, z[0] / h], y = cross(x, z), d = p.map((v, i) => v - e.position[i]), o = (a) => a[0] * d[0] + a[1] * d[1] + a[2] * d[2], t = Math.tan(e.fov * Math.PI / 360) * o(z); return o(z) > 0 && Math.abs(o(y)) < t && Math.abs(o(x)) < t * aspect }
let cost = 0, laid = 0, last = {}
for (let i = 0; i <= Math.floor(change.duration * 30); i++) {
  const t = i / 30, f = change.at(t), around = f.left || f.right ? things(f.nodes, IDS) : []
  for (const side of ['left', 'right']) {
    if (!f[side]) { last[side] = null; continue }
    const c0 = performance.now(), { position: P } = drape(cut, sleeve, side, f[side].bones, around, out[side]); cost += performance.now() - c0; laid++
    const m = side === 'left' ? -1 : 1, F = frames(cut, plain(f[side].bones, side), sleeve.s, sleeve.hang[side]).rows, at = (r, j) => { const o = (r * w + j) * 3; return [P[o], P[o + 1], P[o + 2]] }
    for (const o of around) for (let r = first; r < sleeve.rows; r++) {
      const c = [F[r].p[0] * m, F[r].p[1], F[r].p[2]], n = o.nearest(c); if (Math.hypot(c[0] - n[0], c[1] - n[1], c[2] - n[2]) > 0.13) continue
      for (let j = 0; j < sleeve.around; j++) { const a = at(r, j); for (const q of [a, ...[at(r, j + 1), at(Math.min(r + 1, sleeve.rows - 1), j)].flatMap((b) => [0.25, 0.5, 0.75].map((k) => a.map((v, e) => v + (b[e] - v) * k)))]) { const s = o.nearest(q), d = Math.hypot(q[0] - s[0], q[1] - s[1], q[2] - s[2]) * 1000, k = near[o.name] ??= { all: [999], seen: [999] }; if (d < k.all[0]) k.all = [d, t, side, f.step]; if (d < k.seen[0] && seen(f.eyes, q, RUNS[+run][0])) k.seen = [d, t, side, f.step] } }
    }
    for (let j = 0; j < sleeve.around; j++) if (seen(f.eyes, at(sleeve.rows - 1, j), RUNS[+run][0])) { ends.push(`${side} at ${t.toFixed(2)} s`); break }
    // drawn skin against the cloth on the same line out from the middle
    const S = skin(f[side].bones, side, drawn[side])
    for (let v = 0; v < S.length; v += 3) {
      const p = [S[v], S[v + 1], S[v + 2]]; let best = null, r = first
      for (; r + 1 < sleeve.rows; r++) { const o = turn(conj(F[r].q), p.map((x, e) => x - F[r].p[e])); if (!best || Math.abs(o[0]) < Math.abs(best.o[0])) best = { o, r } ; if (sleeve.s[r] > 0.13) break }
      if (best.r === first && best.o[0] < 0.002) continue
      // the cloth's outline in this row's plane, from the points of the neighbouring rows
      const a0 = Math.atan2(best.o[2], best.o[1]), R = Math.hypot(best.o[1], best.o[2]); let edge = null, gap = 9
      for (let q = Math.max(first, best.r - 2); q <= best.r + 2; q++) for (let j = 0; j < sleeve.around; j++) { const x = at(q, j), y = turn(conj(F[best.r].q), [x[0] * m - F[best.r].p[0], x[1] - F[best.r].p[1], x[2] - F[best.r].p[2]]), d = Math.abs(Math.atan2(Math.sin(Math.atan2(y[2], y[1]) - a0), Math.cos(Math.atan2(y[2], y[1]) - a0))) * R + Math.abs(y[0] - best.o[0]); if (d < gap) { gap = d; edge = Math.hypot(y[1], y[2]) } }
      if (edge - R < bare[0]) { bare[0] = edge - R; bare[1] = `${side} at ${t.toFixed(2)} s, ${(sleeve.s[best.r] * 1000).toFixed(0)} mm from the wrist` }
    }
    // does cloth jump against its own arm between two pictures?
    const still = frames(cut, plain(f[side].bones, side), sleeve.s).rows      // the arm alone, without the cloth's own turning
    const own = Float32Array.from({ length: (sleeve.rows - first) * sleeve.around * 3 }), e = []; for (let r = first; r < sleeve.rows; r++) for (let j = 0; j < sleeve.around; j++) { const x = at(r, j); e.push(...turn(conj(still[r].q), [x[0] * m - F[r].p[0], x[1] - F[r].p[1], x[2] - F[r].p[2]])) }
    own.set(e); if (last[side]) for (let q = 0; q < own.length; q += 3) { const d = Math.hypot(own[q] - last[side][q], own[q + 1] - last[side][q + 1], own[q + 2] - last[side][q + 2]); if (d > jump[0] && seen(f.eyes, at(first + Math.floor(q / 3 / sleeve.around), q / 3 % sleeve.around), RUNS[+run][0])) { jump[0] = d; jump[1] = `${side} at ${t.toFixed(2)} s, row ${sleeve.s[first + Math.floor(q / 3 / sleeve.around)]}` } }
    last[side] = own
  }
}
const say = ([d, t, side, step]) => (d > 900 ? 'never near' : `${d.toFixed(1)} mm, ${side} at ${t.toFixed(2)} s, ${step}`), result = { run: RUNS[+run].join(' '), distances: Object.fromEntries(Object.entries(near).map(([k, v]) => [k, { all: say(v.all), 'in the picture': say(v.seen) }])), 'cloth outside skin, least': `${(bare[0] * 1000).toFixed(1)} mm, ${bare[1]}`, 'most that cloth in the picture moves on its arm in 1/30 s': `${(jump[0] * 1000).toFixed(1)} mm, ${jump[1]}`, 'moments with the upper end of the sleeve in the picture': ends.length ? `${ends.length}: ${ends.slice(0, 6).join(', ')}` : 'none', 'one sleeve laid in, ms': +(cost / laid).toFixed(3) }
console.log(JSON.stringify(result, null, 1)); if (report) fs.writeFileSync(report, JSON.stringify(result, null, 1))

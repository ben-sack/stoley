// Makes public/studio/hands/relief.webp: what the back of the hand looks like while its fingers move. Two pictures side by side over the arm model's own texture places, for the part
// that holds the hand. Left: a finger that is stretched or lifted, with its tendon and the folds of slack skin on its joints. Right: a bent one, with the knuckle's round head, the edges of the
// joint and tight skin. Red and green are the slope along the texture's two ways, blue is how much darker or paler the skin gets. Own work: only reckoned from the arm's shape.
//   node art/studio/seat/relief.mjs [other output]
import fs from 'fs'
import sharp from 'sharp'
import { data, faces, rest, uv } from './arm.mjs'
import { rays, ss } from './flex.mjs'
export const PART = 0.4766, RANGE = 0.7
const H = 794, W = 816, FULL = 1712, P = rest.right, F = faces.right, R = rays(data)
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], unit = (a) => { const n = Math.hypot(...a) || 1; return a.map((v) => v / n) }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
const g = (x, w) => Math.exp(-((x / w) ** 2)), MM = 0.001
/** Place of a point beside a finger's bone: `x` along it from its joint, `y` across it, both in metres. */
const beside = (p, r, j) => { const a = r.joints[j], d = unit(sub(j < 2 ? r.joints[j + 1] : r.end, a)), n = r.backs[j], s = cross(n, d), o = sub(p, a); return [dot(o, d), dot(o, s)] }
const wave = (x, k) => Math.sin(x * 1900 + k * 2.1) * 0.6 + Math.sin(x * 4300 + k * 5.3) * 0.4
/** Heights in metres and colour at a point with normal `N`: [stretched, bent]. */
function skin(p, N) {
  let slack = 0, tight = 0, dark = 0, pale = 0
  for (const r of R) {
    const k = r.index, out = ss(-0.15, 0.5, dot(N, r.out)), a = r.joints[0], way = sub(a, r.root), l = Math.hypot(...way), d = way.map((v) => v / l), o = sub(p, r.root), t = dot(o, d) / l, s = dot(o, cross(r.out, d)) - 0.0011 * Math.sin(t * 5 + k * 1.7)
    // the tendon: a cord from the wrist to the knuckle, wider and flatter towards it, with the skin sunk beside it
    const along = ss(0.02, 0.5, t) * (1 - ss(0.98, 1.16, t)) * out, wide = (1.9 + 1.0 * ss(0.6, 1.0, t)) * MM; slack += along * (0.95 * MM * g(s, wide) - 0.4 * MM * g(s, wide * 3.2)) * [1, 1, 0.85, 0.75][k]
    // the knuckle: a round head under tight skin, the tendon on it, hollows at both sides
    const [kx, ky] = beside(p, r, 0), K = out * ss(-0.03, -0.012, kx), size = [1, 1.08, 0.95, 0.85][k]
    const head = Math.exp(-((Math.hypot((kx + 0.001) / 1.15, ky) / (0.0072 * size)) ** 2.6)); tight += K * (1.7 * MM * head + 0.4 * MM * g(ky, 0.0016) * g(kx, 0.009) - 0.75 * MM * g(Math.abs(ky) - 0.0105 * size, 0.0032) * g(kx + 0.002, 0.009)); pale += K * g(Math.hypot(kx - 0.001, ky), 0.0056 * size) * 0.75
    // the finger's two joints
    for (const [j, long, half, high] of [[1, 0.0062, 0.0072, 0.55], [2, 0.004, 0.0058, 0.32]]) {
      const [x, y] = beside(p, r, j), on = ss(0.0, 0.6, dot(N, r.backs[j])) * g(y, half * 1.1), z = size * 0.96, u = x / z
      // folds of slack skin, bowed round the joint's middle; the outermost are the faintest
      const lines = j === 1 ? [-5.6, -3.3, -1.2, 0.9, 3.0, 5.2] : [-2.6, -0.6, 1.5]
      lines.forEach((c, i) => { const bow = c * MM + Math.sign(c || 1) * 55 * y * y * -1 + 0.00022 * wave(y, k * 3 + i), strong = (1 - 0.45 * Math.abs(c) / 6) * (i % 2 ? 1 : 0.72), v = g(u - bow, 0.00042); slack -= on * strong * (j === 1 ? 0.2 : 0.13) * MM * v; dark += on * strong * v * 0.8 })
      slack += on * (j === 1 ? 0.16 : 0.08) * MM * g(u, long * 0.8)
      const plate = Math.exp(-(Math.abs(u / long) ** 3)) * Math.exp(-(Math.abs(y / (half * 0.72)) ** 3)); tight += ss(0, 0.6, dot(N, r.backs[j])) * (high * MM * plate + 0.3 * high * MM * g(Math.abs(y) - half * 0.5, 0.0016) * g(u, long * 0.7)); pale += on * g(u, long * 0.75) * (j === 1 ? 0.8 : 0.55)
    }
  }
  return [slack, tight, Math.min(1, dark), Math.min(1, pale)]
}
if (process.argv[1]?.endsWith('relief.mjs')) {
  // normals of the surface; points that only differ in their texture place share one
  const key = (i) => [0, 1, 2].map((c) => Math.round(P[i * 3 + c] * 1e5)).join(), sum = new Map(), at = (i) => [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]]
  for (let t = 0; t < F.length; t += 3) { const [a, b, c] = [F[t], F[t + 1], F[t + 2]].map(at), n = cross(sub(b, a), sub(c, a)); for (let k = 0; k < 3; k++) { const q = key(F[t + k]), s = sum.get(q) ?? [0, 0, 0]; sum.set(q, s.map((v, i) => v + n[i])) } }
  const N = (i) => unit(sum.get(key(i))), out = [0, 1].map(() => new Float32Array(W * H * 3)), done = new Uint8Array(W * H); let steep = 0
  for (let t = 0; t < F.length; t += 3) {
    const I = [F[t], F[t + 1], F[t + 2]], q = I.map((i) => [uv[i * 2] * FULL, uv[i * 2 + 1] * H]); if (Math.min(...q.map((v) => v[0])) > W) continue
    const p = I.map(at), n = I.map(N), area = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[2][0] - q[0][0]) * (q[1][1] - q[0][1]); if (Math.abs(area) < 1e-6) continue
    const e1 = sub(p[1], p[0]), e2 = sub(p[2], p[0]), [a, b, c, d] = [q[1][0] - q[0][0], q[1][1] - q[0][1], q[2][0] - q[0][0], q[2][1] - q[0][1]], U = unit(e1.map((v, k) => (v * d - e2[k] * b) / area)), V = unit(e2.map((v, k) => (v * a - e1[k] * c) / area)), lo = [0, 1].map((k) => Math.floor(Math.min(...q.map((v) => v[k])) - 1)), hi = [0, 1].map((k) => Math.ceil(Math.max(...q.map((v) => v[k])) + 1))
    for (let y = Math.max(0, lo[1]); y <= Math.min(H - 1, hi[1]); y++) for (let x = Math.max(0, lo[0]); x <= Math.min(W - 1, hi[0]); x++) {
      const w1 = ((x + 0.5 - q[0][0]) * d - (y + 0.5 - q[0][1]) * c) / area, w2 = ((y + 0.5 - q[0][1]) * a - (x + 0.5 - q[0][0]) * b) / area, w = [1 - w1 - w2, w1, w2]; if (Math.min(...w) < -0.02) continue
      const o = y * W + x, X = [0, 1, 2].map((k) => w[0] * p[0][k] + w[1] * p[1][k] + w[2] * p[2][k]), M = unit([0, 1, 2].map((k) => w[0] * n[0][k] + w[1] * n[1][k] + w[2] * n[2][k])), E = 0.00012, m = skin(X, M), step = (D) => { const f = skin(X.map((v, k) => v + D[k] * E), M), r = skin(X.map((v, k) => v - D[k] * E), M); return [0, 1].map((k) => (f[k] - r[k]) / (2 * E)) }, su = step(U), sv = step(V)
      done[o] = 1; for (const k of [0, 1]) { out[k].set([-su[k], -sv[k], k ? m[3] : -m[2]], o * 3); steep = Math.max(steep, Math.abs(su[k]), Math.abs(sv[k])) }
    }
  }
  // a rim of the same colours round each piece, so that smaller versions of the picture do not mix in what lies beside it
  for (let r = 0; r < 8; r++) { const was = done.slice(); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (!was[y * W + x]) for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = x + i, b = y + j; if (a >= 0 && b >= 0 && a < W && b < H && was[b * W + a]) { for (const k of out) k.copyWithin((y * W + x) * 3, (b * W + a) * 3, (b * W + a) * 3 + 3); done[y * W + x] = 1; break } } }
  const px = Buffer.alloc(W * 2 * H * 3, 128); for (let k = 0; k < 2; k++) for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) for (let c = 0; c < 3; c++) px[(y * W * 2 + x + k * W) * 3 + c] = Math.max(0, Math.min(255, Math.round(128 + 127 * Math.max(-1, Math.min(1, out[k][(y * W + x) * 3 + c] / (c < 2 ? RANGE : 1))))))
  const file = process.argv[2] ?? 'public/studio/hands/relief.webp'; fs.mkdirSync(file.replace(/[^/\\]*$/, ''), { recursive: true }); await sharp(px, { raw: { width: W * 2, height: H, channels: 3 } }).webp({ quality: 88, smartSubsample: true, effort: 6 }).toFile(file)
  console.log(file, Math.round(fs.statSync(file).size / 1024), 'KB, steepest', steep.toFixed(2))
}

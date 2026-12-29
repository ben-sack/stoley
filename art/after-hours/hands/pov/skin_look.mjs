// The skin's pictures for a healthy, dry hand, from those of pack_data.py: an even, slightly warmer colour, and how rough it is in every place.
// node skin_look.mjs <arm data folder> <folder to write skin_color.png and skin_rough.png into>
import fs from 'fs'
import sharp from 'sharp'
const [dir, out] = process.argv.slice(2), data = JSON.parse(fs.readFileSync(`${dir}/pov.json`)), bin = (n, T) => { const b = fs.readFileSync(`${dir}/arm.${n}.bin`); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)) }
const raw = async (n) => { const { data: d, info } = await sharp(`${dir}/${n}.png`).removeAlpha().raw().toBuffer({ resolveWithObject: true }); return { d, w: info.width, h: info.height } }
const color = await raw('skin_color'), old = await raw('skin_rough'), { w: W, h: H } = old, P = bin('position', Float32Array), N = bin('normal', Float32Array), UV = bin('uv', Float32Array), X = bin('index', Uint32Array), J = bin('joints', Uint16Array), S = bin('weights', Float32Array), n = P.length / 3
const at = Object.fromEntries(data.bones.map((b) => [b.name, b.head])), ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t) }
const knuckles = Object.entries(at).filter(([k]) => /^f[2-5][123]$|^f1[23]$/.test(k)).map(([, p]) => p), last = data.bones.map((b) => /^f.3$/.test(b.name))

// ---- how rough: backs and knuckles driest, the pads of the fingers a touch smoother, nails with a faint sheen
const LOOK = { back: 0.76, palm: 0.71, pads: 0.63, knuckles: 0.07, nails: 0.47 }
const rough = Float32Array.from({ length: n }, (_, i) => {
  const c = [0, 1, 2].reduce((a, k) => a + N[i * 3 + k] * data.palm[k], 0), tip = [0, 1, 2, 3].reduce((a, k) => a + (last[J[i * 4 + k]] ? S[i * 4 + k] : 0), 0), inner = ss(-0.3, 0.5, c), near = Math.min(...knuckles.map((p) => Math.hypot(...p.map((v, k) => v - P[i * 3 + k]))))
  return LOOK.back + (LOOK.palm - LOOK.back) * inner + (LOOK.pads - LOOK.palm) * inner * tip + LOOK.knuckles * (1 - ss(0.008, 0.017, near)) * (1 - inner)
})
let field = new Float32Array(W * H), mask = new Float32Array(W * H)
for (let t = 0; t < X.length; t += 3) {
  const [a, b, c] = [0, 1, 2].map((k) => { const i = X[t + k]; return [UV[i * 2] * W - 0.5, UV[i * 2 + 1] * H - 0.5, rough[i]] }), D = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]); if (Math.abs(D) < 1e-9) continue
  for (let y = Math.max(0, Math.floor(Math.min(a[1], b[1], c[1]))); y <= Math.min(H - 1, Math.ceil(Math.max(a[1], b[1], c[1]))); y++) for (let x = Math.max(0, Math.floor(Math.min(a[0], b[0], c[0]))); x <= Math.min(W - 1, Math.ceil(Math.max(a[0], b[0], c[0]))); x++) { const u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / D, v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / D; if (Math.min(u, v, 1 - u - v) > -0.2) { field[y * W + x] = u * a[2] + v * b[2] + (1 - u - v) * c[2]; mask[y * W + x] = 1 } }
}
/** An average over the neighbourhood that knows only skin. `ch` numbers a pixel. */
function around(src, m, w, h, ch, r, times = 2) {
  let v = Float32Array.from(src, (x, i) => x * m[Math.floor(i / ch)]), k = Float32Array.from(m)
  const pass = (a, c, dx) => { const o = new Float32Array(a.length), L = dx ? w : h, R = dx ? h : w, step = (dx ? 1 : w) * c, row = (dx ? w : 1) * c; for (let q = 0; q < R; q++) for (let e = 0; e < c; e++) { const s = q * row + e; let sum = 0; for (let i = 0; i < r && i < L; i++) sum += a[s + i * step]; for (let i = 0; i < L; i++) { if (i + r < L) sum += a[s + (i + r) * step]; if (i - r - 1 >= 0) sum -= a[s + (i - r - 1) * step]; o[s + i * step] = sum } } return o }
  for (let i = 0; i < times; i++) { v = pass(pass(v, ch, 1), ch, 0); k = pass(pass(k, 1, 1), 1, 0); const top = (2 * r + 1) ** 2; v = v.map((x) => x / top); k = k.map((x) => x / top) }
  return v.map((x, i) => x / Math.max(k[Math.floor(i / ch)], 1e-6))
}
const even = around(field, mask, W, H, 1, 3), nail = Float32Array.from({ length: W * H }, (_, i) => 1 - ss(170, 245, old.d[i * 3 + 1])), grain = (i) => { const x = Math.sin((i % W) * 12.9898 + Math.floor(i / W) * 78.233) * 43758.5453; return (x - Math.floor(x) - 0.5) * 0.02 }
const R = Buffer.alloc(W * H * 3); for (let i = 0; i < W * H; i++) { const own = Number.isFinite(even[i]) && even[i] > 0.3 ? even[i] : LOOK.back, r = (own + grain(i)) * (1 - nail[i]) + LOOK.nails * nail[i]; R.fill(Math.round(r * 255), i * 3, i * 3 + 3) }
await sharp(R, { raw: { width: W, height: H, channels: 3 } }).png().toFile(`${out}/skin_rough.png`)

// ---- its colour: blotches and shadows that were painted in fade by half towards the hand's own average; lines, pores and nails stay
const { w, h, d } = color, k = w / W, skin = new Float32Array(w * h), nails = new Float32Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const s = Math.min(H - 1, Math.floor(y / k)) * W + Math.min(W - 1, Math.floor(x / k)); skin[y * w + x] = mask[s]; nails[y * w + x] = nail[s] }
const hold = around(nails, new Float32Array(w * h).fill(1), w, h, 1, 7, 1).map((x) => Math.min(1, x * 4)), free = skin.map((m, i) => m * (hold[i] > 0.05 ? 0 : 1)), low = around(Float32Array.from(d), free, w, h, 3, 12), wide = around(Float32Array.from(d), free, w, h, 3, 90), WARM = [1.02, 1.0, 0.965], C = Buffer.from(d)
for (let i = 0; i < w * h; i++) if (skin[i] || hold[i]) for (let c = 0; c < 3; c++) { const q = i * 3 + c, a = low[q], b = wide[q], keep = hold[i]; if (!(a > 1 && b > 1)) continue; const v = (b + (a - b) * 0.45 + (d[q] - a) * 0.8) * WARM[c]; C[q] = Math.max(0, Math.min(255, Math.round(d[q] * keep + v * (1 - keep)))) }
await sharp(C, { raw: { width: w, height: h, channels: 3 } }).png().toFile(`${out}/skin_color.png`); console.log('skin pictures written to', out)

// Puts stills side by side. node art/studio/seat/sheet.mjs <out.jpg> <height> <columns> <still> ...  Desk stills get the page's panel as a flat grey area.
import sharp from 'sharp'
const [out, h, cols, ...files] = process.argv.slice(2), H = +h, tiles = []
for (const f of files) {
  const { width: w0, height: h0 } = await sharp(f).metadata(), w = Math.round((w0 / h0) * H), wide = w0 > h0, panel = /desk-(?!close)|film-/.test(f) ? (wide ? [Math.round(w * 0.54), 0, Math.round(w * 0.46), H] : [0, Math.round((H * 430) / 844), w, Math.round((H * 414) / 844)]) : null
  let i = sharp(f).resize(w, H); if (panel) i = i.composite([{ input: { create: { width: Math.min(panel[2], w - panel[0]), height: Math.min(panel[3], H - panel[1]), channels: 3, background: '#26231f' } }, left: panel[0], top: panel[1] }])
  tiles.push({ input: await sharp(await i.png().toBuffer()).extract(/film-/.test(f) ? { left: 0, top: 0, width: Math.round(w * 0.54), height: H } : { left: 0, top: 0, width: w, height: H }).toBuffer(), w: /film-/.test(f) ? Math.round(w * 0.54) : w })
}
const n = +cols, rows = Array.from({ length: Math.ceil(tiles.length / n) }, (_, r) => tiles.slice(r * n, r * n + n)), W = Math.max(...rows.map((r) => r.reduce((a, t) => a + t.w + 6, -6)))
await sharp({ create: { width: W, height: rows.length * (H + 6) - 6, channels: 3, background: '#fff' } }).composite(rows.flatMap((r, y) => { let x = 0; return r.map((t) => { const o = { input: t.input, left: x, top: y * (H + 6) }; x += t.w + 6; return o }) })).jpeg({ quality: 90 }).toFile(out)

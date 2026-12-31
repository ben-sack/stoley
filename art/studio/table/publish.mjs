// The night room into public/studio: packed models, light maps, and <raw folder>/light.json for manifest.py, which writes scene.json last.
//   STUDIO_NODE=<a checkout with node_modules> node art/studio/table/publish.mjs <raw folder of web.py> <out folder of pack.mjs> <public/studio> [room,room-small,table,table-small,deck]
// Takes what is there: a group that was not baked keeps its map and its entry in scene.json.
import { createRequire } from 'module'
import fs from 'fs'
import path from 'path'
const need = createRequire(path.resolve(process.env.STUDIO_NODE || '.', 'package.json')), sharp = need('sharp')
const [raw, packed, out, models = 'room,room-small,table,table-small,deck'] = process.argv.slice(2), dir = path.join(out, 'light'), old = JSON.parse(fs.readFileSync(path.join(out, 'scene.json'), 'utf8'))
const lin = Float32Array.from({ length: 256 }, (_, i) => { const c = i / 255; return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4 }), srgb = (c) => c <= .0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - .055
const file = (g, m) => path.join(raw, `light_${g}_${m}`), there = (g, m) => fs.existsSync(file(g, m) + '.png'), scale = (g, m) => JSON.parse(fs.readFileSync(file(g, m) + '.json', 'utf8')).scale
async function write(img, name, kind, quality) {
  const f = `${name}.${kind}`; await (kind === 'avif' ? img.avif({ quality, effort: 7, chromaSubsampling: '4:4:4' }) : img.webp({ quality, smartSubsample: true })).toFile(path.join(dir, f))
  return { url: `/studio/light/${f}`, bytes: fs.statSync(path.join(dir, f)).size }
}
// The neon's share on the console and on small pieces is weak: one map holds both, added in linear light.
async function sum(g) {
  const [a, b] = await Promise.all(['night', 'neon'].map((m) => sharp(file(g, m) + '.png').removeAlpha().raw().toBuffer({ resolveWithObject: true }))), ka = scale(g, 'night'), kb = scale(g, 'neon'), k = ka + kb, d = Buffer.alloc(a.data.length)
  for (let i = 0; i < d.length; i++) d[i] = Math.round(srgb((lin[a.data[i]] * ka + lin[b.data[i]] * kb) / k) * 255)
  return { img: sharp(d, { raw: { width: a.info.width, height: a.info.height, channels: 3 } }), scale: +k.toFixed(4) }
}
const lightmaps = { ...old.lightmaps }, SIDE = { shell: [2048, 1280], desk: [1792, 512], rest: [1792, 512] }
await Promise.all(['shell', 'desk', 'rest', 'table', 'deck', 'crt', 'monitor_l', 'monitor_r'].filter((g) => there(g, 'night') && there(g, 'neon')).map(async (g) => {
  if (SIDE[g]) {
    const map = async (m, w, q) => ({ ...await write(sharp(file(g, m) + '.png').removeAlpha().resize(w, w, { withoutEnlargement: true }), `${g}-${m}`, 'avif', q), scale: scale(g, m) })
    lightmaps[g] = { night: await map('night', SIDE[g][0], g === 'shell' ? 84 : 66), neon: await map('neon', SIDE[g][1], 60) }
  } else { const s = await sum(g); lightmaps[g] = { night: { ...await write(s.img, `${g}-night`, g === 'table' ? 'avif' : 'webp', g === 'table' ? 66 : 92), scale: s.scale } } }
}))
for (const m of models.split(',')) fs.copyFileSync(path.join(packed, m + '.glb'), path.join(out, m + '.glb'))
const hdr = path.join(raw, 'room-night.hdr'), bounce = path.join(raw, 'bounce_night.json'), reflections = { ...old.reflections }
if (fs.existsSync(hdr)) { fs.copyFileSync(hdr, path.join(dir, 'room-night.hdr')); reflections.night = { url: '/studio/light/room-night.hdr', bytes: fs.statSync(hdr).size } }
fs.writeFileSync(path.join(raw, 'light.json'), JSON.stringify({ lightmaps, reflections, bounce: fs.existsSync(bounce) ? { night: JSON.parse(fs.readFileSync(bounce, 'utf8')) } : old.bounce, outside: old.outside }, null, 1) + '\n')
for (const [g, e] of Object.entries(lightmaps)) console.log(g, Object.entries(e).map(([m, v]) => `${m} ${v.bytes}`).join(', '))

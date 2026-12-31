// The baked light for the browser: what web.py wrote -> webp maps, reflection pictures and light.json, which manifest.py puts into scene.json.
//   STUDIO_NODE=<a checkout with node_modules> node art/studio/light.mjs <raw folder> <public/studio>
// The neon has maps of its own for the room (shell, desk, rest), to be added to `night` in linear light. On the small pieces it is worth less than a hundredth: there it is part of `night`.
import { createRequire } from 'module'
import fs from 'fs'
import path from 'path'
const need = createRequire(path.resolve(process.env.STUDIO_NODE || '.', 'package.json')), sharp = need('sharp')
const [raw, out] = process.argv.slice(2), dir = path.join(out, 'light'); fs.mkdirSync(dir, { recursive: true })
const lin = Float32Array.from({ length: 256 }, (_, i) => { const c = i / 255; return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4 }), srgb = (c) => c <= .0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - .055
const file = (g, m) => path.join(raw, `light_${g}_${m}`), scale = (g, m) => JSON.parse(fs.readFileSync(file(g, m) + '.json', 'utf8')).scale
const write = async (img, name) => { await img.webp({ quality: name.endsWith('neon') ? 86 : name.startsWith('shell') ? 97 : 92, smartSubsample: true }).toFile(path.join(dir, name + '.webp')); return { url: `/studio/light/${name}.webp`, bytes: fs.statSync(path.join(dir, name + '.webp')).size } }
async function sum(g) {
  const [a, b] = await Promise.all(['night', 'neon'].map((m) => sharp(file(g, m) + '.png').removeAlpha().raw().toBuffer({ resolveWithObject: true }))), ka = scale(g, 'night'), kb = scale(g, 'neon'), k = ka + kb, d = Buffer.alloc(a.data.length)
  for (let i = 0; i < d.length; i++) d[i] = Math.round(srgb((lin[a.data[i]] * ka + lin[b.data[i]] * kb) / k) * 255)
  return { img: sharp(d, { raw: { width: a.info.width, height: a.info.height, channels: 3 } }), scale: +k.toFixed(4) }
}
const lightmaps = {}, big = ['shell', 'desk', 'rest']
await Promise.all([...big, 'crt', 'deck', 'monitor_l', 'monitor_r'].filter((g) => fs.existsSync(file(g, 'night') + '.png')).map(async (g) => {
  const e = lightmaps[g] = {}, png = (m) => sharp(file(g, m) + '.png').removeAlpha()
  if (big.includes(g)) {
    const w = (await png('neon').metadata()).width
    e.night = { ...await write(png('night'), g + '-night'), scale: scale(g, 'night') }; e.neon = { ...await write(g === 'shell' ? png('neon') : png('neon').resize(w / 2), g + '-neon'), scale: scale(g, 'neon') }
  } else { const s = await sum(g); e.night = { ...await write(s.img, g + '-night'), scale: s.scale } }
  e.day = { ...await write(png('day'), g + '-day'), scale: scale(g, 'day') }
}))
const reflections = {}, bounce = {}
for (const m of ['night', 'day']) {
  const f = path.join(raw, `room-${m}.hdr`), b = path.join(raw, `bounce_${m}.json`)
  if (fs.existsSync(f)) { fs.copyFileSync(f, path.join(dir, `room-${m}.hdr`)); reflections[m] = { url: `/studio/light/room-${m}.hdr`, bytes: fs.statSync(f).size } }
  if (fs.existsSync(b)) bounce[m] = JSON.parse(fs.readFileSync(b, 'utf8'))
}
const street = new URL('plates/street-day.jpg', import.meta.url).pathname.replace(/^\/(?=\w:)/, ''), outside = { node: 'outside', night: { strength: 1 } }
if (fs.existsSync(street)) { await sharp(street).resize(1024).webp({ quality: 82 }).toFile(path.join(dir, 'street-day.webp')); outside.day = { url: '/studio/light/street-day.webp', bytes: fs.statSync(path.join(dir, 'street-day.webp')).size, strength: 1.75 } }
fs.writeFileSync(path.join(raw, 'light.json'), JSON.stringify({ lightmaps, reflections, bounce, outside }, null, 1) + '\n')
const total = (m) => Object.values(lightmaps).reduce((t, e) => t + (e[m]?.bytes ?? 0), 0)
console.log('night', total('night') >> 10, 'KB, neon', total('neon') >> 10, 'KB, day', total('day') >> 10, 'KB')

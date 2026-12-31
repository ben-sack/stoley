// Finishes the desk's files: small pictures, packed geometry, light maps, and light.json, from which ../manifest.py takes the scales.
//   STUDIO_NODE=<checkout with node_modules> node art/studio/desk/pack.mjs <raw> <public/studio>
import fs from 'fs'
import path from 'path'
import { io, F, X, sharp, MeshoptEncoder } from './glb.mjs'
const [raw, pub] = process.argv.slice(2), read = (f) => JSON.parse(fs.readFileSync(f, 'utf8')), size = (f) => fs.statSync(f).size
const SIDE = { gear_color: [2048, 62], gear_normal: [2048, 46], gear_orm: [1024, 48], gear_glow: [1024, 60], keys_color: [1024, 56], keys_orm: [512, 48], chair_color: [1024, 58], chair_normal: [1024, 46], chair_orm: [512, 48], crt_color: [2048, 55], crt_normal: [1024, 55], crt_orm: [512, 50], crt_glow: [512, 60], monitor_color: [2048, 46], monitor_normal: [1024, 45], monitor_orm: [512, 50], monitor_glow: [512, 60], wool_color: [384, 50], wool_normal: [384, 45], holes: [256, 70], screen: [1600, 60] }
const avif = (img, q) => img.avif({ quality: q, effort: 7, chromaSubsampling: '4:4:4' })
// every point of the packed file belongs to one key, 36 to 84, and lies where that key is
async function checkKeys(file) {
  const [p, ...more] = (await io.read(file)).getRoot().listMeshes().flatMap((m) => m.listPrimitives()), k = p.getAttribute('_KEY'), v = p.getAttribute('POSITION'), at = new Map(); if (more.length || !k) throw new Error('keys: one primitive with _KEY expected')
  for (let i = 0; i < k.getCount(); i++) { const n = k.getScalar(i), [x] = v.getElement(i, []), q = at.get(n) ?? [9, -9]; at.set(n, [Math.min(q[0], x), Math.max(q[1], x)]) }
  const n = [...at.keys()].sort((a, b) => a - b), I = p.getIndices(); if (n.length !== 49 || n.some((q, i) => q !== 36 + i)) throw new Error('keys: numbers ' + n); for (const [q, [a, b]] of at) if (b - a > .025) throw new Error(`key ${q} is ${b - a} wide`)
  for (let i = 0; i < I.getCount(); i += 3) if (new Set([0, 1, 2].map((j) => k.getScalar(I.getScalar(i + j)))).size > 1) throw new Error('a triangle between two keys')
  console.log(path.basename(file), '_KEY', n[0], 'to', n.at(-1), 'exact,', k.getCount(), 'points, type', k.getComponentType(), v.getComponentType())
}
for (const piece of ['gear', 'keys', 'chair', 'crt', 'monitor']) for (const half of [1, 2]) {   // -small: for phones, its pictures half as wide, but not where bolts and edges would blur
  const doc = await io.read(path.join(raw, piece + '.glb')), root = doc.getRoot(), dest = path.join(pub, `${piece}${half > 1 ? '-small' : ''}.glb`)
  await doc.transform(F.dedup(), F.prune({ keepLeaves: true, keepAttributes: true }), F.weld())
  doc.createExtension(X.EXTTextureAVIF).setRequired(true)
  await Promise.all(root.listTextures().map(async (t) => { const n = t.getName().split('.')[0], [w, q] = SIDE[n], src = sharp(Buffer.from(t.getImage())), a = (await src.stats()).isOpaque; t.setImage(await avif((a ? src.removeAlpha() : src).resize(/^(gear|chair)_(color|orm)/.test(n) ? w : w / half, null, { kernel: 'lanczos3' }), q).toBuffer()).setMimeType('image/avif') }))
  const keys = piece === 'keys'   // their places stay plain metres from the hinge and their numbers as they are: the page turns them in its vertex shader
  if (keys) for (const p of root.listMeshes().flatMap((m) => m.listPrimitives())) { const v = p.getAttribute('POSITION'), a = v.getArray(); for (let i = 0; i < a.length; i++) a[i] = Math.round(a[i] * 32768) / 32768 }   // to a thirtieth of a millimetre: half the bytes
  await doc.transform(F.reorder({ encoder: MeshoptEncoder }), F.quantize({ quantizePosition: piece === 'gear' ? 16 : 14, quantizeNormal: 8, quantizeTexcoord: 13, ...(keys && { pattern: /^(NORMAL|TEXCOORD_\d)$/ }) }), F.dedup())
  doc.createExtension(X.EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: X.EXTMeshoptCompression.EncoderMethod[keys ? 'QUANTIZE' : 'FILTER'] })
  await io.write(dest, doc); if (keys) await checkKeys(dest); const prims = (await io.read(dest)).getRoot().listMeshes().flatMap((m) => m.listPrimitives())
  console.log(path.basename(dest), prims.reduce((t, p) => t + p.getIndices().getCount() / 3, 0), 'triangles', prims.length, 'draw calls', (size(dest) / 1024).toFixed(0), 'KB, pictures', root.listTextures().map((t) => `${t.getName()} ${(t.getImage().length / 1024).toFixed(0)}`).join(', '))
}
// the neon counts for little on these pieces: it is part of their night. One file each
const maps = {}
for (const [g, w, q] of [['gear', 2048, 54], ['keys', 768, 58], ['chair', 512, 60], ['crt', 1024, 60], ['monitor_l', 768, 60], ['monitor_r', 768, 60]]) {
  const f = path.join(raw, `light_${g}_night`), name = g + '-night.avif', dest = path.join(pub, 'light', name); await avif(sharp(f + '.png').removeAlpha().resize(w), q).toFile(dest); maps[g] = { night: { url: '/studio/light/' + name, bytes: size(dest), scale: read(f + '.json').scale } }
}
fs.writeFileSync(path.join(import.meta.dirname, 'light.json'), JSON.stringify(maps, null, 1) + '\n'); console.log('light', Object.entries(maps).map(([k, v]) => `${k} ${(v.night.bytes / 1024).toFixed(0)}`).join(', '))

// The room's pieces as web models, second half: raw GLB from export.py -> webp pictures and meshopt geometry, like the live zones (postprocess.sh).
//   STUDIO_NODE=<a checkout with node_modules> node art/studio/pack.mjs <raw folder> <out folder> [piece,piece]
// Also writes <raw folder>/<piece>-plain.glb: the packed file with its geometry unpacked again, for tools that cannot read meshopt, and prints what each file holds.
import { createRequire } from 'module'
import { pathToFileURL } from 'url'
import fs from 'fs'
import path from 'path'
const need = createRequire(path.resolve(process.env.STUDIO_NODE || '.', 'package.json')), load = async (n) => import(pathToFileURL(need.resolve(n)).href)
const { NodeIO } = await load('@gltf-transform/core'), { ALL_EXTENSIONS, EXTTextureWebP, EXTTextureAVIF, EXTMeshoptCompression, KHRMeshQuantization } = await load('@gltf-transform/extensions'), F = await load('@gltf-transform/functions'), { MeshoptEncoder, MeshoptDecoder } = await load('meshoptimizer'), sharp = (await load('sharp')).default
await MeshoptDecoder.ready; await MeshoptEncoder.ready
const [raw, out, which] = process.argv.slice(2), io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder })
const report = {}
fs.mkdirSync(out, { recursive: true })
const SIDE = { web_canvas: 384, web_canvas_nor: 384, web_wool: 512, web_wool_nor: 512, web_rug: 512, web_rug_nor: 384, web_plaster: 512, table_color: 2048, table_orm: 1024, table_glow: 1024 }      // all others: 1024 at most
const PRINT = { table_color: [[2048, 80], [1536, 68]], table_glow: [[1024, 74], [768, 66]], deck_color: [[1024, 78]] }      // what has small print on it: full colour for every point, and more than half the size for phones
const files = fs.readdirSync(raw).filter((f) => f.endsWith('.glb') && !f.endsWith('-plain.glb')).flatMap((f) => /^(room|table)\.glb$/.test(f) ? [[f, f], [f, f.replace('.', '-small.')]] : [[f, f]])      // -small: for phones, its pictures half as wide
for (const [from, file] of files) {
  const piece = file.slice(0, -4), half = piece.endsWith('-small') ? 2 : 1; if (which && !which.split(',').includes(from.slice(0, -4))) continue
  const doc = await io.read(path.join(raw, from)), root = doc.getRoot()
  await doc.transform(F.dedup(), F.prune({ keepLeaves: true, keepAttributes: true }), F.weld())
  doc.createExtension(EXTTextureWebP).setRequired(true)
  if (root.listTextures().some((t) => PRINT[t.getName()])) doc.createExtension(EXTTextureAVIF).setRequired(true)
  for (const t of root.listTextures()) {   // faint pictures fall into blocks first: the street at dusk gets more, plaster loses nothing
    const src = Buffer.from(t.getImage()), { width } = await sharp(src).metadata(), small = width <= 64, side = small ? width : Math.min(width, SIDE[t.getName()] ?? 1024) / half, normal = root.listMaterials().some((m) => m.getNormalTexture() === t)
    if (PRINT[t.getName()]) { const [w, quality] = PRINT[t.getName()][half - 1]; t.setImage(await sharp(src).removeAlpha().resize(w, null, { kernel: 'lanczos3' }).avif({ quality, effort: 7, chromaSubsampling: '4:4:4' }).toBuffer()).setMimeType('image/avif'); continue }
    t.setImage(await sharp(src).removeAlpha().resize(side, null, { kernel: small ? 'nearest' : 'lanczos3' }).webp(small || /plaster/.test(t.getName()) ? { lossless: true, exact: true, effort: 6 } : { quality: /street/.test(t.getName()) ? 95 : normal ? 80 : 82 }).toBuffer()).setMimeType('image/webp')
  }
  for (const m of root.listMaterials()) if (m.getName().endsWith('_palette')) for (const i of [m.getBaseColorTextureInfo(), m.getMetallicRoughnessTextureInfo(), m.getEmissiveTextureInfo()]) i?.setMinFilter(9728).setMagFilter(9728)   // plain nearest: smaller mip levels would mix the colours
  await doc.transform(F.reorder({ encoder: MeshoptEncoder }), F.quantize({ quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 14 }))
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER })
  const dest = path.join(out, file); await io.write(dest, doc)
  const back = await io.read(dest), r = back.getRoot(), nodes = [], materials = new Set(); let triangles = 0, draws = 0
  const walk = (n, d) => { const m = n.getMesh(), at = n.getWorldTranslation().map((x) => +x.toFixed(4)); let t = 0; if (m) for (const p of m.listPrimitives()) { t += p.getIndices().getCount() / 3; draws++; materials.add(p.getMaterial().getName()) } triangles += t; nodes.push('  '.repeat(d) + n.getName() + (t ? ` ${t}` : '') + ` @ ${at.join(' ')}`); n.listChildren().forEach((c) => walk(c, d + 1)) }
  r.listScenes()[0].listChildren().forEach((n) => walk(n, 0))
  report[piece] = { triangles, draws, bytes: fs.statSync(dest).size, materials: [...materials], textures: r.listTextures().map((t) => `${t.getName()} ${t.getSize().join('x')} ${t.getImage().length}`), nodes }
  for (const t of r.listTextures()) if (t.getMimeType() === 'image/avif') t.setImage(await sharp(Buffer.from(t.getImage())).png().toBuffer()).setMimeType('image/png')
  await back.transform(F.dequantize()); back.getRoot().listExtensionsUsed().filter((e) => [EXTMeshoptCompression.EXTENSION_NAME, KHRMeshQuantization.EXTENSION_NAME, EXTTextureAVIF.EXTENSION_NAME].includes(e.extensionName)).forEach((e) => e.dispose()); await io.write(path.join(raw, `${piece}-plain.glb`), back)
}
if (fs.existsSync(path.join(raw, 'placements.json'))) fs.copyFileSync(path.join(raw, 'placements.json'), path.join(out, 'placements.json'))
const all = path.join(out, 'report.json'), old = fs.existsSync(all) ? JSON.parse(fs.readFileSync(all, 'utf8')) : {}; fs.writeFileSync(all, JSON.stringify({ ...old, ...report }, null, 1) + '\n')
for (const [k, v] of Object.entries(report)) console.log(k, v.triangles, 'triangles', v.draws, 'draw calls', (v.bytes / 1024).toFixed(0), 'KB', v.materials.join(', '), '\n  ' + v.textures.join('\n  '), '\n' + v.nodes.join('\n'))

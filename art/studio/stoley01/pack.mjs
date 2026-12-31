// raw.glb from export.py -> the published GLB: materials, webp textures, meshopt geometry. usage: node pack.mjs <build dir>/ <out.glb>
// Same steps as art/after-hours/postprocess.sh, but positions stay floats: quantising them would move the nodes, and here the nodes are pivots.
import { readFileSync, statSync } from 'node:fs'
import { NodeIO, TextureInfo } from '@gltf-transform/core'
import { EXTMeshoptCompression, EXTTextureWebP, KHRMaterialsEmissiveStrength, KHRMeshQuantization } from '@gltf-transform/extensions'
import { dedup, prune, quantize, reorder } from '@gltf-transform/functions'
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer'
import sharp from 'sharp'

const [, , B, OUT] = process.argv
const cfg = JSON.parse(readFileSync(B + 'pack.json', 'utf8'))
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready])
const io = new NodeIO().registerExtensions([EXTMeshoptCompression, EXTTextureWebP, KHRMaterialsEmissiveStrength, KHRMeshQuantization]).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder })
const doc = await io.read(B + 'raw.glb')
const root = doc.getRoot()
const mat = (n) => root.listMaterials().find((m) => m.getName() === n)
const webp = async (n, o) => doc.createTexture(n).setMimeType('image/webp').setImage(await sharp(B + n + '.png').webp(o).toBuffer()).setURI(n + '.webp')
const png = (n) => doc.createTexture(n).setMimeType('image/png').setImage(readFileSync(B + n + '.png')).setURI(n + '.png')

mat('s01_metal').setBaseColorFactor([...cfg.metal, 1]).setMetallicFactor(1).setRoughnessFactor(cfg.metalRough).setNormalTexture(await webp('metal_normal', { quality: 82 })).setNormalScale(cfg.normalScale)
const parts = mat('s01_parts').setBaseColorFactor([1, 1, 1, 1]).setMetallicFactor(1).setRoughnessFactor(1).setBaseColorTexture(png('parts_color')).setMetallicRoughnessTexture(png('parts_orm'))
for (const i of [parts.getBaseColorTextureInfo(), parts.getMetallicRoughnessTextureInfo()]) i.setMagFilter(TextureInfo.MagFilter.NEAREST).setMinFilter(TextureInfo.MinFilter.NEAREST)
// The glow map is there but dark: a pad is off until the runtime gives it a look.
mat('s01_pad').setBaseColorFactor([...cfg.pad, 1]).setMetallicFactor(0).setRoughnessFactor(0.55).setEmissiveTexture(await webp('pad_glow', { lossless: true })).setEmissiveFactor([0, 0, 0])
const strong = doc.createExtension(KHRMaterialsEmissiveStrength)
const d = cfg.extras.display
mat('s01_display').setBaseColorFactor([0.004, 0.004, 0.005, 1]).setMetallicFactor(0).setRoughnessFactor(0.12).setEmissiveTexture(await webp('display', { quality: 90 })).setEmissiveFactor(d.emissive).setExtension('KHR_materials_emissive_strength', strong.createEmissiveStrength().setEmissiveStrength(d.intensity))
for (const m of root.listMaterials()) m.setDoubleSided(false)
root.listNodes().find((n) => n.getName() === 'stoley01').setExtras(cfg.extras)

doc.createExtension(EXTTextureWebP).setRequired(true)
await doc.transform(dedup(), prune({ keepLeaves: true, keepAttributes: true, keepSolidTextures: true }), reorder({ encoder: MeshoptEncoder }), quantize({ pattern: /^(NORMAL|TEXCOORD_0)$/, quantizeNormal: 10, quantizeTexcoord: 14 }))
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE })
await io.write(OUT, doc)

const nodes = root.listNodes().filter((n) => n.getMesh())
const prims = (n) => n.getMesh().listPrimitives()
const tris = nodes.reduce((t, n) => t + prims(n).reduce((s, p) => s + p.getIndices().getCount() / 3, 0), 0)
const shared = new Map()
for (const n of nodes) shared.set(n.getMesh(), [...(shared.get(n.getMesh()) ?? []), n.getName()])
console.log(JSON.stringify({ triangles: tris, nodes: root.listNodes().length, draws: nodes.reduce((t, n) => t + prims(n).length, 0), drawsInstanced: [...shared.keys()].reduce((t, m) => t + m.listPrimitives().length, 0), vertices: [...shared.keys()].flatMap((m) => m.listPrimitives()).reduce((t, p) => t + p.getAttribute('POSITION').getCount(), 0), bytes: statSync(OUT).size, attributes: [...new Set([...shared.keys()].flatMap((m) => m.listPrimitives()).flatMap((p) => p.listSemantics()))], materials: root.listMaterials().map((m) => m.getName()), textures: root.listTextures().map((t) => `${t.getName()} ${t.getSize()} ${t.getMimeType()} ${t.getImage().byteLength}`), sharedMeshes: [...shared.values()].filter((v) => v.length > 1).map((v) => `${v[0]} x${v.length}`) }, null, 1))

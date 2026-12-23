// Moves the textures of scanned materials out of a zone's GLB into one published folder, so zones that use the same brick or walnut download
// and upload it once. The material keeps the names in extras.sharedMaps; components/after-hours/zones/loader.ts binds them.
// usage: node externalize.mjs <in.glb> <out.glb> <scans.json> <shared texture dir>
import { mkdirSync, existsSync, readFileSync, writeFileSync } from 'fs'
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
const [src, out, scans, dir] = process.argv.slice(2)
const doc = await new NodeIO().registerExtensions(ALL_EXTENSIONS).read(src), root = doc.getRoot()
mkdirSync(dir, { recursive: true })
const scanOf = JSON.parse(readFileSync(scans, 'utf8')), names = new Map() // material name -> scanned set; texture -> published name
const name = (t) => names.get(t)
for (const m of root.listMaterials()) {
  const set = scanOf[m.getName()]; if (!set) continue
  for (const [t, kind] of [[m.getBaseColorTexture(), 'diffuse'], [m.getNormalTexture(), 'nor_gl'], [m.getMetallicRoughnessTexture(), 'arm']]) if (t) names.set(t, `${set}_${kind}`)
}
for (const m of root.listMaterials()) {
  const slots = { map: ['BaseColorTexture', 'BaseColorTextureInfo'], normalMap: ['NormalTexture', 'NormalTextureInfo'], armMap: ['MetallicRoughnessTexture', 'MetallicRoughnessTextureInfo'] }
  const maps = {}
  for (const [slot, [tex, info]] of Object.entries(slots)) {
    const n = name(m[`get${tex}`]()); if (!n) continue
    const i = m[`get${info}`]()
    if (i.getTexCoord() !== 0 || i.listExtensions().length) throw new Error(`${m.getName()}: shared textures must use UV 0 without a transform`)
    maps[slot] = n; if (slot === 'normalMap') maps.normalScale = m.getNormalScale()
  }
  if (name(m.getEmissiveTexture()) || name(m.getOcclusionTexture())) throw new Error(`${m.getName()}: shared emissive or occlusion textures are not supported`)
  if (!Object.keys(maps).length) continue
  if (maps.map) m.setBaseColorTexture(null); if (maps.normalMap) m.setNormalTexture(null); if (maps.armMap) m.setMetallicRoughnessTexture(null)
  m.setExtras({ ...m.getExtras(), sharedMaps: maps })
}
for (const t of root.listTextures()) {
  const n = name(t); if (!n) continue
  if (t.getMimeType() !== 'image/webp') throw new Error(`${n}: expected webp, got ${t.getMimeType()}`)
  const f = `${dir}/${n}.webp`, img = Buffer.from(t.getImage())
  if (!existsSync(f)) { writeFileSync(f, img); console.log('new shared texture', n, img.length) }
  else if (!readFileSync(f).equals(img)) { writeFileSync(f, img); console.warn('CHANGED shared texture, which affects every zone that uses it:', n) }
  t.dispose()
}
await new NodeIO().registerExtensions(ALL_EXTENSIONS).write(out, doc)

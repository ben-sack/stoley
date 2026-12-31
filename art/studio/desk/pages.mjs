// Where the two open pages of the notebook lie, for the writing on them: reads public/studio/gear.glb, writes lib/studio/pages.json.
// With a picture as argument (the shared colour picture with the right page wiped, see pages.py) it also puts that into gear.glb and gear-small.glb.
//   node art/studio/desk/pages.mjs [gear_color.avif]
import fs from 'fs'
import * as THREE from 'three'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
/** The pages in the shared picture, in pixels of its 2048. They move if desk/web.py packs it anew. */
const FIELDS = { left: [1584, 1008, 1737, 1233], right: [1584, 1601, 1744, 1824] }
const open = (f) => { const b = fs.readFileSync(f), n = b.readUInt32LE(12); return { json: JSON.parse(b.subarray(20, 20 + n).toString()), bin: b.subarray(28 + n) } }
await MeshoptDecoder.ready
function reader({ json, bin }) {
  const raw = (i) => { const v = json.bufferViews[i], x = v.extensions?.EXT_meshopt_compression; if (!x) return { d: bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength), s: v.byteStride }
    const out = new Uint8Array(x.count * x.byteStride); MeshoptDecoder.decodeGltfBuffer(out, x.count, x.byteStride, bin.subarray(x.byteOffset ?? 0, (x.byteOffset ?? 0) + x.byteLength), x.mode, x.filter); return { d: out, s: x.byteStride } }
  return (i) => { const a = json.accessors[i], { d, s } = raw(a.bufferView), n = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type], [size, get, top] = { 5120: [1, 'getInt8', 127], 5121: [1, 'getUint8', 255], 5122: [2, 'getInt16', 32767], 5123: [2, 'getUint16', 65535], 5125: [4, 'getUint32', 1], 5126: [4, 'getFloat32', 1] }[a.componentType], view = new DataView(d.buffer, d.byteOffset, d.byteLength), step = s ?? n * size
    return Array.from({ length: a.count }, (_, k) => Array.from({ length: n }, (_, c) => { const v = view[get]((a.byteOffset ?? 0) + k * step + c * size, true); return a.normalized ? Math.max(-1, v / top) : v })) }
}
const file = open('public/studio/gear.glb'), read = reader(file), { json } = file
const world = (i) => { const n = json.nodes[i], up = json.nodes.findIndex((p) => p.children?.includes(i)), m = n.matrix ? new THREE.Matrix4().fromArray(n.matrix) : new THREE.Matrix4().compose(new THREE.Vector3(...(n.translation ?? [0, 0, 0])), new THREE.Quaternion(...(n.rotation ?? [0, 0, 0, 1])), new THREE.Vector3(...(n.scale ?? [1, 1, 1]))); return up < 0 ? m : world(up).multiply(m) }
const found = {}
json.nodes.forEach((node, i) => { for (const p of json.meshes[node.mesh]?.primitives ?? []) {
  if (json.materials[p.material]?.name !== 'gear_atlas' || p.attributes.TEXCOORD_0 === undefined) continue
  const info = json.materials[p.material].pbrMetallicRoughness.baseColorTexture, set = read(p.attributes['TEXCOORD_' + (info.texCoord ?? 0)]), t = info.extensions?.KHR_texture_transform, uv = set.map(([u, v]) => [(u * (t?.scale?.[0] ?? 1) + (t?.offset?.[0] ?? 0)) * 2048, (v * (t?.scale?.[1] ?? 1) + (t?.offset?.[1] ?? 0)) * 2048]), at = read(p.attributes.POSITION), index = read(p.indices).flat(), m = world(i)
  for (const [side, [x0, y0, x1, y1]] of Object.entries(FIELDS)) for (let k = 0; k < index.length; k += 3) {
    const tri = index.slice(k, k + 3); if (!tri.every((q) => uv[q][0] > x0 - 2 && uv[q][0] < x1 + 2 && uv[q][1] > y0 - 2 && uv[q][1] < y1 + 2)) continue
    const P = tri.map((q) => new THREE.Vector3(...at[q]).applyMatrix4(m)), n = P[1].clone().sub(P[0]).cross(P[2].clone().sub(P[0])).normalize(); if (n.y < .5) continue
    ;(found[side] ??= []).push(...tri.map((q, c) => ({ p: P[c], uv: uv[q] })))
  }
} })
// One surface for both, so the writing costs one draw: the left page takes the left half of ink.webp, the right page the right half.
const out = { position: [], uv: [], index: [] }
for (const [half, side] of ['left', 'right'].entries()) {
  const list = found[side], u = list.map((v) => v.uv[0]), v_ = list.map((v) => v.uv[1]), box = [Math.min(...u), Math.min(...v_), Math.max(...u), Math.max(...v_)], keys = new Map()
  for (const v of list) {
    const key = v.uv.map((x) => x.toFixed(1)).join()
    if (!keys.has(key)) { keys.set(key, out.position.length / 3); out.position.push(...v.p.toArray().map((x) => +x.toFixed(5))); out.uv.push(+((half + (v.uv[0] - box[0]) / (box[2] - box[0])) / 2).toFixed(4), +((v.uv[1] - box[1]) / (box[3] - box[1])).toFixed(4)) }
    out.index.push(keys.get(key))
  }
  console.log(side, 'triangles', list.length / 3, 'field', box.map((x) => x.toFixed(1)).join(' '))
}
fs.writeFileSync('lib/studio/pages.json', JSON.stringify(out) + '\n')
if (process.argv[2]) for (const name of ['gear', 'gear-small']) {
  const f = `public/studio/${name}.glb`, { json, bin } = open(f), image = json.images.find((x) => x.name === 'gear_color').bufferView, parts = []; let length = 0
  json.bufferViews.forEach((v, i) => { const at = v.extensions?.EXT_meshopt_compression ?? v, data = i === image ? fs.readFileSync(process.argv[2]) : bin.subarray(at.byteOffset ?? 0, (at.byteOffset ?? 0) + at.byteLength); at.byteOffset = length; at.byteLength = data.length; parts.push(data, Buffer.alloc((8 - data.length % 8) % 8)); length += data.length + (8 - data.length % 8) % 8 })
  json.buffers[0].byteLength = length; let text = Buffer.from(JSON.stringify(json)); text = Buffer.concat([text, Buffer.alloc((4 - text.length % 4) % 4, 32)])
  const head = Buffer.alloc(20), chunk = Buffer.alloc(8); head.write('glTF'); head.writeUInt32LE(2, 4); head.writeUInt32LE(28 + text.length + length, 8); head.writeUInt32LE(text.length, 12); head.write('JSON', 16); chunk.writeUInt32LE(length, 0); chunk.write('BIN\0', 4); fs.writeFileSync(f, Buffer.concat([head, text, chunk, ...parts])); console.log(f, 28 + text.length + length)
}

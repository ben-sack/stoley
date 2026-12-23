// Third step: one skinned GLB and one pose file. node pack.mjs <folder from pack_data.py> <new output folder>
import fs from 'fs'
import path from 'path'
import { Document, NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { meshopt, textureCompress } from '@gltf-transform/functions'
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer'
import sharp from 'sharp'
const [dir, out] = process.argv.slice(2), raw = JSON.parse(fs.readFileSync(`${dir}/raw.json`))
fs.mkdirSync(out)
const doc = new Document(), buf = doc.createBuffer(), scene = doc.createScene('hand_scene')
const bin = (n, T) => { const b = fs.readFileSync(`${dir}/${n}.bin`); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)) }
const acc = (type, a) => doc.createAccessor().setType(type).setArray(a).setBuffer(buf)

const rig = doc.createNode('hand_rig'); scene.addChild(rig)
const nodes = {}
for (const b of raw.bones) nodes[b.name] = doc.createNode(b.name)
for (const b of raw.bones) {
  const up = b.parent && raw.bones.find((x) => x.name === b.parent)
  nodes[b.name].setTranslation(up ? b.head.map((v, i) => v - up.head[i]) : b.head)
  ;(up ? nodes[b.parent] : rig).addChild(nodes[b.name])
}
const inv = new Float32Array(raw.bones.length * 16)
raw.bones.forEach((b, i) => inv.set([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -b.head[0], -b.head[1], -b.head[2], 1], i * 16))
const skin = doc.createSkin('hand').setInverseBindMatrices(acc('MAT4', inv)).setSkeleton(rig)
raw.bones.forEach((b) => skin.addJoint(nodes[b.name]))

const tex = (n) => doc.createTexture(n).setMimeType('image/png').setImage(fs.readFileSync(`${dir}/${n}.png`))
const looks = {
  skin: doc.createMaterial('hand_skin').setBaseColorTexture(tex('skin_color')).setNormalTexture(tex('skin_normal')).setNormalScale(0.8).setRoughnessFactor(0.5).setMetallicFactor(0),
  sleeve: doc.createMaterial('hand_sleeve').setBaseColorFactor([0.016, 0.015, 0.016, 1]).setNormalTexture(tex('sleeve_normal')).setRoughnessFactor(0.9).setMetallicFactor(0),
}
for (const n of ['skin', 'sleeve']) {
  const w = bin(`${n}.weights`, Float32Array)
  const p = doc.createPrimitive().setMaterial(looks[n]).setIndices(acc('SCALAR', bin(`${n}.index`, Uint32Array)))
    .setAttribute('POSITION', acc('VEC3', bin(`${n}.position`, Float32Array))).setAttribute('NORMAL', acc('VEC3', bin(`${n}.normal`, Float32Array)))
    .setAttribute('TEXCOORD_0', acc('VEC2', bin(`${n}.uv`, Float32Array))).setAttribute('JOINTS_0', acc('VEC4', bin(`${n}.joints`, Uint16Array))).setAttribute('WEIGHTS_0', acc('VEC4', w))
  scene.addChild(doc.createNode(`hand_${n}_mesh`).setMesh(doc.createMesh(`hand_${n}`).addPrimitive(p)).setSkin(skin))
}
await MeshoptEncoder.ready; await MeshoptDecoder.ready
await doc.transform(textureCompress({ encoder: sharp, targetFormat: 'webp', quality: 86 }), meshopt({ encoder: MeshoptEncoder, level: 'medium' }))
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
await io.write(`${out}/hand.glb`, doc)
for (const n of ['skin_detail', 'cloth_detail']) await sharp(`${dir}/${n}.png`).webp({ quality: 84 }).toFile(`${out}/${n}.webp`)
const { bones, poses, grip, forearm, upperarm, axis, pads, wristRest, metresPerPixel, atlas, sleeve } = raw
fs.writeFileSync(`${out}/hand.json`, JSON.stringify({ bones, poses, grip, forearm, upperarm, axis, pads, wristRest, skinTile: atlas.size.map((s) => +(s * metresPerPixel / 0.014).toFixed(2)), sleeveTile: [6, +(sleeve.length / 0.045).toFixed(2)] }))
let total = 0
for (const f of fs.readdirSync(out)) { const s = fs.statSync(path.join(out, f)).size; total += s; console.log(f, s) }
console.log('total bytes', total)

// Last step: one skinned right arm as GLB, the poses, and the fine skin map. node pack.mjs <work folder> <new output folder>
import fs from 'fs'
import path from 'path'
import { Document, NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions'
import { quantize, textureCompress } from '@gltf-transform/functions'
import { MeshoptEncoder } from 'meshoptimizer'
import sharp from 'sharp'
const [dir, out] = process.argv.slice(2), data = JSON.parse(fs.readFileSync(`${dir}/pov.json`)); fs.mkdirSync(out)
const doc = new Document(), buf = doc.createBuffer(), scene = doc.createScene('arm_scene'), rig = doc.createNode('arm_rig'); scene.addChild(rig)
const bin = (n, T) => { const b = fs.readFileSync(`${dir}/arm.${n}.bin`); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)) }
const acc = (type, a) => doc.createAccessor().setType(type).setArray(a).setBuffer(buf), nodes = {}
for (const b of data.bones) {
  const up = data.bones.find((x) => x.name === b.parent)
  nodes[b.name] = doc.createNode(b.name).setTranslation(up ? b.head.map((v, i) => v - up.head[i]) : b.head); (up ? nodes[up.name] : rig).addChild(nodes[b.name])
}
const inv = new Float32Array(data.bones.length * 16); data.bones.forEach((b, i) => inv.set([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -b.head[0], -b.head[1], -b.head[2], 1], i * 16))
const skin = doc.createSkin('arm').setInverseBindMatrices(acc('MAT4', inv)).setSkeleton(rig); data.bones.forEach((b) => skin.addJoint(nodes[b.name]))
const tex = (n) => doc.createTexture(n).setMimeType('image/png').setImage(fs.readFileSync(`${dir}/${n}.png`))
const look = doc.createMaterial('arm_skin').setBaseColorTexture(tex('skin_color')).setNormalTexture(tex('skin_normal')).setNormalScale(1).setMetallicRoughnessTexture(tex('skin_rough')).setRoughnessFactor(0.52).setMetallicFactor(0)
const p = doc.createPrimitive().setMaterial(look).setIndices(acc('SCALAR', bin('index', Uint32Array)))
for (const [k, n, t, T] of [['POSITION', 'position', 'VEC3', Float32Array], ['NORMAL', 'normal', 'VEC3', Float32Array], ['TEXCOORD_0', 'uv', 'VEC2', Float32Array], ['JOINTS_0', 'joints', 'VEC4', Uint16Array], ['WEIGHTS_0', 'weights', 'VEC4', Float32Array]]) p.setAttribute(k, acc(t, bin(n, T)))
scene.addChild(doc.createNode('arm_mesh').setMesh(doc.createMesh('arm').addPrimitive(p)).setSkin(skin))
await MeshoptEncoder.ready
await doc.transform(textureCompress({ encoder: sharp, targetFormat: 'webp', quality: 88 }), quantize({ quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12, quantizeWeight: 8 }))
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE })      // keeps the vertex order, so measure.py can judge what the browser draws
await new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder }).write(`${out}/arm.glb`, doc)
await sharp(`${dir}/skin_detail.png`).webp({ quality: 84 }).toFile(`${out}/skin_detail.webp`)
fs.copyFileSync(`${dir}/shape.bin`, `${out}/shape.bin`)
fs.writeFileSync(`${out}/pov.json`, JSON.stringify(data)); let total = 0
for (const f of fs.readdirSync(out)) { const s = fs.statSync(path.join(out, f)).size; total += s; console.log(f, s) }
console.log('total bytes', total, '| triangles drawn for both arms', 2 * p.getIndices().getCount() / 3)

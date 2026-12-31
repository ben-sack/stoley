// Where every point of the arms and sleeves is for a pose, as components/after-hours/corner/Hands.tsx draws them, without a browser. For dump.mjs; nothing here goes to the page.
// Unpacking and skinning follow art/after-hours/bedroom_hands.mjs (codex/ah-bedroom).
import fs from 'fs'
import { register } from 'module'
import * as THREE from 'three'
import sharp from 'sharp'
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { MeshoptDecoder } from 'meshoptimizer'
register('data:text/javascript,' + encodeURIComponent("export async function load(u,c,n){ if(u.endsWith('.json')) return {format:'module',shortCircuit:true,source:'export default '+(await import('fs')).readFileSync(new URL(u),'utf8')}; return n(u,c)}"))
const HANDS = '../../after-hours/hands/', { reshape } = await import(HANDS + 'pov/shape.mjs'), cloth = await import(HANDS + 'sleeve/cloth.mjs')
const FILES = new URL('../../../public/after-hours/hands/', import.meta.url), read = (f) => fs.readFileSync(new URL(f, FILES)), buffer = (b) => b.buffer.slice(b.byteOffset, b.byteOffset + b.length)

export const data = JSON.parse(read('pov.json'))
const sleeve = cloth.unpack(buffer(read('sleeve.bin'))), shape = buffer(read('shape.bin')), cut = cloth.sewing(data), IDS = ['kilimanjaro', 'annie', 'seeking-pleasure', 'push-that', 'yesu']
await MeshoptDecoder.ready
const doc = await new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }).readBinary(new Uint8Array(read('arm.glb')))
const skin = doc.getRoot().listSkins()[0], prim = doc.getRoot().listNodes().find((n) => n.getSkin()).getMesh().listPrimitives()[0], A = (n) => prim.getAttribute(n), n = A('POSITION').getCount(), names = skin.listJoints().map((j) => j.getName())
const real = new THREE.Matrix4().fromArray(skin.listJoints()[0].getWorldMatrix()).multiply(new THREE.Matrix4().fromArray(skin.getInverseBindMatrices().getElement(0, []))), J = [], W = [], v = new THREE.Vector3(), all = Array.from(prim.getIndices().getArray())
export const uv = new Float32Array(n * 2), rest = {}, faces = {}, woven = { left: cloth.weave(sleeve, 'left'), right: cloth.weave(sleeve, 'right') }
for (let i = 0; i < n; i++) { J.push(A('JOINTS_0').getElement(i, [])); W.push(A('WEIGHTS_0').getElement(i, [])); uv.set(A('TEXCOORD_0').getElement(i, []), i * 2) }
for (const side of ['left', 'right']) {
  const p = new Float32Array(n * 3), k = side === 'left' ? -1 : 1
  for (let i = 0; i < n; i++) v.fromArray(A('POSITION').getElement(i, [])).applyMatrix4(real).toArray(p, i * 3)
  reshape(shape, data.shapes[side], p)
  const bare = (i) => p[i * 3] * data.axis[0] + p[i * 3 + 1] * data.axis[1] + p[i * 3 + 2] * data.axis[2] < 0.05, f = []
  for (let i = 0; i < all.length; i += 3) if (bare(all[i]) || bare(all[i + 1]) || bare(all[i + 2])) f.push(...(k < 0 ? [all[i + 1], all[i], all[i + 2]] : [all[i], all[i + 1], all[i + 2]]))
  for (let i = 0; i < n; i++) p[i * 3] *= k
  rest[side] = p; faces[side] = f
}
/** The bone that moves each point most. */
export const owner = J.map((j, i) => names[j[W[i].indexOf(Math.max(...W[i]))]])
/** How much one bone moves a point, 0 to 1. */
export const share = (i, bone) => J[i].reduce((s, j, k) => s + (names[j] === bone ? W[i][k] : 0), 0) / W[i].reduce((a, b) => a + b, 0)
/** `pose` as in change.now.left: every point of skin and cloth in the page's axes. The cloth's texture places move with its folds, so they are given too. */
export function points(pose, side) {
  const m = side === 'left' ? -1 : 1, M = {}, P = rest[side], q = new THREE.Quaternion(), one = new THREE.Vector3(1, 1, 1), arm = new Float32Array(n * 3)
  for (const b of data.bones) {
    const x = pose.bones[b.name], up = b.parent && data.bones.find((o) => o.name === b.parent), at = x.p ? v.set(x.p.x, x.p.y, x.p.z) : v.set(...b.head.map((c, i) => (c - (up ? up.head[i] : 0)) * (i ? 1 : m)))
    const local = new THREE.Matrix4().compose(at, q.set(x.q.x, x.q.y, x.q.z, x.q.w), one); M[b.name] = up ? M[up.name].clone().multiply(local) : local
  }
  const E = names.map((k) => { const h = data.bones.find((o) => o.name === k).head; return M[k].clone().multiply(new THREE.Matrix4().makeTranslation(-m * h[0], -h[1], -h[2])).elements })
  for (let i = 0; i < n; i++) for (let k = 0; k < 4; k++) { const w = W[i][k]; if (!w) continue; const e = E[J[i][k]], x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2]; for (let c = 0; c < 3; c++) arm[i * 3 + c] += w * (e[c] * x + e[4 + c] * y + e[8 + c] * z + e[12 + c]) }
  cloth.drape(cut, sleeve, side, pose.bones, cloth.things({}, IDS), woven[side], true); return { arm, cloth: woven[side].position.slice(), uv: woven[side].uv.slice() }
}
/** The arm's own pictures, and the print on the sleeve as a distance field, for Blender. */
export async function pictures(out) {
  const m = prim.getMaterial(); for (const [k, t] of [['color', m.getBaseColorTexture()], ['normal', m.getNormalTexture()], ['rough', m.getMetallicRoughnessTexture()]]) await sharp(Buffer.from(t.getImage())).png().toFile(`${out}/skin_${k}.png`)
  await sharp('public/after-hours/hands/skin_detail.webp').png().toFile(`${out}/skin_detail.png`)
  const { w, h } = cloth.PRINT; await sharp(Buffer.from(cloth.flames()), { raw: { width: w, height: h, channels: 1 } }).png().toFile(`${out}/flames.png`)
}

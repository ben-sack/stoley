// Where the arms, their cloth, the records and the sleeves pass when the shelf stands elsewhere beside the live deck, out of the site's own record change.
//   node art/studio/table/sweep.mjs <out file> <shelf, metres to the right of its old place beside the deck> <desktop | phone>
// Axes and rows as in sweep.bin (clear.py): x, y, z, kind, in the deck's own old place: the console moves the whole group afterwards.
// It also compares every held frame with the old place: how far the hand and its fingers move against the sleeve or the record they hold.
import fs from 'fs'
import { register } from 'module'
import * as THREE from 'three'
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { MeshoptDecoder } from 'meshoptimizer'
register('data:text/javascript,' + encodeURIComponent("export async function load(u,c,n){ if(u.endsWith('.json')) return {format:'module',shortCircuit:true,source:'export default '+(await import('fs')).readFileSync(new URL(u),'utf8')}; return n(u,c)}"))
const { buildChange } = await import('../../after-hours/hands/pov/change.mjs'), { reshape } = await import('../../after-hours/hands/pov/shape.mjs'), { sewing, unpack, weave, things, drape } = await import('../../after-hours/hands/sleeve/cloth.mjs')
const [out, moved, screen] = process.argv.slice(2), aspect = screen === 'phone' ? 390 / 844 : 1.6
const read = (f) => fs.readFileSync(new URL('../../../public/after-hours/hands/' + f, import.meta.url)), buffer = (b) => b.buffer.slice(b.byteOffset, b.byteOffset + b.length)
const data = JSON.parse(read('pov.json')), sleeve = unpack(buffer(read('sleeve.bin'))), shape = buffer(read('shape.bin')), cut = sewing(data), IDS = ['kilimanjaro', 'annie', 'seeking-pleasure', 'push-that', 'yesu'], slot = (i, d) => ({ id: IDS[i], slotX: -0.5 + d + (i - 2) * 0.345 })

await MeshoptDecoder.ready
const doc = await new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }).readBinary(new Uint8Array(read('arm.glb')))
const skin = doc.getRoot().listSkins()[0], prim = doc.getRoot().listNodes().find((n) => n.getSkin()).getMesh().listPrimitives()[0], A = (n) => prim.getAttribute(n), n = A('POSITION').getCount(), names = skin.listJoints().map((j) => j.getName())
const real = new THREE.Matrix4().fromArray(skin.listJoints()[0].getWorldMatrix()).multiply(new THREE.Matrix4().fromArray(skin.getInverseBindMatrices().getElement(0, []))), J = [], W = [], v = new THREE.Vector3(), rest = {}, bared = {}
for (let i = 0; i < n; i++) { J.push(A('JOINTS_0').getElement(i, [])); W.push(A('WEIGHTS_0').getElement(i, [])) }
for (const side of ['left', 'right']) {
  const p = new Float32Array(n * 3), nor = new Float32Array(n * 3), k = side === 'left' ? -1 : 1
  for (let i = 0; i < n; i++) { v.fromArray(A('POSITION').getElement(i, [])).applyMatrix4(real).toArray(p, i * 3); v.fromArray(A('NORMAL').getElement(i, [])).toArray(nor, i * 3) }
  reshape(shape, data.shapes[side], p, nor); bared[side] = []
  for (let i = 0; i < n; i++) { if (p[i * 3] * data.axis[0] + p[i * 3 + 1] * data.axis[1] + p[i * 3 + 2] * data.axis[2] < 0.06) bared[side].push(i); p[i * 3] *= k }
  rest[side] = p
}
const woven = { left: weave(sleeve, 'left'), right: weave(sleeve, 'right') }
function pose(f, side) {
  const bones = f[side].bones, m = side === 'left' ? -1 : 1, M = {}, P = rest[side], q = new THREE.Quaternion(), s = new THREE.Vector3(1, 1, 1)
  for (const b of data.bones) {
    const x = bones[b.name], up = b.parent && data.bones.find((o) => o.name === b.parent), at = x?.p ? new THREE.Vector3(x.p.x, x.p.y, x.p.z) : new THREE.Vector3(...b.head.map((c, i) => (c - (up ? up.head[i] : 0)) * (i ? 1 : m)))
    if (x) q.set(x.q.x, x.q.y, x.q.z, x.q.w); else q.identity()
    const local = new THREE.Matrix4().compose(at, q, s); M[b.name] = up ? M[up.name].clone().multiply(local) : local
  }
  const E = names.map((k) => { const b = data.bones.find((o) => o.name === k); return M[k].clone().multiply(new THREE.Matrix4().makeTranslation(-m * b.head[0], -b.head[1], -b.head[2])).elements }), arm = new Float32Array(n * 3)
  for (const i of bared[side]) for (let k = 0; k < 4; k++) { const w = W[i][k]; if (!w) continue; const e = E[J[i][k]], x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2]; for (let c = 0; c < 3; c++) arm[i * 3 + c] += w * (e[c] * x + e[4 + c] * y + e[8 + c] * z + e[12 + c]) }
  drape(cut, sleeve, side, bones, things(f.nodes, IDS), woven[side]); return { arm, cloth: woven[side].position }
}

const seen = new Set(), rows = [], put = (kind, x, y, z) => { const k = `${kind},${Math.round(x / 0.008)},${Math.round(y / 0.008)},${Math.round(z / 0.008)}`; if (!seen.has(k)) { seen.add(k); rows.push(x, y, z, kind) } }
let frames = 0
for (let to = 0; to < 5; to++) {
  const build = (d) => buildChange({ from: slot((to + 2) % 5, d), to: slot(to, d), needle: -0.7, aspect }, data), c = build(+moved)
  for (let t = 0; t < c.duration; t += 1 / 15) {
    const f = c.at(t); frames++
    for (const side of ['left', 'right']) if (f[side]) { const p = pose(f, side); for (const i of bared[side]) put(0, p.arm[i * 3], p.arm[i * 3 + 1], p.arm[i * 3 + 2]); for (let i = 0; i < p.cloth.length; i += 3) put(1, p.cloth[i], p.cloth[i + 1], p.cloth[i + 2]) }
    for (const [name, o] of Object.entries(f.nodes)) {
      if (!o.position || o.visible === false) continue
      const q = new THREE.Quaternion(...o.rotation), disc = name.startsWith('record_'), at = new THREE.Vector3(...o.position); if (disc) at.add(new THREE.Vector3(-0.655, 0.8463, -1.7))
      if (disc) for (let a = 0; a < 48; a++) for (const r of [0.075, 0.151]) { v.set(r * Math.cos(a * Math.PI / 24), 0, r * Math.sin(a * Math.PI / 24)).applyQuaternion(q).add(at); put(2, v.x, v.y, v.z) }
      else for (let x = 0; x <= 12; x++) for (let y = 0; y <= 12; y++) { v.set((x / 12 - 0.5) * 0.315, y / 12 * 0.315, 0).applyQuaternion(q).add(at); put(3, v.x, v.y, v.z) }
    }
  }
}
fs.writeFileSync(out, Buffer.from(new Float32Array(rows).buffer)); console.log(screen, frames, 'frames,', rows.length / 4, 'points')

// ---- the grips: the hand against what it holds, old place and new
let grip = 0, held = 0, lost = 0; const turns = {}
for (let to = 0; to < 5; to++) {
  const [a, b] = [0, +moved].map((d) => buildChange({ from: slot((to + 2) % 5, d), to: slot(to, d), needle: -0.7, aspect }, data))
  if (Math.abs(a.duration - b.duration) > 1e-9) throw Error('the two do not keep time')
  for (let t = 0; t < a.duration; t += 1 / 60) {
    const f = a.at(t), g = b.at(t)
    for (const side of ['left', 'right']) {
      if (!f[side] !== !g[side]) lost++
      if (!f[side] || !g[side] || !(f.held?.[side] ?? f.held)) continue
      const on = f.held?.[side + ' on'], what = on === 'sleeve' ? `sleeve_${IDS[to]}` : Object.keys(f.nodes).find((k) => k.startsWith('record_') && f.nodes[k].visible !== false); if (!what) continue
      const local = (h) => { const p = h[side].bones.hand.p; return new THREE.Vector3(p.x, p.y, p.z).sub(new THREE.Vector3(...h.nodes[what].position)) }
      held++; grip = Math.max(grip, local(f).distanceTo(local(g)))
      for (const k of Object.keys(f[side].bones)) turns[k] = Math.max(turns[k] ?? 0, f[side].bones[k].q.angleTo(g[side].bones[k].q) * 180 / Math.PI)
    }
  }
}
console.log(screen, 'held hands', held, 'grip moves at most', (grip * 1000).toFixed(3), 'mm; bones that turn, degrees:', Object.entries(turns).filter(([, d]) => d > 0.01).map(([k, d]) => `${k} ${d.toFixed(2)}`).join(', ') || 'none', '; hands seen in one and not the other', lost)

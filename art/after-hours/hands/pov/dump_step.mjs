// As dump.mjs, for any step: skinned vertices of each hand in the picture, and where the objects are. node dump_step.mjs <work folder> <out folder> <tonearm-on|tonearm-off|...> [needle angle]
import fs from 'fs'
import * as THREE from 'three'
import { reshape } from './shape.mjs'
import * as pov from './pov.mjs'
const [dir, out, step, needle] = process.argv.slice(2), data = JSON.parse(fs.readFileSync(`${dir}/pov.json`)), read = (n) => JSON.parse(fs.readFileSync(new URL(`./${n}-pov.json`, import.meta.url))); fs.mkdirSync(out)
const DEF = { 'tonearm-on': ['tonearm', pov.ARM, { needle: +(needle ?? pov.NEEDLE.outer) }], 'tonearm-off': ['tonearm', pov.ARM, { needle: +(needle ?? pov.NEEDLE.outer), reverse: true }], 'sleeve-and-record-out': ['sleeve-and-record-out', pov.FETCH, { slotX: +(needle ?? -0.5) }], 'sleeve-home': ['sleeve-home', pov.HOME, { slotX: +(needle ?? -0.5) }] }[step]
const run = pov.createPov(data, read(DEF[0]), DEF[1], DEF[2]), bin = (n, T) => { const b = fs.readFileSync(`${dir}/arm.${n}.bin`); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)) }
const J = bin('joints', Uint16Array), Wt = bin('weights', Float32Array), n = J.length / 4, B = data.bones, both = {}, files = {}, frames = [], plain = (o) => JSON.parse(JSON.stringify(o, (k, v) => (v?.isQuaternion || v?.isVector3 ? v.toArray() : v)))
for (const s of ['left', 'right']) { both[s] = bin('position', Float32Array); const b = fs.readFileSync(`${dir}/shape.bin`); reshape(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), data.shapes[s], both[s]); files[s] = fs.openSync(`${out}/${s}.f32`, 'w') }
for (let i = 0; i <= Math.round(run.duration * 60); i++) {
  const f = run.at(i / 60), info = { t: i / 60 }
  for (const k of ['arm', 'sleeve', 'record', 'camera', 'held']) if (f[k]) info[k] = plain(f[k])
  for (const s of ['left', 'right']) {
    const o = new Float32Array(n * 3).fill(9); if (f[s]) {
      const m = s === 'left' ? -1 : 1, M = {}, P = both[s]
      for (const b of B) { const h = new THREE.Vector3(m * b.head[0], b.head[1], b.head[2]), x = f[s].bones[b.name], up = b.parent && B.find((q) => q.name === b.parent), L = new THREE.Matrix4().compose(x.p ?? h.clone().sub(new THREE.Vector3(m * up.head[0], up.head[1], up.head[2])), x.q, new THREE.Vector3(1, 1, 1)); M[b.name] = up ? M[up.name].clone().multiply(L) : L }
      const E = B.map((b) => M[b.name].clone().multiply(new THREE.Matrix4().makeTranslation(-m * b.head[0], -b.head[1], -b.head[2])).elements); o.fill(0)
      for (let v = 0; v < n; v++) for (let k = 0; k < 4; k++) { const w = Wt[v * 4 + k], e = E[J[v * 4 + k]], x = m * P[v * 3], y = P[v * 3 + 1], z = P[v * 3 + 2]; for (let c = 0; c < 3; c++) o[v * 3 + c] += w * (e[c] * x + e[4 + c] * y + e[8 + c] * z + e[12 + c]) }
      info[s] = { angles: f[s].angles, wrist: f[s].bones.hand.p.toArray(), elbow: f[s].bones.fore.p.toArray() }
    }
    fs.writeSync(files[s], o)
  }
  frames.push(info)
}
fs.writeFileSync(`${out}/frames.json`, JSON.stringify({ step, frames })); console.log(frames.length, 'frames')

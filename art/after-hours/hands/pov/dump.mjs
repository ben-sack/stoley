// The movement without a browser: every frame's skinned vertices, for measure.py. node dump.mjs <work folder> <out folder> [frames per second] [step]
// check_pov.mjs writes the same files from what the browser really draws.
import fs from 'fs'
import * as THREE from 'three'
import { reshape } from './shape.mjs'
import { createPov, LIFT } from './pov.mjs'
const [dir, out, fps = 60, step = 'record-down'] = process.argv.slice(2), data = JSON.parse(fs.readFileSync(`${dir}/pov.json`)), pov = createPov(data, JSON.parse(fs.readFileSync(new URL(`./${step}-pov.json`, import.meta.url))), ...(step === 'old-record-off' ? [LIFT] : [])); fs.mkdirSync(out)
const bin = (n, T) => { const b = fs.readFileSync(`${dir}/arm.${n}.bin`); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)) }
const both = {}; for (const s of ['left', 'right']) { both[s] = bin('position', Float32Array); const b = fs.readFileSync(`${dir}/shape.bin`); reshape(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), data.shapes[s], both[s]) }
const P0 = both.left, J = bin('joints', Uint16Array), W = bin('weights', Float32Array), n = P0.length / 3, B = data.bones, files = {}, frames = []
for (const s of ['left', 'right']) files[s] = fs.openSync(`${out}/${s}.f32`, 'w')
for (let i = 0; i <= Math.round(pov.duration * fps); i++) {
  const f = pov.at(i / fps), info = { t: i / fps, held: f.held, landed: f.landed, record: { p: f.record.p.toArray(), q: f.record.q.toArray() }, angles: {}, wrist: {}, elbow: {}, open: {}, bones: {} }
  for (const s of ['left', 'right']) {
    const m = s === 'left' ? -1 : 1, M = {}, P = both[s]
    for (const b of B) {
      const h = new THREE.Vector3(m * b.head[0], b.head[1], b.head[2]), x = f[s].bones[b.name], up = b.parent && B.find((q) => q.name === b.parent)
      const local = new THREE.Matrix4().compose(x.p ?? h.clone().sub(new THREE.Vector3(m * up.head[0], up.head[1], up.head[2])), x.q, new THREE.Vector3(1, 1, 1))
      M[b.name] = up ? M[up.name].clone().multiply(local) : local
    }
    const E = B.map((b) => M[b.name].clone().multiply(new THREE.Matrix4().makeTranslation(-m * b.head[0], -b.head[1], -b.head[2])).elements), o = new Float32Array(n * 3)
    for (let v = 0; v < n; v++) for (let k = 0; k < 4; k++) { const w = W[v * 4 + k], e = E[J[v * 4 + k]], x = m * P[v * 3], y = P[v * 3 + 1], z = P[v * 3 + 2]; for (let c = 0; c < 3; c++) o[v * 3 + c] += w * (e[c] * x + e[4 + c] * y + e[8 + c] * z + e[12 + c]) }
    fs.writeSync(files[s], o); info.angles[s] = f[s].angles; info.wrist[s] = f[s].bones.hand.p.toArray(); info.elbow[s] = f[s].bones.fore.p.toArray(); info.open[s] = f[s].open; info.bones[s] = Object.fromEntries(Object.entries(f[s].bones).map(([k, b]) => [k, b.q.toArray()]))
  }
  frames.push(info)
}
fs.writeFileSync(`${out}/frames.json`, JSON.stringify({ fps: +fps, source: 'computed, no browser', frames })); console.log(frames.length, 'frames', n, 'vertices per hand')

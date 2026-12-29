// The skin of one arm in any pose, as the browser draws it, from the arm data in metres. For poses.mjs and check.mjs.
import fs from 'fs'
import * as THREE from 'three'
import { reshape } from '../pov/shape.mjs'
import { data } from './runs.mjs'
export function skinned(dir) {
  const bin = (n, T) => { const b = fs.readFileSync(`${dir}/${n}`); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)) }
  const J = bin('arm.joints.bin', Uint16Array), Wt = bin('arm.weights.bin', Float32Array), n = J.length / 4, B = data.bones, rest = {}
  for (const s of ['left', 'right']) reshape(bin('shape.bin', Uint8Array).buffer, data.shapes[s], rest[s] = bin('arm.position.bin', Float32Array))
  /** Always as a right arm. `ids`: only these points. */
  function skin(bones, side, ids = null) {
    const P = rest[side], m = side === 'left' ? -1 : 1, M = {}, N = ids ? ids.length : n, o = new Float32Array(N * 3)
    for (const b of B) { const up = b.parent && B.find((q) => q.name === b.parent), x = bones[b.name], p = x.p ? new THREE.Vector3(x.p.x * m, x.p.y, x.p.z) : new THREE.Vector3(...b.head.map((v, i) => v - up.head[i])), L = new THREE.Matrix4().compose(p, new THREE.Quaternion(x.q.x, x.q.y * m, x.q.z * m, x.q.w), new THREE.Vector3(1, 1, 1)); M[b.name] = up ? M[up.name].clone().multiply(L) : L }
    const E = B.map((b) => M[b.name].clone().multiply(new THREE.Matrix4().makeTranslation(-b.head[0], -b.head[1], -b.head[2])).elements)
    for (let i = 0; i < N; i++) for (let k = 0; k < 4; k++) { const v = ids ? ids[i] : i, w = Wt[v * 4 + k], e = E[J[v * 4 + k]]; if (w) for (let c = 0; c < 3; c++) o[i * 3 + c] += w * (e[c] * P[v * 3] + e[4 + c] * P[v * 3 + 1] + e[8 + c] * P[v * 3 + 2] + e[12 + c]) }
    return o
  }
  return { skin, rest, index: bin('arm.index.bin', Uint32Array) }
}

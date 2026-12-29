// The poses that fuller.py judges its skin in: whole changes as bone matrices of right arms, with the objects of each moment. node fuller_frames.mjs <out.json> [frames a second]
import fs from 'fs'
import * as THREE from 'three'
import { RUNS, build, data } from '../sleeve/runs.mjs'
const [out, rate = '12'] = process.argv.slice(2), B = data.bones, frames = [], r = (x) => +x.toFixed(6)
for (const run of [0, 1, 2, 3, 6]) {
  const c = build(RUNS[run]), fps = run ? rate / 2 : +rate
  for (let i = 0; i < c.duration * fps; i++) {
    const f = c.at(i / fps), things = []; if (!f.left && !f.right) continue
    for (const [k, n] of Object.entries(f.nodes)) if (n.position && n.visible !== false) things.push({ kind: k.startsWith('record') ? 'record' : 'cover', shelf: k.startsWith('sleeve') && Math.abs(n.position[2] + 1.937) + Math.abs(n.position[1] - 1.212) < 1e-4, p: k.startsWith('record') ? n.position.map((v, e) => v + [-0.655, 0.8463, -1.7][e]) : n.position, q: n.rotation })
    const o = { run, t: r(i / fps), step: f.step, held: f.held ?? {}, eyes: f.eyes, arm: f.nodes.arm ?? { x: 0, y: 0 }, things, aspect: c.aspect }
    for (const side of ['left', 'right']) if (f[side]) {
      const m = side === 'left' ? -1 : 1, M = {}
      for (const b of B) { const up = b.parent && B.find((q) => q.name === b.parent), x = f[side].bones[b.name], p = x.p ? new THREE.Vector3(x.p.x * m, x.p.y, x.p.z) : new THREE.Vector3(...b.head.map((v, e) => v - up.head[e])), L = new THREE.Matrix4().compose(p, new THREE.Quaternion(x.q.x, x.q.y * m, x.q.z * m, x.q.w), new THREE.Vector3(1, 1, 1)); M[b.name] = up ? M[up.name].clone().multiply(L) : L }
      o[side] = B.map((b) => { const e = M[b.name].clone().multiply(new THREE.Matrix4().makeTranslation(-b.head[0], -b.head[1], -b.head[2])).elements; return [0, 4, 8, 12, 1, 5, 9, 13, 2, 6, 10, 14].map((k) => r(e[k])) })
    }
    frames.push(o)
  }
}
fs.writeFileSync(out, JSON.stringify({ bones: B.map((b) => b.name), shapes: data.shapes, frames })); console.log(frames.length, 'moments')

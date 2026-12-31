// Takes the approved desk pieces, chair and flight case out of the page's room.glb and leaves every other corner, picture and coordinate as it is.
//   STUDIO_NODE=<checkout with node_modules> node art/studio/desk/prep.mjs <raw> <room.glb of the page>     -> <raw>/room.glb and, unpacked for Blender, <raw>/room-plain.glb
import fs from 'fs'
import { io, F, unpack } from './glb.mjs'
const [raw, src] = process.argv.slice(2), doc = await io.read(src), root = doc.getRoot(), CELL = .004, NEAR = .0009
const cloud = (name) => { const b = fs.readFileSync(`${raw}/old_${name}.bin`), a = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)), g = new Map(); for (let i = 0; i < a.length; i += 3) { const k = [a[i], a[i + 1], a[i + 2]].map((v) => Math.floor(v / CELL)).join(); g.has(k) ? g.get(k).push(i) : g.set(k, [i]) } return (p) => { const c = p.map((v) => Math.floor(v / CELL)); for (let x = -1; x < 2; x++) for (let y = -1; y < 2; y++) for (let z = -1; z < 2; z++) for (const i of g.get([c[0] + x, c[1] + y, c[2] + z].join()) ?? []) if (Math.hypot(a[i] - p[0], a[i + 1] - p[1], a[i + 2] - p[2]) < NEAR) return true; return false } }
const wood = cloud('wood'), out = cloud('out')
function keep(node, test) {
  const mesh = node.getMesh(), M = node.getWorldMatrix(); let before = 0, after = 0
  for (const p of mesh.listPrimitives()) {
    const P = p.getAttribute('POSITION'), I = p.getIndices().getArray(), left = [], v = [], hit = new Map(), is = (i) => { if (!hit.has(i)) { P.getElement(i, v); hit.set(i, test([0, 1, 2].map((r) => M[r] * v[0] + M[4 + r] * v[1] + M[8 + r] * v[2] + M[12 + r]))) } return hit.get(i) }
    for (let t = 0; t < I.length; t += 3) if (node.getName() === 'room_desk' ? is(I[t]) && is(I[t + 1]) && is(I[t + 2]) : !(is(I[t]) && is(I[t + 1]) && is(I[t + 2]))) left.push(I[t], I[t + 1], I[t + 2])
    before += I.length / 3; after += left.length / 3
    if (left.length) p.setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(left)).setBuffer(root.listBuffers()[0])); else { mesh.removePrimitive(p); p.dispose() }
  }
  console.log(node.getName(), before, '->', after)
}
for (const n of root.listNodes()) { if (n.getName() === 'room_desk') keep(n, wood); if (n.getName() === 'room_rest') keep(n, out); if (/^(display|glow_desk)/.test(n.getName())) n.dispose() }
await doc.transform(F.compactPrimitive ? F.unweld ? (d) => { for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) F.compactPrimitive(p) } : undefined : undefined, F.prune({ keepLeaves: true, keepAttributes: true }))
await io.write(raw + '/room.glb', doc); await unpack(doc); await io.write(raw + '/room-plain.glb', doc)
console.log((fs.statSync(raw + '/room.glb').size / 1024).toFixed(0), 'KB, was', (fs.statSync(src).size / 1024).toFixed(0))

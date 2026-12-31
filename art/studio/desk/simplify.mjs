// Fewer triangles for the desk's pieces, each part within its own distance (mm) of the full model.
//   STUDIO_NODE=<checkout with node_modules> node art/studio/desk/simplify.mjs <raw>
import { createRequire } from 'module'
import { pathToFileURL } from 'url'
import fs from 'fs'
import path from 'path'
const need = createRequire(path.resolve(process.env.STUDIO_NODE || '.', 'node_modules/@gltf-transform/cli/package.json')), { MeshoptSimplifier: S } = await import(pathToFileURL(need.resolve('meshoptimizer')).href), raw = process.argv[2]
await S.ready
const parts = JSON.parse(fs.readFileSync(raw + '/shape.json', 'utf8')), bin = fs.readFileSync(raw + '/shape.bin'), out = [], total = {}, names = {}
let at = 0
for (const p of parts) {
  const cut = (T, from, n) => new T(bin.buffer.slice(bin.byteOffset + from, bin.byteOffset + from + n * 4)), V = cut(Float32Array, p.at, p.verts * 3), F = cut(Uint32Array, p.at + p.verts * 12, p.tris * 3), U = p.uv ? cut(Float32Array, p.at + p.verts * 12 + p.tris * 12, p.verts * 2) : null
  const flags = ['ErrorAbsolute', 'Prune'], e = p.mm / 1000, [I] = U ? S.simplifyWithAttributes(F, V, 3, U, 2, [.02, .02], null, 0, e, flags) : S.simplify(F, V, 3, 0, e, flags)
  const map = new Map(), idx = new Uint32Array(I.length); I.forEach((v, i) => { if (!map.has(v)) map.set(v, map.size); idx[i] = map.get(v) })
  const v = new Float32Array(map.size * 3), u = U && new Float32Array(map.size * 2); for (const [a, b] of map) { v.set(V.subarray(a * 3, a * 3 + 3), b * 3); u?.set(U.subarray(a * 2, a * 2 + 2), b * 2) }
  out.push(Buffer.from(v.buffer), Buffer.from(idx.buffer), ...(u ? [Buffer.from(u.buffer)] : [])); const n = I.length / 3; Object.assign(p, { at, verts: map.size, tris: n }); at += v.byteLength + idx.byteLength + (u?.byteLength ?? 0)
  total[p.group] = (total[p.group] ?? 0) + n; const k = p.name.split('.')[0]; names[k] = (names[k] ?? 0) + n
}
fs.writeFileSync(raw + '/low.bin', Buffer.concat(out)); fs.writeFileSync(raw + '/low.json', JSON.stringify(parts)); console.log(total, Object.entries(names).sort((a, b) => b[1] - a[1]).slice(0, 70).map((q) => q.join(' ')).join(', '))

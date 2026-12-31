// Takes the old bag out of the console's raw file and puts the one from bagweb.py in. Nothing else in the file is touched.
//   STUDIO_NODE=<checkout with node_modules> node art/studio/table/bagweb.mjs <raw table.glb> <bag folder>
//   ... bagweb.mjs light <bag folder> <folder for the maps>        the light maps of `bagweb.py ... map`
// <bag folder>/wide/table.glb is for computers, <bag folder>/tall/table.glb, with fewer triangles in the bag, for phones. pack.mjs finishes both.
import { createRequire } from 'module'
import { pathToFileURL } from 'url'
import fs from 'fs'
import path from 'path'
const at = path.resolve(process.env.STUDIO_NODE || '.'), need = createRequire(path.join(at, 'package.json')), cli = createRequire(path.join(at, 'node_modules/@gltf-transform/cli/package.json')), load = async (n, r = need) => import(pathToFileURL(r.resolve(n)).href)
const { NodeIO } = await load('@gltf-transform/core'), { ALL_EXTENSIONS, KHRTextureTransform } = await load('@gltf-transform/extensions'), F = await load('@gltf-transform/functions'), { MeshoptSimplifier } = await load('meshoptimizer', cli), sharp = need('sharp')
if (process.argv[2] === 'light') {      // the maps as ../table/publish.mjs writes them
  const [, , , from, out] = process.argv; for (const [g, w, quality] of [['table', 1536, 66], ['shell', 2048, 84], ['rest', 1792, 66]]) if (fs.existsSync(`${from}/map_${g}.png`)) console.log(g, (await sharp(`${from}/map_${g}.png`).removeAlpha().resize(w, w, { withoutEnlargement: true }).avif({ quality, effort: 7, chromaSubsampling: '4:4:4' }).toFile(`${out}/${g}-night.avif`)).size)
  process.exit(0)
}
const [from, dir] = process.argv.slice(2), { side, spot } = JSON.parse(fs.readFileSync(path.join(dir, 'bag.json'), 'utf8'))
await MeshoptSimplifier.ready
const CLOTH = (process.env.BAG_CLOTH ?? '.106,.109,.119').split(',').map(Number), ROUGH = +(process.env.BAG_ROUGH ?? .5), KEEP = +(process.env.BAG_KEEP ?? .72)      // weave .42 times this; the page has no sheen of cloth, so half of it is in the colour, half in the gloss
const METAL = [.075, .075, .077], HARD = [.016, .016, .017], byte = (c) => Math.round(255 * (c <= .0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - .055))
const read = (n) => { const b = fs.readFileSync(path.join(dir, n + '.bin')); const q = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); for (let i = 1; i < q.length; i += 10) q[i] = Math.max(0, q[i]); return q }      // corner by corner: place, normal, picture, light. Never below the floor: a larger file box would round everything else in it anew
for (const [name, keep] of [['wide', 1], ['tall', KEEP]]) {
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS), doc = await io.read(from), root = doc.getRoot(), buffer = root.listBuffers()[0], mesh = root.listNodes().find((n) => n.getName() === 'room_table').getMesh(), prims = mesh.listPrimitives(), of = (n) => prims.find((p) => p.getMaterial().getName() === n)
  const attr = (type, a) => doc.createAccessor().setType(type).setArray(a).setBuffer(buffer), old = of('room_canvas'), table = of('table_atlas'), count = { canvas: old.getIndices().getCount() / 3 }
  // the old bag: its cloth, and of the console's part every piece that hangs together and stands wholly before the shelf, low down
  const I = table.getIndices().getArray(), P = table.getAttribute('POSITION').getArray(), up = [], key = new Map(), find = (a) => { while (up[a] !== a) a = up[a] = up[up[a]]; return a }, id = (i) => { const k = [0, 1, 2].map((j) => Math.round(P[i * 3 + j] * 2e4)).join(); if (!key.has(k)) { key.set(k, up.length); up.push(up.length) } return key.get(k) }
  const V = Array.from({ length: P.length / 3 }, (_, i) => id(i)); for (let i = 0; i < I.length; i += 3) for (const k of [1, 2]) up[find(V[I[i]])] = find(V[I[i + k]])
  const box = new Map(); I.forEach((i) => { const g = find(V[i]), e = box.get(g) ?? { z: 9, y: -9, x0: 9, x1: -9 }; e.z = Math.min(e.z, P[i * 3 + 2]); e.y = Math.max(e.y, P[i * 3 + 1]); e.x0 = Math.min(e.x0, P[i * 3]); e.x1 = Math.max(e.x1, P[i * 3]); box.set(g, e) })
  const bag = (i) => { const e = box.get(find(V[i])); return e.z > -1.5 && e.y < .55 && e.x0 > -.4 && e.x1 < .4 }, left = []; for (let i = 0; i < I.length; i += 3) if (!bag(I[i])) left.push(I[i], I[i + 1], I[i + 2])
  count.parts = (I.length - left.length) / 3
  mesh.removePrimitive(old); const gone = old.getMaterial(), pictures = [gone.getBaseColorTexture(), gone.getNormalTexture()]; old.dispose(); gone.dispose(); pictures.forEach((t) => t.dispose())
  // what is no cloth joins the console's part
  const cut = (a, w, o, n) => { const q = new Float32Array(a.length / 10 * n); for (let i = 0; i < a.length / 10; i++) for (let j = 0; j < n; j++) q[i * n + j] = a[i * 10 + o + j]; return q }, atlas = read('atlas'), n0 = P.length / 3
  for (const [s, o, n] of [['POSITION', 0, 3], ['NORMAL', 3, 3], ['TEXCOORD_0', 6, 2], ['TEXCOORD_1', 8, 2]]) { const a = table.getAttribute(s), q = a.getArray(), add = cut(atlas, 10, o, n), out = new Float32Array(q.length + add.length); out.set(q); out.set(add, q.length); a.setArray(out) }
  const c = table.getAttribute('COLOR_0'), cq = c.getArray(), full = new cq.constructor(cq.length + atlas.length / 10 * c.getElementSize()); full.fill(cq[0]); full.set(cq); c.setArray(full)
  table.setIndices(attr('SCALAR', new Uint32Array([...left, ...Array.from({ length: atlas.length / 10 }, (_, i) => n0 + i)])))
  // the cloth: weave that repeats, relief and shade once
  const cloth = read('cloth'), picture = (n) => doc.createTexture(n).setMimeType('image/png').setImage(fs.readFileSync(path.join(dir, n + '.png'))), m = doc.createMaterial('room_bag').setBaseColorFactor([...CLOTH, 1]).setRoughnessFactor(ROUGH).setMetallicFactor(0).setBaseColorTexture(picture('bag_weave')).setNormalTexture(picture('bag_normal')).setNormalScale(1.25).setOcclusionTexture(picture('bag_shade'))
  m.getBaseColorTextureInfo().setExtension('KHR_texture_transform', doc.createExtension(KHRTextureTransform).createTransform().setScale([side, side]))
  let p = doc.createPrimitive().setMaterial(m).setIndices(attr('SCALAR', Uint32Array.from({ length: cloth.length / 10 }, (_, i) => i))); for (const [s, o, n, t] of [['POSITION', 0, 3, 'VEC3'], ['NORMAL', 3, 3, 'VEC3'], ['TEXCOORD_0', 6, 2, 'VEC2'], ['TEXCOORD_1', 8, 2, 'VEC2']]) p.setAttribute(s, attr(t, cut(cloth, 10, o, n)))
  F.weldPrimitive(p); if (keep < 1) { p = F.simplifyPrimitive(p, { simplifier: MeshoptSimplifier, ratio: keep, error: .012, lockBorder: false }); F.compactPrimitive(p) } mesh.addPrimitive(p); count.cloth = p.getIndices().getCount() / 3; count.new = atlas.length / 30
  // label, metal and plastic in the console's picture, in the empty rows under the single colours
  const t = root.listTextures().find((q) => q.getName() === 'table_color'), flat = (s, c) => ({ input: { create: { width: s[2], height: s[3], channels: 3, background: { r: byte(c[0]), g: byte(c[1]), b: byte(c[2]) } } }, left: s[0], top: 2048 - s[1] - s[3] })
  t.setImage(await sharp(Buffer.from(t.getImage())).composite([{ input: path.join(dir, 'label.png'), left: spot.label[0], top: 2048 - spot.label[1] - spot.label[3] }, flat(spot.metal, METAL), flat(spot.hard, HARD)]).png().toBuffer())
  fs.mkdirSync(path.join(dir, name), { recursive: true }); await io.write(path.join(dir, name, 'table.glb'), doc); console.log(name, 'old bag', count.canvas + count.parts, 'triangles, new bag', count.cloth + count.new, JSON.stringify(count))
}

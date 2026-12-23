// The published, properly lit corner with the ritual's own sleeves and records in it. Neither set of nodes is lightmapped, so no bake is needed.
// node merge_records.mjs <published model.glb> <model.glb with the ritual's nodes> <out.glb>
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { copyToDocument, meshopt, prune, unpartition } from '@gltf-transform/functions'
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer'
const [a, b, out] = process.argv.slice(2)
await MeshoptEncoder.ready; await MeshoptDecoder.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const doc = await io.read(a), other = await io.read(b)
const find = (d, n) => d.getRoot().listNodes().find((x) => x.getName() === n)
const drop = (n) => { n.listChildren().forEach(drop); n.dispose() }
const wanted = other.getRoot().listNodes().filter((n) => /^(sleeve|record)_/.test(n.getName()))
const spindle = find(doc, 'tt_record'), scene = doc.getRoot().listScenes()[0]
spindle.listChildren().forEach(drop)
for (const n of wanted.filter((n) => n.getName().startsWith('sleeve_'))) drop(find(doc, n.getName()))
const map = copyToDocument(doc, other, wanted)
for (const n of wanted) (n.getName().startsWith('record_') ? spindle : scene).addChild(map.get(n))
await doc.transform(unpartition(), prune({ keepLeaves: true, keepAttributes: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium' }))
await io.write(out, doc); console.log('merged', wanted.length, 'nodes')

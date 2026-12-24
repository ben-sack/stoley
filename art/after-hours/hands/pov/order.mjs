// Puts the arm's vertices in the order a graphics card likes, before anything else counts on their numbers.
// node order.mjs <work folder>: reads order.index.u32, writes order.index.new.u32 and order.remap.u32 (old number -> new number)
import fs from 'fs'
import { MeshoptEncoder } from 'meshoptimizer'
await MeshoptEncoder.ready
const d = process.argv[2], b = fs.readFileSync(`${d}/order.index.u32`), index = new Uint32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length))
const [remap, unique] = MeshoptEncoder.reorderMesh(index, true, true)
fs.writeFileSync(`${d}/order.index.new.u32`, index); fs.writeFileSync(`${d}/order.remap.u32`, remap.subarray(0, Math.max(...index) + 1)); console.log('reordered', unique, 'vertices')

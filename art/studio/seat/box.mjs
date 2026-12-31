// The STOLEY-01 where it stands in the room, without a browser, for pinch.mjs and knobs.mjs.
import { readFileSync } from 'fs'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
globalThis.self = globalThis; globalThis.Image = class { set src(_) { this.width = this.height = 1; setTimeout(() => this.onload?.()) } }
const file = (p) => { const b = readFileSync(new URL('../../../public/studio/' + p, import.meta.url)); return b }, scene = JSON.parse(file('scene.json'))
await MeshoptDecoder.ready
const glb = file('stoley01.glb'), loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
loader.register(() => ({ name: 'none', loadTexture: () => Promise.resolve(new THREE.Texture()) }))
export const box = (await loader.parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.length), '')).scene
const at = scene.placements.stoley01
box.position.fromArray(at.position); box.quaternion.fromArray(at.quaternion); box.updateMatrixWorld(true)
export const names = ['knob_track_0', 'knob_track_1', 'knob_track_2', 'knob_track_3', 'knob_tempo', 'knob_swing', 'knob_level']
/** The knob's outline: its radius at each half millimetre under its top. */
export function outline(node) {
  const R = [], v = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), back = node.matrixWorld.clone().invert(); let top = -9
  node.traverse((m) => { if (m.geometry) { m.geometry.computeBoundingBox(); top = Math.max(top, m.geometry.boundingBox.max.y) } })
  node.traverse((m) => { if (!m.geometry) return; const p = m.geometry.attributes.position, ix = m.geometry.index; for (let i = 0; i < ix.count; i += 3) for (const [q, r] of [[0, 1], [1, 2], [2, 0]]) { a.fromBufferAttribute(p, ix.getX(i + q)); b.fromBufferAttribute(p, ix.getX(i + r)); for (let k = 0; k <= 20; k++) { v.lerpVectors(a, b, k / 20); const h = Math.round((top - v.y) * 2000); R[h] = Math.max(R[h] ?? 0, Math.hypot(v.x, v.z)) } } })
  return R
}

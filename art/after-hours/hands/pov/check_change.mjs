// Where the steps meet: does anything that can be seen jump, does it start and end in the timeline's own states, and is it the same without hands?
// node check_change.mjs <work folder>
import fs from 'fs'
import { register } from 'module'
import * as THREE from 'three'
register('data:text/javascript,' + encodeURIComponent("export async function load(u,c,n){ if(u.endsWith('.json')) return {format:'module',shortCircuit:true,source:'export default '+(await import('fs')).readFileSync(new URL(u),'utf8')}; return n(u,c)}"))
const { buildChange, shelved } = await import('./change.mjs'), data = JSON.parse(fs.readFileSync(process.argv[2] + '/pov.json')), SP = new THREE.Vector3(-0.655, 0.8463, -1.7), S = { kilimanjaro: -1.19, annie: -0.845, 'seeking-pleasure': -0.5, 'push-that': -0.155, yesu: 0.19, 'test-loop-a': null }, id = (n) => n && { id: n, slotX: S[n] }
const disc = Array.from({ length: 48 }, (_, i) => new THREE.Vector3(0.15 * Math.cos(i * 0.131), 0, 0.15 * Math.sin(i * 0.131))), card = [0, 0.1575, 0.315].flatMap((y) => [-0.157, 0, 0.157].map((x) => new THREE.Vector3(x, y, 0))), hand = ['hand', 'fore'].length
let bad = 0
for (const [aspect, from, to, needle] of [[1.6, 'annie', 'seeking-pleasure', null], [1.6, 'yesu', 'kilimanjaro', -0.7], [1.6, null, 'yesu', null], [1.6, 'push-that', 'test-loop-a', -0.948], [0.462, 'annie', 'seeking-pleasure', -0.6], [0.462, 'kilimanjaro', 'yesu', null]]) {
  const c = buildChange({ from: id(from), to: id(to), needle, aspect }, data), bare = buildChange({ from: id(from), to: id(to), needle, aspect }), worst = [], cam = new THREE.PerspectiveCamera(50, aspect, 0.05, 16); let last = null, same = true
  for (let i = 0; i <= Math.ceil(c.duration * 120); i++) {
    const t = i / 120, f = c.at(t), n = {}; if (JSON.stringify(f.nodes) !== JSON.stringify(bare.at(t).nodes)) same = false
    cam.fov = f.eyes.fov; cam.position.set(...f.eyes.position); cam.lookAt(...f.eyes.target); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); const seen = (p) => { const q = p.clone().project(cam); return Math.abs(q.x) < 1 && Math.abs(q.y) < 1 && q.z < 1 }
    for (const [k, v] of Object.entries(f.nodes)) { if (k === 'arm') continue; const q = new THREE.Quaternion(...v.rotation), o = new THREE.Vector3(...v.position).add(k.startsWith('record') ? SP : new THREE.Vector3()), inside = k.startsWith('record') && !v.visible; const pts = (k.startsWith('record') ? disc : card).map((p) => p.clone().applyQuaternion(q).add(o)); n[k] = { pts, on: v.visible && !inside && pts.some(seen) } }
    for (const s of ['left', 'right']) if (f[s]) { const b = f[s].bones, tip = new THREE.Vector3(0, 0, 0).copy(b.hand.p), far = b.fore.p; const pts = [tip, tip.clone().lerp(far, 0.5), far.clone(), tip.clone().addScaledVector(tip.clone().sub(far).normalize(), 0.16)]; n[s] = { pts, on: pts.some(seen) } }
    if (last) for (const k of new Set([...Object.keys(n), ...Object.keys(last)])) { const a = last[k], b = n[k]; if (!a?.on && !b?.on) continue; const d = a && b && a.on !== undefined && b.on !== undefined ? Math.max(...a.pts.map((p, j) => p.distanceTo(b.pts[j]))) * 120 : 99; const show = (a?.on ?? false) !== (b?.on ?? false) && d < 6 ? 0 : d; if (show > 5) worst.push([k, t.toFixed(2) + (a?.on ? ' old seen' : '') + (b?.on ? ' new seen' : ''), show === 99 ? 'appears or vanishes in the picture' : show.toFixed(1) + ' m/s']) }
    last = n
  }
  const A = c.at(0).nodes, Z = c.at(c.duration).nodes, near = (a, b) => Math.max(...a.position.map((v, i) => Math.abs(v - b.position[i])), 1 - Math.abs(a.rotation.reduce((x, v, i) => x + v * b.rotation[i], 0))), seat = { position: [0, 0, 0], rotation: [0, 0, 0, 1] }, off = []
  if (from) off.push(near(A['record_' + from], seat)); off.push(near(Z['record_' + to], seat)); if (S[to] !== null) off.push(near(A['sleeve_' + to], shelved(S[to])), near(Z['sleeve_' + to], shelved(S[to]))); if (from && Z['record_' + from].visible) off.push(9)
  const wrong = worst.length || !same || Math.max(...off) > 1e-4; bad += !!wrong
  console.log(aspect === 1.6 ? 'wide ' : 'phone', from ?? 'empty', '->', to, 'needle', needle, '|', c.duration.toFixed(2), 's | ends off by', Math.max(...off).toExponential(0), 'm | same without hands', same, '| jumps', worst.length ? JSON.stringify(worst.slice(0, 5)) : 'none')
}
process.exit(bad ? 1 : 0)

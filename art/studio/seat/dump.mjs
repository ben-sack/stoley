// Moments of seat.mjs as plain points, for look.py. From a checkout with node_modules:
//   node art/studio/seat/dump.mjs <controls.json from room.py> <out folder> <rests | play | film | taps>
// rests: the resting hands. play: chords and pads. film: one press and the way to the keys, picture by picture. taps: every control and every way, for measuring.
import fs from 'fs'
import * as THREE from 'three'
import { data, faces, points, pictures, uv, woven } from './arm.mjs'
const { createSeat, keyOf } = await import('./seat.mjs')
const [file, out, what = 'rests'] = process.argv.slice(2), controls = JSON.parse(fs.readFileSync(file)), chunks = [], moments = []; let size = 0
const keep = (a) => { const b = Buffer.from(new Float32Array(a).buffer), at = size; chunks.push(b); size += b.length; return [at / 4, a.length] }
fs.mkdirSync(out, { recursive: true })
const bends = {}, axis = new THREE.Vector3(...data.axis)
/** Degrees between the hand and the forearm. In the approved record change it is at most 57. */
const bend = (b, side) => { const a = axis.clone(); if (side === 'left') a.x *= -1; const far = (n) => a.clone().applyQuaternion(new THREE.Quaternion().copy(b[n].q)); return Math.round(far('hand').angleTo(far('fore')) * 57.2958) }
const pad = (n) => ({ name: n, position: controls[n].top, up: controls[n].up }), of = (n) => (typeof n === 'number' ? keyOf(n) : pad(n))
/** The desk as the page shows it: a panel covers the right 46 percent of a wide picture and the lower half of a tall one, so the eyes' own axis runs through the middle of what is
 *  left: `axis`, as shares from left and top. fov is that of the whole picture. close: the same eyes, a longer lens. */
const DESK = { position: [0.95, 1.25, -0.12], target: [1.41, 0.74, -0.01] }
const K = { position: [0.84, 1.24, -0.4], target: [1.4, 0.75, -0.46], fov: 48 }, KT = { position: [0.96, 1.2, -0.56], target: [1.36, 0.76, -0.6], fov: 2 * Math.atan(Math.tan(19 * Math.PI / 180) * 844 / 614) * 180 / Math.PI, axis: [0.5, 307 / 844] }
export const EYES = {
  desk: { wide: { ...DESK, fov: 51, axis: [0.27, 0.5] }, tall: { ...DESK, fov: 2 * Math.atan(Math.tan(24.5 * Math.PI / 180) * 844 / 430) * 180 / Math.PI, axis: [0.5, 215 / 844] }, close: { ...DESK, target: [1.275, 0.8, -0.01], fov: 26 } },
  keys: { wide: K, tall: KT, close: { ...K, target: [1.25, 0.81, -0.67], fov: 27 } },
}
function moment(name, seat, place, shape) {
  const f = seat.now, m = { name, eyes: EYES[place][shape], screen: shape, nodes: {}, press: f?.press ?? [] }
  for (const side of ['left', 'right']) if (f?.[side]) { const p = points(f[side], side); m[side] = { arm: keep(p.arm), cloth: keep(p.cloth), uv: keep(p.uv) }; (bends[place] ??= {})[side] = Math.max(bends[place][side] ?? 0, bend(f[side].bones, side)) }
  moments.push(m)
}
const start = (place) => { const s = createSeat(); s.setHands(data); s.show(place, true); s.advance(0); return s }, run = (s, t) => { for (let i = Math.round(t * 120); i > 0; i--) s.advance(1 / 120) }
if (what === 'rests') for (const place of ['desk', 'keys']) for (const shape of ['close', 'wide', 'tall']) moment(`${place}-${shape}`, start(place), place, shape)
if (what === 'play') for (const [name, place, on] of [['am9', 'keys', [45, 60, 64, 71]], ['c69', 'keys', [48, 57, 62, 64]], ['black', 'keys', [54, 66, 70]], ['bass', 'desk', ['pad_3_05']], ['kick', 'desk', ['pad_0_04', 'pad_0_12']], ['go', 'desk', ['transport_play']]]) for (const shape of ['close', 'wide']) { const s = start(place); on.forEach((n) => s.down(of(n))); run(s, 0.8); moment(`${name}-${shape}`, s, place, shape) }
if (what === 'film') { const s = start('desk'); s.down(of('pad_0_13')); for (let i = 0; i < 10; i++) { moment(`film-${i}`, s, 'desk', 'wide'); run(s, 0.05) } const o = start('desk'); o.show('keys'); for (let i = 0; i < 8; i++) { moment(`over-${i}`, o, i < 4 ? 'desk' : 'keys', 'wide'); run(o, 0.25) } }
// every control for measuring: on the way without hover, and down; the ways between the two places
if (what === 'taps') {
  for (const n of [...Object.keys(controls).filter((k) => /^(pad|transport|knob_(tempo|swing|level))/.test(k)).sort(), ...Array.from({ length: 49 }, (_, i) => 36 + i)]) { const s = start(typeof n === 'number' ? 'keys' : 'desk'), place = s.place; s.down(of(n)); let side = 'both', t = 0; for (const at of [0.1, 0.2, 0.3, 0.4, 0.55, 0.75]) { run(s, at - t); t = at; moment(`${of(n).name}|${at}|${side}`, s, place, 'wide') } s.up(of(n)); run(s, 0.06); moment(`${of(n).name}|up|both`, s, place, 'wide') }
  for (const [a, b] of [['desk', 'keys'], ['keys', 'desk'], ['desk', null], ['keys', null]]) { const s = start(a); s.show(b); for (let i = 1; i < 12; i++) { run(s, b ? 0.16 : 0.09); moment(`${a}-${b ?? 'away'}|${i}|both`, s, a, 'wide') } }
}
fs.writeFileSync(`${out}/hands.json`, JSON.stringify({ moments, faces, uv: keep(uv), skinTile: data.skinTile, clothFaces: { left: woven.left.index, right: woven.right.index } })); fs.writeFileSync(`${out}/hands.bin`, Buffer.concat(chunks)); if (!fs.existsSync(`${out}/skin_color.png`)) await pictures(out)
console.log('wrist at most', JSON.stringify(bends), moments.length, 'moments,', (size / 1e6).toFixed(1), 'MB')

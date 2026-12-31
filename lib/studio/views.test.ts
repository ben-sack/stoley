import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mix, turn, opening, path, frameHands, above, resolution, laid, left, type Path, type Quad, heard } from './views'
import type { View, V3 } from '../after-hours/scene-manifest'

test('camera blends can reuse the preceding shot without changing the exported poses', () => {
  const a: View = { position: [1, 2, 3], target: [-1, -2, -3], fov: 50 }
  const b: View = { position: [2, 4, 6], target: [0, 1, 0], fov: 40 }
  const out: View = { position: [0, 0, 0], target: [0, 0, 0], fov: 0 }
  assert.equal(mix(a, b, .5, out), out)
  assert.deepEqual(mix(out, b, .5, out), mix(a, b, .75))
  assert.deepEqual(a.position, [1, 2, 3])
  assert.deepEqual(b.target, [0, 1, 0])
})

test('resolution steps down on sustained slow motion, never on video or a pause', () => {
  const quality = resolution()
  let ratio = 1.5
  for (let i = 0; i < 20; i++) ratio = quality(ratio, .042, false)
  for (let i = 0; i < 11; i++) ratio = quality(ratio, .03, true)
  assert.equal(quality(ratio, 1, true), 1.5)
  for (let i = 0; i < 12; i++) ratio = quality(ratio, .03, true)
  assert.equal(ratio, 1)
  for (let i = 0; i < 48; i++) ratio = quality(ratio, .03, true)
  assert.equal(ratio, .75)
})

test('phone shots fill the part of the stage above the panel', () => {
  assert.equal(above(800, 400, 400, 1), 2)
  assert.equal(above(800, 400, 300, 1), 2) // too narrow for the shot: step back
  assert.equal(above(800, 400, 500, 1), 800 / 300)
})

test('scroll path is reversible, motion reduction cuts at each midpoint', () => {
  const rest = { pull: 0, room: 0, listen: 0, keys: 0, make: 0, look: 0 }
  assert.deepEqual(path(-50, 200, 300, 400, 500, false), rest)
  const listen = path(200, 200, 300, 400, 500, false)
  assert.deepEqual(listen, { pull: 1, room: 1, listen: 1, keys: 0, make: 0, look: 0 })
  for (let i = 0; i <= 500; i++)
    assert.ok(Object.values(path(i, 200, 300, 400, 500, true)).every(t => t === 0 || t === 1))
  assert.deepEqual(path(200, 200, 300, 400, 500, false), listen)
})

test('full stage covers the viewport and lands at the exact glass centre', () => {
  const glass = { x: .41, y: .56, w: .24, h: .28 }
  for (const [w, h] of [[1440, 900], [390, 844], [800, 840], [1920, 860]]) {
    const aspect = w / h < .9 ? 390 / 844 : 1.6
    const first = opening(w, h, glass, aspect, 0)
    assert.ok(first.width * glass.w >= w - 1e-6 && first.height * glass.h >= h - 1e-6)
    const end = opening(w, h, glass, aspect, 1)
    assert.ok(Math.abs(end.x - (w - end.width) / 2 - end.width * glass.x) < 1e-6)
    assert.ok(Math.abs(end.y - (h - end.height) / 2 - end.height * glass.y) < 1e-6)
  }
})

test('phone corrections affect the lens only and leave desktop untouched', () => {
  const eyes: View = { position: [-.54, 1.6, -1.13], target: [-.54, .95, -1.9], fov: 93 }
  const wide = frameHands(eyes, 'record-down', 1, 1.6)
  const phone = frameHands(eyes, 'record-down', 1, .46)
  assert.equal(wide, eyes)
  assert.ok(phone.position[2] > eyes.position[2])
  assert.equal(mix(wide, phone, 0), wide)
  assert.equal(mix(wide, phone, 1), phone)
})

test('both wrists fit when sleeve and record separate on a phone', () => {
  const eyes: View = { position: [-.54, 1.6, -1.13], target: [-.54, .95, -1.9], fov: 93 }
  for (const aspect of [.39, 390 / 844, .66]) {
    const v = frameHands(eyes, 'sleeve-and-record-out', 2.54, aspect)
    // A conservative .84 m axial depth at the two wrist pivots in the
    // live fetch track. Include another 35 mm either side of the joint.
    const half = .84 * Math.tan(v.fov * Math.PI / 360) * aspect
    for (const x of [-.93, -.16]) assert.ok(Math.abs(v.position[0] - x) + .035 < half + .001)
  }
})

test('turning the head keeps the eyes still and passes the television', () => {
  const eye: V3 = [.72, 1.2, -.2]
  const left: View = { position: eye, target: [-.36, .9, -1.8], fov: 44 }
  const right: View = { position: eye, target: [1.6, .82, -.25], fov: 56 }
  const out: View = { position: [0, 0, 0], target: [0, 0, 0], fov: 0 }
  const yaw = (v: View) => Math.atan2(v.target[0] - v.position[0], v.position[2] - v.target[2])
  let before = yaw(left)
  for (let i = 1; i <= 20; i++) {
    const now = turn(left, right, i / 20, out)
    assert.deepEqual(now.position, eye)
    assert.ok(yaw(now) > before)
    before = yaw(now)
  }
  right.target.forEach((n, i) => assert.ok(Math.abs(n - out.target[i]) < 1e-9))
  // Chained moves write into the shot they start from.
  assert.equal(turn(out, left, 1, out), out)
  left.target.forEach((n, i) => assert.ok(Math.abs(n - out.target[i]) < 1e-9))
})

test('the clip is laid corner to corner on the glass', () => {
  const to: Quad = [[110, 60], [390, 75], [380, 300], [120, 280]], w = 300, h = 200
  const m = laid(w, h, to).slice(9, -1).split(',').map(Number)
  ;[[0, 0], [w, 0], [w, h], [0, h]].forEach(([x, y], i) => {
    const k = m[3] * x + m[7] * y + m[15]
    assert.ok(Math.abs((m[0] * x + m[4] * y + m[12]) / k - to[i][0]) < 1e-3)
    assert.ok(Math.abs((m[1] * x + m[5] * y + m[13]) / k - to[i][1]) < 1e-3)
  })
})

test('his hands are gone before the eyes are far from where they worked', () => {
  const at = (p: Partial<Path>): Path => ({ pull: 1, room: 1, listen: 1, keys: 0, make: 0, look: 0, ...p })
  assert.equal(left.keys(at({ keys: 1 })), 0)
  assert.equal(left.keys(at({ keys: 1, make: .14 })), 1)
  assert.equal(left.keys(at({ keys: .8 })), 1)
  assert.equal(left.desk(at({ keys: 1, make: 1 })), 0)
  assert.equal(left.desk(at({ keys: 1, make: 1, look: .12 })), 1)
  assert.equal(left.deck(at({})), 0)
  assert.equal(left.deck(at({ keys: .1 })), 1)
})

test('the beat is whole in the room and gone once Shows fills the picture', () => {
  assert.equal(heard(4000, 5000, 900), 1)
  assert.ok(heard(4450, 5000, 900) > 0 && heard(4450, 5000, 900) < 1)
  assert.equal(heard(4800, 5000, 900), 0)
  assert.equal(heard(9000, 5000, 900), 0)
})

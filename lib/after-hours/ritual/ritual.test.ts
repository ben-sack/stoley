import assert from 'node:assert/strict'
import test from 'node:test'
import { Box3, Matrix4, Quaternion, Ray, Vector3 } from 'three'
import { VIEWS } from '../scene-manifest'
import { ITEMS, SLEEVE_IDS } from '../content'
import { disc, jacket, SPINDLE } from './paths'
import { RitualPlayer } from './player'
import { buildRitual, rest, type RitualFrame } from './timeline'

const ids = ITEMS.map((i) => i.id)
const names = ['sleeve-out', 'record-out', 'old-record-off', 'old-record-home', 'record-down', 'sleeve-home']

// Conservative oriented bounds. Every pitch is about X. A spinning disc
// fits the same square for every angle about its normal. In YZ test both
// pairs of separating axes, including the thin faces inside each pocket.
function box(id: string, x: number, y: number, z: number, w: number, h: number, d: number, pitch = 0) {
  const c = Math.cos(pitch), s = Math.sin(pitch)
  return { id, x, y, z, w: w / 2, h: h / 2, d: d / 2, c, s }
}
type Box = ReturnType<typeof box>
function separate(a: Box, b: Box) {
  const y = a.y - b.y, z = a.z - b.z
  const c = Math.abs(a.c * b.c + a.s * b.s), s = Math.abs(a.s * b.c - a.c * b.s)
  return Math.abs(y * a.c + z * a.s) >= a.h + c * b.h + s * b.d - 1e-9 ||
    Math.abs(z * a.c - y * a.s) >= a.d + s * b.h + c * b.d - 1e-9
}

const fixtures = [
  box('shelf', -0.5, 1.20, -1.957, 1.78, 0.022, 0.085),
  box('lip', -0.5, 1.204, -1.919, 1.78, 0.024, 0.01),
  box('lamp', -1.14, 0.923, -1.72, 0.26, 0.412, 0.26),
  box('arm at rest', -0.44, 0.85, -1.70, 0.08, 0.088, 0.34),
  box('platter', -0.655, 0.8231, -1.70, 0.307, 0.0462, 0.307),
  box('console', -0.5, 0.36, -1.72, 1.7, 0.72, 0.46),
  box('amplifier', 0.045, 0.80, -1.72, 0.43, 0.16, 0.33),
  box('back wall', -0.5, 1, -2.05, 3, 2, 0.1),
]

function clear(frame: RitualFrame) {
  const bodies = fixtures.slice()
  function check(a: Box) {
    for (const b of bodies) {
      if (a.id === b.id || Math.abs(a.x - b.x) >= a.w + b.w) continue
      if (!separate(a, b) && !separate(b, a)) {
        assert.fail(JSON.stringify({ a, b, t: frame.time, motion: frame.motion }))
      }
    }
    bodies.push(a)
  }
  for (const id of SLEEVE_IDS) {
    const pose = frame.nodes[jacket(id)]
    const [x, y, z] = pose.position!
    const pitch = 2 * Math.asin(pose.rotation![0])
    const c = Math.cos(pitch), s = Math.sin(pitch)
    const panel = (dx: number, dy: number, dz: number, w: number, h: number, d: number) =>
      check(box(id, x + dx, y + dy * c - dz * s, z + dy * s + dz * c, w, h, d, pitch))
    for (const sign of [-1, 1]) {
      panel(0, 0.1575, sign * 0.002175, 0.315, 0.315, 0.00075)
      panel(0, 0.1575 + sign * 0.1572, 0, 0.315, 0.0006, 0.0036)
    }
    panel(-0.1572, 0.1575, 0, 0.0006, 0.315, 0.0036)
  }
  for (const id of ids) {
    const { position, rotation } = frame.nodes[disc(id)]
    const [x, y, z] = position!
    const [qx, qy, qz, qw] = rotation!
    const c = 1 - 2 * (qx * qx + qz * qz), s = 2 * (qx * qw + qy * qz)
    check(box(disc(id), x + SPINDLE[0], y + SPINDLE[1] + c * 0.00105, z + SPINDLE[2] + s * 0.00105,
      0.3016, 0.0021, 0.3016, Math.atan2(s, c)))
    if (Math.abs(x) < 0.1544 && Math.abs(z) < 0.1544 && y - Math.abs(s) * 0.1508 < 0.0111) {
      assert.ok(Math.hypot(x, z, s) < 1e-9, 'spindle must clear the hole before tilting')
    }
  }
}

test('all changes, 120 Hz including hidden discs inside sleeves', () => {
  for (const source of ids) for (const goal of ids) {
    if (source === goal) continue
    const a = buildRitual(rest(source), goal)
    assert.ok(a.duration >= 3 && a.duration <= 4)
    assert.deepEqual(a.at(-1).nodes, rest(source).nodes)
    assert.deepEqual(a.at(99).nodes, rest(goal).nodes)
    assert.deepEqual(a.at(a.duration).grips, [])
    const times = a.beats.map(b => b.start + b.duration / 2)
    const shuffled = times.map(t => a.at(t)).reverse()
    for (const f of shuffled) {
      assert.deepEqual(a.at(f.time), f)
      assert.equal(f.grips.length, new Set(f.grips.map(g => g.hand)).size)
      assert.ok(f.grips.every(g => f.nodes[g.node]))
    }
    for (let i = 0; i < a.duration * 120; i++) clear(a.at(i / 120))
    clear(a.at(a.duration))
  }
})

test('seeking holds, rapid retargeting is continuous and latest wins, reduced motion cuts', () => {
  const p = new RitualPlayer('annie')
  p.play('yesu')
  assert.deepEqual(p.beats.map(b => b.name), names)
  p.seek(1.49)
  const held = p.get()
  p.advance(1, 0)
  p.interrupt('yesu')
  assert.deepEqual(p.get(), held)
  p.resume()
  for (let i = 0; i < 100; i++) {
    p.advance(((i * 71) % 100) / 100 * p.duration, 0)
    const before = p.get().frame
    const id = ids[i % ids.length]
    p.interrupt(id)
    assert.deepEqual(p.get().frame.nodes, before.nodes)
    p.advance(1e-9, 0)
    for (const [name, n] of Object.entries(before.nodes)) {
      const next = p.get().frame.nodes[name]
      if (n.visible === false && next.visible === false) continue
      for (const key of ['position', 'rotation'] as const) {
        assert.ok(n[key]!.every((v, j) => Math.abs(v - next[key]![j]) < 1e-6), name)
      }
    }
    clear(p.get().frame)
  }
  p.skip()
  assert.deepEqual(p.get().frame.nodes, rest(p.get().goal).nodes)
  p.play('annie')
  p.setReduced(true)
  p.interrupt('test-loop-b')
  assert.deepEqual(p.get().frame.nodes, rest('test-loop-b').nodes)
  assert.equal(p.get().status, 'idle')
  assert.deepEqual(p.get().frame.grips, [])
})

test('arbitrary platter yaw, spin-down and landing', () => {
  for (const angle of [-39, -Math.PI, 0.02, 1, 6.27]) {
    const p = new RitualPlayer('annie')
    p.advance(1, angle)
    const start = p.get().frame
    p.play('yesu')
    assert.deepEqual(p.get().frame.nodes, start.nodes)
    const path = buildRitual(start, 'yesu')
    const cancelled = buildRitual(path.at(0.7), 'annie')
    assert.deepEqual(cancelled.at(cancelled.duration).nodes, start.nodes)
    for (let i = 1; i <= 240; i++) {
      p.advance(1 / 60, angle - 1.5 * (1 - Math.exp(-2.2 * i / 60)))
      const frame = p.get().frame
      assert.deepEqual(frame.nodes, path.at(frame.time).nodes)
      clear(frame)
    }
    assert.deepEqual(p.get().frame.nodes, rest('yesu').nodes)
  }
})

test('reselect at every beat boundary and midway through recovery', () => {
  for (const source of ['test-loop-a', 'kilimanjaro']) {
    for (const goal of ['test-loop-b', 'yesu']) {
      const first = buildRitual(rest(source, 2.91), goal)
      for (const b of first.beats) for (const fraction of [0, 0.5, 0.999]) {
        const from = first.at(b.start + fraction * b.duration)
        const second = buildRitual(from, 'annie')
        const middle = second.at(second.duration * 0.2)
        const third = buildRitual(middle, source)
        assert.deepEqual(second.at(0).nodes, from.nodes)
        assert.deepEqual(third.at(0).nodes, middle.nodes)
        for (const change of [second, third]) {
          for (let i = 0; i < change.duration * 60; i++) clear(change.at(i / 60))
        }
        assert.deepEqual(third.at(third.duration).nodes[disc(source)].position, [0, 0, 0])
      }
    }
  }
})

test('the jacket never masks the descending disc from either cabinet camera', () => {
  const path = buildRitual(rest('annie'), 'yesu')
  const down = path.beats.find(b => b.name === 'record-down')!
  const jacketBox = new Box3(new Vector3(-0.1575, 0, -0.0024), new Vector3(0.1575, 0.315, 0.00255))
  const ray = new Ray(), hit = new Vector3(), point = new Vector3()
  const unit = new Vector3(1, 1, 1)
  for (const { position } of [VIEWS.cabinet.wide, VIEWS.cabinet.tall]) {
    for (let i = 0; i <= 120; i++) {
      const frame = path.at(down.start + down.duration * i / 120)
      const cover = frame.nodes[jacket('yesu')], vinyl = frame.nodes[disc('yesu')]
      // Cast from the camera to the label and rim in jacket space. A hit
      // beyond the vinyl is fine: the viewer sees the disc in front.
      const local = new Matrix4().compose(new Vector3(...cover.position!), new Quaternion(...cover.rotation!), unit).invert()
      const centre = new Vector3(...vinyl.position!).add(new Vector3(...SPINDLE))
      const relative = local.clone().multiply(new Matrix4().compose(centre, new Quaternion(...vinyl.rotation!), unit))
      ray.origin.fromArray(position).applyMatrix4(local)
      for (const radius of [0.05, 0.1508]) for (let j = 0; j < 72; j++) {
        const angle = j * Math.PI / 36
        point.set(Math.cos(angle) * radius, 0.0021, Math.sin(angle) * radius).applyMatrix4(relative)
        ray.lookAt(point)
        if (ray.intersectBox(jacketBox, hit)) {
          assert.ok(ray.origin.distanceTo(hit) > ray.origin.distanceTo(point), 'sleeve in front at ' + frame.time)
        }
      }
    }
  }
})

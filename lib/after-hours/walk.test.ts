import { test } from 'node:test'
import assert from 'node:assert/strict'
import layout from '../../docs/after-hours/plans/layout.json'
import { VIEWS, viewFor, type View, type ViewName } from './scene-manifest'
import { plan, poseOf, straight, type EndViews, type Pose, type Stop } from './walk'

const GAP = 0.25 // the plan's smallest distance between a camera path and any object
type Solid = { id: string; poly: [number, number][] } // plan axes: y is -z
const box = (id: string, x0: number, y0: number, x1: number, y1: number): Solid => ({ id, poly: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]] })
const round = (id: string, x: number, y: number, r: number): Solid => ({ id, poly: Array.from({ length: 24 }, (_, i) => [x + r * Math.cos((i * Math.PI) / 12), y + r * Math.sin((i * Math.PI) / 12)]) })
// The corner as in plan.py, then the back room from layout.json with the television and stand as modelled.
const solids: Solid[] = [
  box('back_wall', -2.6, 2, 1.32, 2.22), box('left_wall', -2.6, -4.1, -2.4, 2), box('right_wall', 4.5, -4, 4.7, 8.9), box('cabinet', -1.35, 1.47, 0.35, 1.95),
  box('speaker_l', -1.93, 1.5, -1.47, 1.9), box('speaker_r', 0.49, 1.5, 0.95, 1.9), round('chair', 1.187, 0.54, 0.61), round('side_table', 0.914, 1.048, 0.17),
  round('lamp_shade', 1.6, 1.38, 0.217), round('plant', -2.05, 0.91, 0.34), box('dj_booth', 3, -1.6, 3.7, 0.1), box('stand', -2.67, 2.24, -1.5, 2.83),
  ...(layout.a.solids as unknown as (Solid & { z0: number })[]).filter((s) => s.z0 < 2 && !['tv', 'tv_stand', 'pool_lamp', 'story_table'].includes(s.id)),
]
const inside = ([x, y]: [number, number], q: [number, number][]) => q.reduce((r, [x1, y1], i) => { const [x0, y0] = q[(i + q.length - 1) % q.length]; return (y0 > y) !== (y1 > y) && x < ((x1 - x0) * (y - y0)) / (y1 - y0) + x0 ? !r : r }, false)
function clearance(p: [number, number]) {
  let best = { d: Infinity, id: '' }
  for (const { id, poly } of solids) {
    let d = inside(p, poly) ? 0 : Infinity
    poly.forEach(([x0, y0], i) => { const [x1, y1] = poly[(i + 1) % poly.length], l = (x1 - x0) ** 2 + (y1 - y0) ** 2, t = Math.max(0, Math.min(1, ((p[0] - x0) * (x1 - x0) + (p[1] - y0) * (y1 - y0)) / l)); d = Math.min(d, Math.hypot(p[0] - x0 - t * (x1 - x0), p[1] - y0 - t * (y1 - y0))) })
    if (d < best.d) best = { d, id }
  }
  return best
}
const names = Object.keys(VIEWS) as ViewName[]
const sets: [string, EndViews][] = [['wide', 1.6], ['phone', 390 / 844]].map(([n, a]) => [n as string, Object.fromEntries(names.map((v) => [v, viewFor(v, a as number)])) as Record<ViewName, View>])
const pairs = names.flatMap((a) => names.filter((b) => b !== a && !straight([a], b)).map((b) => [a, b] as const))

function follow(w: ReturnType<typeof plan>, what: string, start: Pose) {
  let last = start
  for (let i = 0; i <= 480; i++) {
    const p = w.at(i / 480), { d, id } = clearance([p.position[0], -p.position[2]])
    assert.ok(d >= GAP, `${what}: ${d.toFixed(2)} m from ${id} at ${(i / 480).toFixed(2)}`)
    // smooth: no jump in place or in where it looks, at 120 frames a second
    assert.ok(Math.hypot(...p.position.map((c, j) => c - last.position[j])) < 0.09, `${what}: jumps at ${i}`)
    assert.ok(Math.abs(p.yaw - last.yaw) < 0.035, `${what}: turns ${Math.abs(p.yaw - last.yaw).toFixed(3)} rad in a frame at ${i}`)
    last = p
  }
}

test('every walk keeps clear of walls and furniture, lasts 2.5 to 4 s and ends exactly on its view', () => {
  for (const [size, views] of sets) for (const [a, b] of pairs) {
    const from = poseOf(views[a]), w = plan(from, [a], b, views)
    assert.ok(w.duration >= 2.5 && w.duration <= 4, `${a} to ${b}: ${w.duration} s`)
    follow(w, `${size} ${a} to ${b}`, from)
    assert.deepEqual(w.at(1), poseOf(views[b])); assert.deepEqual(w.at(0).position, from.position)
  }
})
test('changing your mind anywhere on the way is just as safe and does not jump', () => {
  for (const [size, views] of sets) for (const [a, b] of pairs) for (const c of names) for (let t = 0.05; t < 1; t += 0.1) {
    if (c === b) continue
    const w = plan(poseOf(views[a]), [a], b, views), now = w.at(t), from: Stop[] = w.between(t)
    if (straight(from, c)) continue
    follow(plan(now, from, c, views), `${size} ${a} to ${b}, at ${t.toFixed(2)} to ${c}`, now)
  }
})
test('the seat in front of the television is beside the story table, and nothing but its edge is ever below the camera', () => {
  const t = { x0: -2.4, x1: -1.5, y0: 3.9, y1: 4.35, top: 0.42 }
  for (const [size, views] of sets) for (const from of ['overview', 'pool'] as const) {
    const w = plan(poseOf(views[from]), [from], 'lounge', views)
    for (let i = 0; i <= 300; i++) { const [x, y, z] = w.at(i / 300).position; assert.ok(x < t.x0 || x > t.x1 || -z < t.y0 || -z > t.y1, `${size} from ${from}: over the table at ${i}`); assert.ok(y - t.top > 0.4) }
  }
})
test('the way from the records passes well above the low table, never at its height', () => {
  const table = { x: -0.36, z: 0.1, r: 0.35, top: 0.48 } // scene/modules/foreground.py, with the candle
  for (const [size, views] of sets) for (const to of ['pool', 'lounge'] as const) {
    const w = plan(poseOf(views.cabinet), ['cabinet'], to, views)
    for (let i = 0; i <= 200; i++) { const [x, y, z] = w.at(i / 200).position; if (Math.hypot(x - table.x, z - table.z) < table.r + GAP) assert.ok(y - table.top > 0.8, `${size} to ${to}: only ${(y - table.top).toFixed(2)} m above it`) }
  }
})
test('the television is reached through a gate in the opening; nothing inside the room has one', () => {
  for (const [, views] of sets) {
    const w = plan(poseOf(views.overview), ['overview'], 'lounge', views)
    assert.ok(w.gate! > 0.2 && w.gate! < 0.8); assert.ok(w.at(w.gate!).position[2] > -1.7)
    assert.equal(plan(poseOf(views.pool), ['pool'], 'lounge', views).gate, null)
  }
})
test('the views of the corner glide straight, as approved', () => {
  assert.ok(straight(['overview'], 'cabinet')); assert.ok(straight(['cabinet'], 'deck')); assert.ok(!straight(['overview'], 'pool')); assert.ok(!straight(['aisle', 'overview'], 'overview'))
})
test('cabinet on a phone shows at least 32 degrees across', () => {
  for (const [w, h] of [[390, 844], [390, 800], [360, 800]]) {
    const across = 2 * Math.atan(Math.tan((viewFor('cabinet', w / h).fov * Math.PI) / 360) * (w / h)) * (180 / Math.PI)
    assert.ok(across >= 31.99, `${w}x${h}: ${across}`)
  }
})

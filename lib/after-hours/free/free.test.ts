import { test } from 'node:test'
import assert from 'node:assert/strict'
import type { V3 } from '../scene-manifest'
import { FEEL } from './config'
import { dist, fromPlan, hit, WalkMap, type P2 } from './map'
import { beside, GATE, lookAt, middle, SOLIDS, standAt, THINGS, type Pose, type Thing } from './things'
import { Walker, wheelPx } from './walker'

const WIDE = 1.6, PHONE = 390 / 844, R = FEEL.body.radius, frame = 1 / 60
const start: P2 = [0.42, 2.85]
const map = new WalkMap(SOLIDS, R, start)
let seed = 7
const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647
const at = (w: Walker): P2 => { const p = w.pose(true); return [p.x, p.z] }
const thing = (id: string) => THINGS.find((t) => t.id === id)!
function run(w: Walker, seconds: number, each?: (p: Pose) => void, dt = frame) { for (let t = 0; t < seconds; t += dt) { w.step(dt); each?.(w.pose(true)) } }
function until(w: Walker, done: () => boolean, most = 40, each?: (p: Pose) => void) { let t = 0; while (!done() && t < most) { w.step(frame); each?.(w.pose(true)); t += frame } assert.ok(done(), `not there after ${most} s: ${JSON.stringify(w.get().mode)} at ${at(w)}`); return t }
const clear = (p: Pose) => assert.ok(map.clearance([p.x, p.z]) > R - 0.002, `${map.clearance([p.x, p.z]).toFixed(3)} m from something at ${p.x.toFixed(2)}, ${p.z.toFixed(2)}`)
const same = (a: Pose, b: Pose, what: string, tol = 0.002) => { for (const k of ['x', 'z', 'eye', 'pitch', 'fov'] as const) assert.ok(Math.abs(a[k] - b[k]) < tol * (k === 'fov' ? 50 : 1), `${what}: ${k} ${a[k]} is not ${b[k]}`); assert.ok(Math.abs(Math.sin(a.yaw - b.yaw)) < tol, `${what}: yaw`) }
const stand = (id: string, aspect = WIDE) => { const w = new Walker(aspect); w.use(thing(id)); w.skip(); assert.equal(w.get().mode, 'focus'); run(w, 0.5); return w }

test('random walks never leave the map or enter anything', () => {
  const w = new Walker(WIDE), seen = new Set<string>()
  for (let i = 0; i < 2500; i++) {
    w.setKeys({ ahead: Math.round(random() * 2 - 0.7), side: Math.round(random() * 2 - 1), turn: 0 }); w.turn((random() - 0.5) * 3, (random() - 0.5) * 0.4)
    // long steps too: a slow machine must not tunnel through a wall
    run(w, 0.2 + random() * 1.4, clear, random() < 0.1 ? 0.25 : frame)
    seen.add(at(w).map((v) => Math.round(v)).join())
  }
  assert.ok(seen.size > 25, `only ${seen.size} square metres visited`)
})
test('somebody can always walk on, from anywhere', () => {
  for (const p of map.cells()) assert.ok([0, 1, 2, 3, 4, 5, 6, 7].some((i) => { const a = (i * Math.PI) / 4; return dist(p, map.move(p, [Math.cos(a) * 0.15, Math.sin(a) * 0.15])) > 0.1 }), `stuck at ${p}`)
})
test('walls and furniture are slid along, not stuck to', () => {
  // towards the brick wall at 45 degrees, in front of the console; and against the round low table, a little off its middle
  const a: P2 = [-1.2, -1.15], b = map.move(a, [1, -1]); assert.ok(b[0] - a[0] > 0.9, `slid ${b[0] - a[0]}`)
  let p: P2 = [-0.3, 1.2]; for (let i = 0; i < 220; i++) p = map.move(p, [0, -0.022]); assert.ok(p[1] < -0.6, `hung at the low table: ${p}`)
})
test('from any place to any other there is a way, and it is clear', () => {
  const cells = map.cells()
  for (let i = 0; i < 60; i++) {
    const a = cells[Math.floor(random() * cells.length)], b = cells[Math.floor(random() * cells.length)], way = map.route(a, b)
    assert.ok(way, `no way from ${a} to ${b}`); let p = a; for (const q of way!) { assert.ok(map.straight(p, q), `${p} to ${q}`); p = q }
    assert.deepEqual(p, b)
  }
})
test('clicking the floor walks there, at a natural pace, starting and stopping smoothly', () => {
  const w = new Walker(WIDE), goal: P2 = [2.3, 0.2]
  w.walkTo(goal); let last = at(w), speed = 0, top = 0
  const t = until(w, () => w.get().mode === 'free', 20, (p) => { clear(p); const v = dist([p.x, p.z], last) / frame; assert.ok(Math.abs(v - speed) < 0.35, `jerk: ${speed} to ${v}`); speed = v; top = Math.max(top, v); last = [p.x, p.z] })
  assert.ok(dist(at(w), goal) < 0.03); assert.ok(top < FEEL.walk.pace * 1.02 && top > FEEL.walk.pace * 0.9, `${top} m/s`); assert.ok(t > 2 && t < 5)
})
test('clicking inside furniture goes as near as somebody can stand', () => {
  const w = new Walker(WIDE); w.walkTo([1.2, -0.5]); until(w, () => w.get().mode === 'free', 20, clear); assert.ok(dist(at(w), [1.187, -0.54]) < 1.05)
})

test('everything can be reached, is stood in front of, and is what somebody then looks at', () => {
  for (const aspect of [WIDE, PHONE]) for (const t of THINGS) {
    const s = standAt(t, map, aspect); assert.ok(map.reachable([s.x, s.z]), `${t.id}: nobody can stand there`)
    const o: V3 = [s.x, s.eye, s.z], c = Math.cos(s.pitch), seen = lookAt(o, [-Math.sin(s.yaw) * c, Math.sin(s.pitch), -Math.cos(s.yaw) * c])
    // the authored views look a little below or beside their middle, so for them it is enough that the thing itself is in sight
    const m = middle(t), d: V3 = [m[0] - o[0], m[1] - o[1], m[2] - o[2]], l = Math.hypot(...d), direct = lookAt(o, [d[0] / l, d[1] / l, d[2] / l])
    assert.ok([seen, direct].some((x) => x?.kind === 'thing' && x.thing === t), `${t.id}: ${JSON.stringify(seen && 'thing' in seen ? seen.thing.id : seen)}`)
  }
})
test('a poster fills the space beside its panel squarely', () => {
  for (const [W, H] of [[1440, 900], [1280, 720], [1920, 1080], [2560, 1080], [820, 1180], [390, 844], [360, 640], [844, 390]]) for (const t of THINGS) if (t.stand.kind === 'face') {
    const aspect = W / H, f = beside(W, H), s = standAt(t, map, aspect, f), { centre: c, size: [w, h] } = t.stand, d = Math.hypot(c[0] - s.x, c[1] - s.eye, c[2] - s.z), tall = 2 * d * Math.tan((s.fov * Math.PI) / 360)
    assert.ok(Math.abs(s.pitch) < 0.01 && Math.abs(Math.sin(2 * s.yaw)) < 0.02, `${t.id} is not square: yaw ${s.yaw} pitch ${s.pitch}`)
    // its edges on the screen, 0 to 1
    const across = w / tall / aspect, up = h / tall, cx = (s.shift[0] + 1) / 2, cy = (1 - s.shift[1]) / 2, what = `${t.id} at ${W}x${H}`
    assert.ok(cx - across / 2 >= f.x0 - 0.001 && cx + across / 2 <= f.x1 + 0.001 && cy - up / 2 >= f.y0 - 0.001 && cy + up / 2 <= f.y1 + 0.001, `${what} runs under the panel or the buttons`)
    assert.ok(Math.abs(Math.max(up / (f.y1 - f.y0), across / (f.x1 - f.x0)) - FEEL.use.fill) < 0.02, `${what} does not fill it`); assert.ok(s.fov > 20 && s.fov < 115, `${what}: ${s.fov} degrees`)
  }
})
test('use and leave: back to exactly where somebody stood, never through anything', () => {
  for (const t of THINGS) {
    const w = new Walker(WIDE); w.place(2.3, -2.9, 0.4, -0.1); const home = w.pose(true)
    w.use(t); until(w, () => w.get().mode === 'focus', 40, clear); same(w.pose(true), standAt(t, map, WIDE), `at ${t.id}`)
    w.leave(); until(w, () => w.get().mode === 'free', 40, clear); same(w.pose(true), home, `back from ${t.id}`)
  }
})
test('a button brings somebody there; leaving is then a step back, not the whole way', () => {
  const w = new Walker(WIDE); w.use(thing('tv'), true); until(w, () => w.get().mode === 'focus', 30, clear); const a = at(w)
  w.leave(); until(w, () => w.get().mode === 'free', 10, clear); const d = dist(at(w), a); assert.ok(d < FEEL.use.stepBack + 0.05, `${d} m`); assert.equal(w.pose(true).eye, FEEL.body.eye)
})
test('going from one thing to the next keeps the place to return to', () => {
  const w = new Walker(WIDE); w.place(-0.9, 0.9, 0, 0); const home = w.pose(true)
  w.use(thing('records')); until(w, () => w.get().mode === 'focus'); w.use(thing('turntable')); until(w, () => w.get().mode === 'focus' && w.get().thing?.id === 'turntable'); w.leave(); until(w, () => w.get().mode === 'free'); same(w.pose(true), home, 'home')
})
test('the hooks hear of posters and of the turntable, once each way', () => {
  const heard: string[] = [], w = new Walker(WIDE, { onFocusPoster: (id) => heard.push(`poster ${id}`), onTurntablePov: (on) => heard.push(`turntable ${on}`), onOpen: (o) => heard.push(`open ${o?.kind ?? null}`) })
  w.use(thing('poster-london')); w.skip(); w.leave(); w.skip(); w.use(thing('turntable')); w.skip(); w.leave()
  assert.deepEqual(heard, ['open poster', 'poster london', 'open null', 'poster null', 'open view', 'turntable true', 'open null', 'turntable false'])
})
test('a book on the low table needs data only', () => {
  const book: Thing = { id: 'book', label: 'A book', own: ['low_table'], boxes: [{ poly: fromPlan([[-0.35, -0.2], [-0.1, -0.2], [-0.1, 0.05], [-0.35, 0.05]]), z0: 0.38, z1: 0.43 }], stand: { kind: 'face', centre: [-0.22, 0.43, 0.08], from: [0.2, 0.85, 0.5], size: [0.21, 0.29] }, opens: { kind: 'poster', poster: 'book' } }
  const w = new Walker(WIDE, {}, [...THINGS, book]); w.place(-0.25, 1.2, 0, -0.7); assert.equal(w.near()?.id, 'book')
  w.use(book); until(w, () => w.get().mode === 'focus', 20, clear); assert.ok(w.pose(true).pitch < -0.5); w.leave(); until(w, () => w.get().mode === 'free', 20, clear)
})

test('the closed gate hides the television corner and the balls, and opens the way later', () => {
  const closed = new WalkMap(SOLIDS, R, start); closed.setGate(GATE); let n = 0
  for (const p of closed.cells()) {
    if (p[1] < GATE[0][1] || closed.clearance(p, true) < R) continue
    for (const b of thing('tv').boxes) for (const [x, z] of b.poly) for (const y of [b.z0 + 0.02, b.z1 - 0.02]) {
      const o: V3 = [p[0], FEEL.body.eye, p[1]], d: V3 = [x - o[0], y - o[1], z - o[2]], l = Math.hypot(...d), dir: V3 = [d[0] / l, d[1] / l, d[2] / l]
      const t = hit(o, dir, b), wall = Math.min(...SOLIDS.filter((s) => !thing('tv').own.includes(s.id)).map((s) => hit(o, dir, s))); n++
      assert.ok(wall < t + 0.01 || t === Infinity, `seen from ${p}`)
    }
  }
  assert.ok(n > 5000)
  const w = new Walker(WIDE); w.setGate(true); w.use(thing('tv'), true); run(w, 12, (p) => assert.ok(p.z > GATE[0][1], 'through the gate')); assert.ok(w.get().waiting); w.setGate(false); until(w, () => w.get().mode === 'focus')
  const s = new Walker(WIDE); s.setGate(true); s.use(thing('tv'), true); s.skip(); run(s, 1); assert.notEqual(s.get().mode, 'focus'); s.setGate(false); assert.equal(s.get().mode, 'focus')
})
test('near names what is in front, not what is behind a wall or far away', () => {
  const w = new Walker(WIDE); assert.equal(w.near(), null)
  w.place(-0.6, -0.9, 0, -0.35); assert.ok(['turntable', 'records'].includes(w.near()!.id)); w.place(2.1, -7.9, 0.0, -0.3); assert.match(w.near()!.id, /^poster/)
  w.place(-2.08, -4.2, 0, 0); assert.notEqual(w.near()?.id, 'tv'); w.place(-2.08, -4.2, Math.PI, -0.4); assert.equal(w.near()!.id, 'tv'); w.place(-2.0, -0.6, 0, 0); assert.notEqual(w.near()?.id, 'tv')
})

const wheel = (w: Walker, px: number, gap = 1 / 60) => { w.wheel(px, gap); w.step(frame) }
test('scrolling back a little eases out and settles again; scrolling in leans in, up to a limit', () => {
  const w = stand('poster-london'), base = w.pose(true); wheel(w, 100, 1); run(w, 0.15); const out = w.pose(true)
  assert.ok(dist([out.x, out.z], [base.x, base.z]) > 0.08, 'did not follow'); assert.equal(w.get().mode, 'focus'); run(w, 2); same(w.pose(true), base, 'settled')
  for (let i = 0; i < 40; i++) wheel(w, -100); run(w, 0.6); const p = w.pose(true), d = dist([p.x, p.z], [base.x, base.z]); assert.ok(d > 0.1 && d <= FEEL.scroll.in + 0.001, `leaned ${d}`); assert.ok(p.z < base.z)
})
test('scrolling out past the point lets go, with the same result as leaving; the momentum does nothing more', () => {
  const w = new Walker(WIDE); w.place(1.2, -7.2, 0, 0); const home = w.pose(true); w.use(thing('poster-london')); until(w, () => w.get().mode === 'focus'); run(w, 0.5)
  // a hard trackpad flick: it starts strong and trails off for well over a second
  let left = false; for (let i = 0; i < 110; i++) { wheel(w, 90 * Math.exp(-i / 22), i ? 1 / 60 : 1); left ||= w.get().mode !== 'focus' }
  assert.ok(left); until(w, () => w.get().mode === 'free'); for (let i = 0; i < 30; i++) wheel(w, 4)
  same(w.pose(true), home, 'the flick must not walk back as well'); run(w, 0.3)
  wheel(w, 100, 1); run(w, 1); assert.ok(w.pose(true).z > home.z + 0.1, 'a new gesture walks')
})
test('momentum that a busy machine delivers in fits is still one flick; a new push is a new one', () => {
  const w = new Walker(WIDE); w.place(1.2, -7.2, 0, 0); const home = w.pose(true); w.use(thing('poster-london')); until(w, () => w.get().mode === 'focus'); run(w, 0.5)
  for (let i = 0; i < 70; i++) { const gap = i && i % 9 === 0 ? 0.5 : 1 / 60; run(w, gap); w.wheel(90 * Math.exp(-i / 18) + 1, i ? gap : 1) }
  until(w, () => w.get().mode === 'free'); same(w.pose(true), home, 'walked back')
  // the same again, so late that strong events come after a gap too
  w.use(thing('poster-london')); until(w, () => w.get().mode === 'focus'); run(w, 0.5); for (let i = 0; i < 40; i++) { const gap = i < 4 ? frame : 0.35; run(w, gap); w.wheel(90 * Math.exp(-i / 18) + 1, i ? gap : 2) } until(w, () => w.get().mode === 'free'); same(w.pose(true), home, 'walked back late')
  run(w, 0.3); for (const px of [4, 12, 30, 40, 30]) wheel(w, px, px === 4 ? 0.3 : 1 / 60); run(w, 1); assert.ok(w.pose(true).z > home.z + 0.1, 'a new push does nothing')
})
test('a slow scroll lets go too, and two mouse notches do not', () => {
  const w = stand('pool'); wheel(w, 100, 1); wheel(w, 100, 0.12); assert.equal(w.get().mode, 'focus'); wheel(w, 100, 0.12); assert.notEqual(w.get().mode, 'focus')
})
test('scrolling while standing walks along the view, stops at things and does not grab them', () => {
  const w = new Walker(WIDE); w.place(1.0, -6.6, 0, 0)
  for (let i = 0; i < 60; i++) { w.wheel(-110, i ? 0.05 : 1); run(w, 0.05, clear) } run(w, 1)
  assert.ok(w.pose(true).z < -8.3, `${w.pose(true).z}`); assert.equal(w.get().mode, 'free'); assert.equal(w.near()?.id, 'poster-london')
  const z = w.pose(true).z; for (let i = 0; i < 6; i++) { w.wheel(100, i ? 0.1 : 1); run(w, 0.1, clear) } run(w, 1); assert.ok(w.pose(true).z > z + 0.8, 'back')
})
test('the scroll that arrives with somebody does not lean', () => {
  const w = new Walker(WIDE); w.use(thing('records')); let i = 0; until(w, () => w.get().mode === 'focus', 30, () => w.wheel(-20, i++ ? 1 / 60 : 1)); const a = w.pose(true); for (let k = 0; k < 20; k++) wheel(w, -20); same(w.pose(true), a, 'leaned')
})
test('pinching eases out while the fingers hold, lets go past the point, and settles when they leave early', () => {
  const w = stand('poster-pinnacle', PHONE), a = w.pose(true); w.pinchStart(); w.pinch(-60); run(w, 1); const p = w.pose(true); assert.ok(dist([p.x, p.z], [a.x, a.z]) > 0.05, 'let go while held'); w.pinchEnd(); run(w, 2); same(w.pose(true), a, 'settled')
  w.pinchStart(); w.pinch(70); run(w, 1); assert.ok(w.pose(true).z < a.z); w.pinch(-120); w.pinch(-160); assert.notEqual(w.get().mode, 'focus')
})
test('wheels and trackpads are made alike', () => {
  const e = (deltaY: number, deltaMode = 0, ctrlKey = false) => wheelPx({ deltaY, deltaMode, ctrlKey })
  assert.ok(Math.abs(e(3, 1) - 100) < 25 && e(1, 2) === FEEL.scroll.most && e(-900) === -FEEL.scroll.most && e(2.5) === 2.5 && e(4, 0, true) === 28)
})

test('stepping back lets go; other steps do not; any step ends a walk', () => {
  const w = stand('records'); w.setKeys({ ahead: 1, side: 0, turn: 0 }); assert.equal(w.get().mode, 'focus'); w.setKeys({ ahead: -1, side: 0, turn: 0 }); assert.notEqual(w.get().mode, 'focus')
  const v = new Walker(WIDE); v.use(thing('pool')); run(v, 1); v.setKeys({ ahead: 0, side: 1, turn: 0 }); assert.equal(v.get().mode, 'free'); assert.equal(v.get().thing, null)
})
test('reduced motion: cuts, a direct step out, and no sway', () => {
  const w = new Walker(WIDE); w.setReduced(true); w.use(thing('poster-london')); assert.equal(w.get().mode, 'focus'); const a = w.pose()
  w.wheel(100, 1); run(w, 0.1); same(w.pose(), a, 'moved before letting go'); w.wheel(100, 0.05); w.wheel(100, 0.05); assert.equal(w.get().mode, 'free')
  w.walkTo([2.3, 0]); assert.deepEqual(at(w), [2.3, 0]); w.setKeys({ ahead: 1, side: 0, turn: 0 }); run(w, 1.5, () => assert.ok(Math.abs(w.pose().eye - w.pose(true).eye) < 1e-9))
})
test('the sway is barely there', () => {
  const w = new Walker(WIDE); w.place(2.3, 1, 0, 0); w.setKeys({ ahead: 1, side: 0, turn: 0 }); let most = 0; run(w, 2, () => { most = Math.max(most, Math.abs(w.pose().eye - FEEL.body.eye)) }); assert.ok(most > 0.003 && most < 0.01, `${most}`)
})
test('the same walk at 30 and at 120 frames a second', () => {
  const go = (dt: number) => { const w = new Walker(WIDE); w.setKeys({ ahead: 1, side: 1, turn: 0 }); run(w, 2, undefined, dt); return at(w) }
  assert.ok(dist(go(1 / 30), go(1 / 120)) < 0.06)
})

const calm = FEEL.pointer.calm
/** The mouse goes from the middle to a place in a few steps, and the rest of the time is spent there. */
function glance(w: Walker, x: number, y: number, seconds: number, slow = 1) { w.hold(slow); for (let i = 0; i <= 10; i++) { w.point((x * i) / 10, (y * i) / 10); w.step(frame) } run(w, seconds) }
test('the mouse in the calm middle only shifts the view a little, and nothing drifts', () => {
  const w = new Walker(WIDE); w.place(2.3, 0.5, 0.3, 0); glance(w, calm * 0.9, 0, 1); const a = w.pose(true); assert.ok(a.yaw < 0.3 - 0.02 && a.yaw > 0.3 - FEEL.pointer.shift - 0.001, `${a.yaw}`); run(w, 20); same(w.pose(true), a, 'drifted')
  for (let i = 10; i >= 0; i--) { w.point((calm * 0.9 * i) / 10, 0); w.step(frame) } run(w, 1); assert.ok(Math.abs(w.pose(true).yaw - 0.3) < 0.005, 'not back in the middle')
})
test('towards the edge the view turns, smoothly and faster and faster, all the way round', () => {
  let last = 0; for (const x of [calm + 0.05, 0.5, 0.7, 0.95]) { const w = new Walker(WIDE); w.place(2.3, 0.5, 0, 0); glance(w, x, 0, 2); const a = w.pose(true).yaw; run(w, 1); const speed = a - w.pose(true).yaw; assert.ok(speed > last, `${speed} at ${x}`); last = speed } assert.ok(Math.abs(last - FEEL.pointer.most) < 0.05, `${last}`)
  const w = new Walker(WIDE); w.place(2.3, 0.5, 0, 0); let yaw = 0, v = 0; w.point(0, 0); for (let i = 0; i < 300; i++) { w.point(Math.min(0.97, i / 20), 0); w.step(frame); const y = w.pose(true).yaw, now = (y - yaw) / frame; assert.ok(Math.abs(now - v) < 0.45, `jerk ${v} to ${now}`); v = now; yaw = y } assert.ok(yaw < -2 * Math.PI, 'not all the way round')
  const l = new Walker(WIDE); l.place(2.3, 0.5, 0, 0); glance(l, -0.95, 0, 1); assert.ok(l.pose(true).yaw > 1, 'left is left')
})
test('up and down is a place: edges look up and down, the middle is level again', () => {
  const w = new Walker(WIDE); w.place(2.3, 0.5, 0, 0); glance(w, 0, -0.95, 1.5); assert.ok(Math.abs(w.pose(true).pitch - FEEL.pointer.up) < 0.03, `${w.pose(true).pitch}`); const a = w.pose(true); run(w, 10); same(w.pose(true), a, 'drifted'); for (let i = 10; i >= -10; i--) { w.point(0, -0.095 * i); w.step(frame) } run(w, 1.5); assert.ok(Math.abs(w.pose(true).pitch + FEEL.pointer.down) < 0.03); for (let i = -10; i <= 0; i++) { w.point(0, -0.095 * i); w.step(frame) } run(w, 1.5); assert.ok(Math.abs(w.pose(true).pitch) < 0.02)
})
test('nothing turns before the first move, after the mouse has gone, or with reduced motion; coming back does not jump', () => {
  const w = new Walker(WIDE); w.place(2.3, 0.5, 0, 0); run(w, 3); assert.equal(w.pose(true).yaw, 0); w.point(0.9, 0.9); w.step(frame); const j = w.pose(true); assert.ok(Math.abs(j.yaw) < 0.01 && Math.abs(j.pitch) < 0.02, 'the first move jumped')
  run(w, 1); w.rest(); run(w, 1.5); const a = w.pose(true); run(w, 5); same(w.pose(true), a, 'went on turning'); w.point(-0.2, -0.9); w.step(frame); assert.ok(Math.abs(w.pose(true).yaw - a.yaw) < 0.02 && Math.abs(w.pose(true).pitch - a.pitch) < 0.03, 'came back with a jump')
  const r = new Walker(WIDE); r.setReduced(true); r.place(2.3, 0.5, 0, 0); glance(r, 0.95, 0.9, 2); assert.equal(r.pose(true).yaw, 0)
})
test('over something to use the turn holds; over something that fills the view it only slows', () => {
  const w = new Walker(WIDE); w.place(1.2, -6.9, 0, 0); assert.equal(w.shareOver(thing('poster-pinnacle')), FEEL.pointer.over); w.place(1.2, -5.8, -Math.PI / 2, 0); assert.equal(w.shareOver(thing('pool')), FEEL.pointer.overBig)
  w.place(2.3, 0.5, 0, 0); glance(w, 0.95, 0, 0.5); w.hold(0); run(w, 0.8); const a = w.pose(true); run(w, 3); assert.ok(Math.abs(w.pose(true).yaw - a.yaw) < 0.01, 'still turning')
})
test('a drag, using a thing and coming back from it all leave the view at rest until the mouse moves again', () => {
  const w = new Walker(WIDE); w.place(1.2, -7.2, 0, 0); glance(w, 0.9, 0, 0.3); w.rest(); w.turn(0.4, 0.2); run(w, 1); const a = w.pose(true); run(w, 2); same(w.pose(true), a, 'after a drag')
  w.place(1.2, -7.2, 0, 0); glance(w, 0.95, 0, 0.1); const home = w.pose(true).yaw; w.use(thing('poster-london')); until(w, () => w.get().mode === 'focus'); w.point(0.95, 0); w.leave(); until(w, () => w.get().mode === 'free'); const b = w.pose(true); assert.ok(Math.abs(b.yaw - home) < 0.2); run(w, 2); same(w.pose(true), b, 'after a thing')
})
test('a mouse on its way to something at the edge does not turn the view away from it', () => {
  const w = new Walker(WIDE); w.place(2.3, 0.5, 0, 0); w.point(0, 0); w.step(frame); for (let i = 1; i <= 24; i++) { w.point(0.85 * (i / 24), 0); w.step(frame) } assert.ok(Math.abs(w.pose(true).yaw) < FEEL.pointer.shift + 0.05, `turned ${w.pose(true).yaw} on the way`)
})
test('turning with the mouse steers a walk', () => {
  const w = new Walker(WIDE); w.place(-0.9, 1.0, 0, 0); w.setKeys({ ahead: 1, side: 0, turn: 0 }); w.point(0, 0); for (let i = 0; i < 90; i++) { w.point(-0.8, 0); w.step(frame); clear(w.pose(true)) } assert.ok(w.pose(true).yaw > 0.8 && w.pose(true).x < -1.1)
})

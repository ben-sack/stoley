import { test } from 'node:test'
import assert from 'node:assert/strict'
import type { V3 } from '../scene-manifest'
import { FEEL } from './config'
import { dist, hit, WalkMap, type P2 } from './map'
import { beside, BOOKS, GATE, lookAt, middle, SOLIDS, standAt, THINGS, type Pose, solidsWithout } from './things'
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
  for (const [W, H] of [[1440, 900], [1280, 720], [1920, 1080], [2560, 1080], [820, 1180], [390, 844], [360, 640], [844, 390]]) for (const t of THINGS) if (t.opens.kind === 'poster' && t.stand.kind === 'face') {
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
  for (const id of ['tv', 'pool', 'records']) {
    const w = new Walker(WIDE); w.use(thing(id), true); until(w, () => w.get().mode === 'focus', 30, clear); const a = at(w)
    w.leave(); until(w, () => w.get().mode === 'free', 10, clear); const d = dist(at(w), a); assert.equal(w.pose(true).eye, FEEL.body.eye)
    assert.ok(d > FEEL.use.stepBack / 2 && d < FEEL.use.stepBack + 0.05, `${id}: ${d} m`) // the sofa stands right behind whoever watches television
  }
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
test('the upper book hides the lower one except at exposed edges', () => {
  for (const [x, z, id] of [[-0.26, 0.075, 'book-green'], [-0.332, 0.222, 'book-brown'], [-0.15, 0.17, 'book-brown']] as const) {
    const hit = lookAt([x, 1.62, z], [0, -1, 0])
    assert.equal(hit?.kind === 'thing' && hit.thing.id, id)
  }
})
test('each book opens after leaning in, then scrolling back closes it and returns home', () => {
  for (const book of BOOKS) {
    const heard: unknown[] = [], w = new Walker(WIDE, { onOpen: value => heard.push(value) })
    w.place(-0.25, 1.2, 0, -0.7)
    const home = w.pose(true)
    w.use(book)
    assert.equal(heard.length, 0)
    until(w, () => w.get().mode === 'focus', 20, clear)
    assert.ok(w.pose(true).pitch < -0.5 && w.pose(true).eye < home.eye)
    for (let i = 0; i < 3; i++) w.wheel(100, i ? 0.1 : 1)
    until(w, () => w.get().mode === 'free', 20, clear)
    same(w.pose(true), home, book.id)
    assert.deepEqual(heard, [book.opens, null])
  }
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
test('the view never moves by itself: standing, or using something', () => {
  const w = new Walker(WIDE); w.place(2.3, 0.5, 0.4, -0.1); const a = w.pose(); run(w, 30); assert.deepEqual(w.pose(), a)
  w.use(thing('records')); until(w, () => w.get().mode === 'focus'); run(w, 0.5); const b = w.pose(); run(w, 30); assert.deepEqual(w.pose(), b)
})
test('the back room failed: its opening stays closed, and its things open flat where somebody stands', () => {
  const G = GATE[0][1], clearOf = (p: Pose) => assert.ok(p.z > G, `in the empty room: ${p.z}`)
  const w = new Walker(WIDE); w.setGate(true); w.shutGate(); w.setGate(false); assert.ok(w.map.gated)
  w.place(2.4, 0.5, 0, 0); w.setKeys({ ahead: 1, side: 0, turn: 0 }); run(w, 8, clearOf); w.setKeys({ ahead: 0, side: 0, turn: 0 }); run(w, 1, clearOf)
  w.walkTo([2.4, -6]); run(w, 12, clearOf); assert.equal(w.get().mode, 'free'); assert.ok(!w.get().waiting)
  for (const quick of [true, false]) for (const id of ['pool', 'tv']) {
    const home = w.pose(true); w.use(thing(id), quick); assert.equal(w.get().mode, 'focus'); assert.equal(w.get().thing?.id, id); clearOf(w.pose(true)); w.setAspect(0.6); clearOf(w.pose(true)); w.setAspect(WIDE)
    w.leave(); until(w, () => w.get().mode === 'free', 10, clearOf); assert.ok(dist(at(w), [home.x, home.z]) < 0.05)
  }
  for (let a = 0; a < 6.28; a += 0.05) { const s = w.see([-Math.sin(a), 0, -Math.cos(a)]); assert.ok(s?.kind !== 'thing' || middle(s.thing)[2] > G, 'points at something that is not drawn') }
  // it fails while somebody is on the way, or has come by a link
  const v = new Walker(WIDE); v.setGate(true); v.use(thing('tv'), true); run(v, 2); v.shutGate(); assert.equal(v.get().mode, 'focus'); clearOf(v.pose(true)); assert.ok(!v.get().waiting)
  const l = new Walker(WIDE); l.setGate(true); l.startAt(thing('pool')); l.shutGate(); assert.equal(l.get().thing?.id, 'pool'); clearOf(l.pose(true)); l.leave(); until(l, () => l.get().mode === 'free', 10, clearOf)
})

test('losing the back room keeps the front sleeves clickable and the cabinet walk intact', () => {
  const w = new Walker(WIDE)
  w.shutGate()
  const seen = w.see([-0.92, 1.37 - w.pose().eye, -1.95 - w.pose().z])
  assert.equal(seen?.kind === 'thing' && seen.thing.id, 'records')
  w.use(thing('records'), true)
  until(w, () => w.get().mode === 'focus', 10, clear)
  same(w.pose(true), standAt(thing('records'), map, WIDE), 'cabinet with closed gate')
})

test('a reduced-motion floor click waits for the gate, then cuts or stays put on failure', () => {
  for (const fail of [false, true]) {
    const w = new Walker(WIDE), home = at(w)
    w.setReduced(true)
    w.setGate(true)
    w.walkTo([2.3, -3])
    run(w, 3, () => assert.deepEqual(at(w), home))
    assert.ok(w.get().waiting)
    if (fail) w.shutGate()
    w.setGate(false)
    assert.deepEqual(at(w), fail ? home : [2.3, -3])
    assert.equal(w.get().mode, 'free')
    assert.ok(!w.get().waiting)
  }
})

test('failed furniture stops blocking both walks and floor clicks, only for this visit', () => {
  const w = new Walker(WIDE), floor: P2 = [-2.9, -3.34]
  w.place(-2.5, -3.34, 0)
  const ray: V3 = [-0.4, -FEEL.body.eye, 0]
  assert.equal(w.see(ray), null)
  assert.ok(!w.map.reachable(floor))
  w.setGate(true)
  w.setZones({ wall: 'error' })
  assert.ok(w.map.gated)
  assert.equal(w.see(ray)?.kind, 'floor')
  assert.ok(w.map.reachable(floor))
  assert.ok(!map.reachable(floor))
  w.setGate(false)
  w.place(-2.08, -4.2, Math.PI, -0.4)
  assert.equal(w.near()?.id, 'tv')
  w.setZones({ wall: 'error', lounge: 'error', posters: 'error' })
  assert.equal(w.near(), null)
  assert.equal(w.see([0, -FEEL.body.eye, 1.65])?.kind, 'floor')
  w.place(2.1, -7.9, 0, -0.3)
  assert.equal(w.near(), null)
  w.setZones({ wall: 'ready', lounge: 'ready', posters: 'ready' })
  assert.ok(!w.map.reachable(floor))
  assert.match(w.near()!.id, /^poster/)
})
test('every solid that belongs to a zone is taken away with it, and only those', () => {
  const all = ['entrance', 'cornerwalls', 'shelf', 'bar', 'wall', 'games', 'tvcorner', 'lounge'] as const, ids = (s: { id: string }[]) => s.map((x) => x.id)
  const gone = all.flatMap((z) => { const rest = ids(solidsWithout(new Set([z]))); return ids(SOLIDS).filter((id) => !rest.includes(id)) })
  // plan.py: what is left without them is the shell, the listening corner itself and the pool table, which is part of the back room
  assert.deepEqual(ids(SOLIDS).filter((id) => !gone.includes(id)).sort(), ['back_wall', 'brick_ext', 'cabinet', 'chair', 'far_left', 'far_right', 'far_wall', 'front_wall', 'header', 'lamp_base', 'lamp_pole', 'lamp_shade', 'left_wall', 'low_table', 'plant', 'pool_lamp', 'pool_table', 'right_wall', 'side_table', 'speaker_l', 'speaker_r'])
  assert.equal(new Set(gone).size, gone.length, 'a solid belongs to two zones')
})

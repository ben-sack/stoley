import assert from 'node:assert/strict'
import { test } from 'node:test'
import { PoolGame } from './game'
import { objectTip, trailSize } from './guide'
import { step } from './physics'
import { ball, halfWidth, Point, radius } from './table'

const point = ({ x, z }: Point) => ({ x, z })

function cut(degrees: number, gap: number, side: number) {
  const g = new PoolGame(), angle = degrees * Math.PI / 180
  g.balls = g.balls.slice(0, 2)
  Object.assign(g.balls[1], { x: 0, z: 0 })
  Object.assign(g.balls[0], { x: -side * (ball.diameter + gap * Math.cos(angle)), z: gap * Math.sin(angle) })
  g.setAim({ angle: side * (Math.PI / 2 - angle), power: 0.35 })
  return g
}

function play(g: PoolGame, fps = 60) {
  g.shoot()
  for (let i = 0; i < 12 * fps && g.busy; i++) g.advance(1 / fps)
  assert(!g.busy)
}

for (const degrees of [0, 15, 30, 45]) {
  test(`35% power, ${degrees}° cuts both ways: preview matches first contact and direct pot`, () => {
    for (const side of [-1, 1]) {
      for (const sign of [-1, 1]) {
        for (const gap of [0.15, 0.28, 0.36]) {
          const g = cut(sign * degrees, gap + (degrees === 0 && sign === -1 ? 0.01 : 0), side)
          const before = structuredClone(g.balls)
          const contacts: Point[] = []
          g.onContact(e => {
            if (e.type === 'ball') contacts.push(point(g.balls[0]))
            if (e.id === 1 && e.type === 'pocket') contacts.push(point(g.balls[1]))
          })
          const guide = g.guide()
          assert.deepEqual(g.balls, before)
          assert.equal(contacts.length, 0)
          assert.equal(guide.object?.id, 1)
          assert(guide.object.pocket)
          assert.deepEqual(guide.object.start, point(before[1]))
          play(g)
          assert.deepEqual(contacts, [guide.end, guide.object.end])
          assert(g.cleared && g.balls[1].down)
        }
      }
    }
  })
}

test('a short roll, cushion, pocket jaw and intervening ball all limit the guide', () => {
  const g = cut(0, 0.36, 1)
  g.setAim({ power: 0.05 })
  const stop = g.guide()
  assert(!stop.object && !stop.scratch)
  play(g)
  assert.deepEqual(stop.end, point(g.balls[0]))
  for (const z of [0.05, 0.25]) {
    const bank = new PoolGame()
    Object.assign(bank.balls[0], { x: 0, z })
    bank.setAim({ angle: Math.PI / 2, power: 0.35 })
    const guide = bank.guide()
    assert(!guide.scratch && !guide.object)
    assert(guide.end.x < halfWidth && guide.end.x >= halfWidth - radius)
    let first: Point | undefined
    bank.onContact(e => { if (e.type === 'cushion') first ??= point(bank.balls[0]) })
    play(bank)
    assert.deepEqual(first, guide.end)
  }
  const blocked = new PoolGame()
  blocked.balls = blocked.balls.slice(0, 3)
  Object.assign(blocked.balls[0], { x: -0.3, z: 0 })
  Object.assign(blocked.balls[1], { x: 0, z: 0 })
  Object.assign(blocked.balls[2], { x: 0.2, z: 0 })
  blocked.setAim({ angle: Math.PI / 2, power: 0.35 })
  const object = blocked.guide().object!
  assert(!object.pocket && object.end.x < 0.2)
  const hits: Point[] = []
  blocked.onContact(e => { if (e.type === 'ball') hits.push(point(blocked.balls[1])) })
  play(blocked)
  assert.deepEqual(object.end, hits[1])
})

test('spin changes the preview and the actual path together', () => {
  const g = cut(0, 0.15, 1)
  g.setAim({ english: 1 })
  const left = g.guide().object!
  g.setAim({ english: -1 })
  const right = g.guide().object!
  assert(left.end.z * right.end.z < 0)
  play(g)
  assert.deepEqual(point(g.balls[1]), right.end)
})

test('white dots follow the actual cut and stop before the next contact', () => {
  for (const gap of [0.15, 0.28, 0.36]) {
    const g = cut(45, gap, 1)
    const { object, trail } = g.guide()
    assert(object?.pocket)
    const tip = objectTip(object)
    assert(Math.hypot(tip.x - object.start.x, tip.z - object.start.z) <= 0.351)
    assert(Math.hypot(tip.x - object.end.x, tip.z - object.end.z) > radius)
    assert(trail.length > 2 && trail.length <= trailSize)
    let contacts = 0, matched = 0
    g.onContact(e => { if (e.id === 0 && e.type !== 'cue') contacts++ })
    g.shoot()
    for (let i = 0; g.busy && i < 1 / step && contacts < 2; i++) {
      g.advance(step)
      const white = g.balls[0], dot = trail[matched]
      if (contacts === 1 && dot && dot.x === white.x && dot.z === white.z) matched++
    }
    assert.equal(matched, trail.length)
  }
  const bank = new PoolGame()
  Object.assign(bank.balls[0], { x: 0.44, z: 0.25 })
  Object.assign(bank.balls[1], { x: 0.35, z: 0.25 })
  // Approach the ball from the rail side. The white rolls only a short
  // distance after the head-on hit, with no fictitious extension.
  bank.setAim({ angle: -Math.PI / 2, power: 0.2 })
  assert(bank.guide().trail.length < trailSize)
})

test('a scratch announces the returned white, even when reduced or switched mid-shot', () => {
  for (const mode of ['full', 'reduced', 'switch']) {
    const g = new PoolGame()
    Object.assign(g.balls[0], { x: 0, z: 0 })
    g.setAim({ angle: Math.PI / 2, power: 0.35 })
    assert(g.guide().scratch)
    if (mode === 'switch') {
      g.shoot()
      g.advance(0.25)
      g.advance(0.25)
    }
    if (mode === 'full') play(g)
    else {
      g.setReduced(true)
      if (mode === 'reduced') play(g)
    }
    assert.deepEqual(g.result, { scratch: true, left: 15, potted: 0 })
    assert.deepEqual(g.balls[0], new PoolGame().balls[0])
  }
})

test('clearing the table prevents another shot until rack again', () => {
  const g = cut(30, 0.28, 1)
  play(g)
  assert.equal(g.result?.left, 0)
  const before = structuredClone(g.balls)
  g.shoot()
  assert(!g.busy)
  assert.deepEqual(g.balls, before)
  g.rackAgain()
  assert(!g.cleared && !g.result)
  assert.equal(g.guide().object?.id, 1)
})

test('hint after the straight break lines up a real pot without firing', () => {
  const g = new PoolGame()
  play(g)
  assert.deepEqual(g.result, { scratch: false, potted: 2, left: 13 })
  const before = structuredClone(g.balls)
  g.lineUp()
  assert.deepEqual(g.balls, before)
  assert(!g.busy && g.guide().object?.pocket)
  play(g)
  assert.equal(g.result?.left, 12)
  g.setAim({ power: 0.05 })
  const shot = g.aim
  g.lineUp()
  assert.equal(g.advice, 'bank')
  assert.deepEqual(g.aim, shot)
  g.rackAgain()
  assert(!g.advice)
})

test('centering preserves power and side spin, and more power pulls the tip back', () => {
  const g = new PoolGame()
  g.setAim({ angle: 0.2, power: 0.1, english: 0.5 })
  g.lineUp()
  assert.deepEqual(g.aim, { angle: 0, power: 0.1, english: 0.5 })
  const z = g.frame.nodes.pool_cue.position![2]
  g.setAim({ power: 1 })
  assert(g.frame.nodes.pool_cue.position![2] > z + 0.05)
})

test('ordinary shots agree through the last roll at 30, 60 and 120 Hz', () => {
  function run(fps: number) {
    const g = cut(45, 0.28, -1), states = []
    g.shoot()
    for (let n = 0; n < 4 * fps; n++) {
      g.advance(1 / fps)
      if ((n + 1) % (fps / 30) === 0) states.push(structuredClone(g.balls))
    }
    assert(!g.busy)
    return states
  }
  assert.deepEqual(run(30), run(60))
  assert.deepEqual(run(120), run(60))
})

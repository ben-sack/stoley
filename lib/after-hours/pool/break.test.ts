import assert from 'node:assert/strict'
import { test } from 'node:test'
import { Ball, rack, step, strike, tick } from './physics'
import { PoolGame } from './game'
import { impact } from './stroke'
import { ball, halfWidth, radius } from './table'

const distance = (a: Ball, b: Ball) => Math.hypot(a.x - b.x, a.z - b.z)

function layout(live: Ball[]) {
  let sum = 0, pairs = 0, touching = 0, clustered = 0
  for (const a of live) {
    if (live.some(b => b !== a && distance(a, b) < ball.diameter + 0.001)) touching++
    for (const b of live) {
      if (a === b) continue
      sum += distance(a, b)
      pairs++
    }
  }
  // A chain of three or more balls with less than half a ball of free
  // cloth between neighbours counts as a cluster. Each ball counts once.
  const unseen = new Set(live)
  for (const a of live) {
    if (!unseen.delete(a)) continue
    const queue = [a]
    for (const b of queue) {
      for (const c of live) {
        if (unseen.has(c) && distance(b, c) < 1.5 * ball.diameter) {
          unseen.delete(c)
          queue.push(c)
        }
      }
    }
    if (queue.length >= 3) clustered += queue.length
  }
  return { spread: sum / pairs, touching, clustered }
}

function play(angle: number) {
  const balls = rack(), sides = new Set<string>()
  let rails = 0, scratch = false, ticks = 0
  strike(balls, { power: 1, angle, english: 0 })
  do {
    const moving = tick(balls, e => {
      if (e.type !== 'cushion') return
      const [x, , z] = e.position
      sides.add(Math.abs(x) === halfWidth ? 'x' + Math.sign(x) : 'z' + Math.sign(z))
      rails++
    })
    if (balls[0].down) scratch = true
    ticks++
    assert(ticks * step <= 10)
    if (!moving) break
  } while (true)
  const live = balls.slice(1).filter(b => !b.down)
  return { ...layout(live), rails, sides: sides.size, pocketed: 15 - live.length, scratch, seconds: ticks * step }
}

test('straight and near-straight breaks open the rack across the table', () => {
  const shots = Array.from({ length: 101 }, (_, i) => play((i - 50) * 0.02 / 50))
  const straight = shots[50]
  assert(!straight.scratch && straight.clustered === 0 && straight.spread > 0.7)
  const mean = (key: 'spread' | 'touching' | 'clustered' | 'rails') =>
    shots.reduce((sum, s) => sum + s[key], 0) / shots.length
  assert(mean('spread') > 0.7)
  assert(mean('touching') < 1 && mean('clustered') < 1.5)
  assert(mean('rails') > 15 && shots.every(s => s.sides >= 3))
  assert(shots.filter(s => s.pocketed === 1 || s.pocketed === 2).length >= 50)
  assert(shots.filter(s => s.scratch).length <= 20)
})

test('the shorter roll keeps the full break outcome, including scratches and rotations', () => {
  let total = 0, hints = 0
  for (let i = -50; i <= 50; i++) {
    const g = new PoolGame(), reference = rack()
    g.setAim({ angle: i * 0.02 / 50 })
    strike(reference, g.aim)
    let scratch = false
    let launched = false
    const off = g.onContact(e => { if (e.type === 'cue') launched = true })
    g.shoot()
    let ticks = 0
    // The impact frame itself includes the first solver tick.
    while (!launched && ticks < 1 / step) {
      g.advance(step)
      ticks++
    }
    off()
    assert(launched && Math.abs(ticks * step - impact) <= step + 1e-9)
    for (let n = 1; n <= 1 / step; n++) {
      tick(reference)
      if (reference[0].down) scratch = true
      if (n > 1) {
        g.advance(step)
        ticks++
      }
      if (n % 60 === 0) assert.deepEqual(g.balls, reference)
    }
    while (tick(reference)) if (reference[0].down) scratch = true
    while (g.busy && ticks < 6 / step) {
      g.advance(step)
      ticks++
    }
    assert(!g.busy)
    total += ticks * step - impact
    assert.deepEqual(g.balls, reference)
    assert.equal(g.result?.scratch, scratch)
    g.lineUp()
    if (g.advice === 'line') {
      assert(g.guide().object?.pocket)
      hints++
    }
  }
  assert(total / 101 < 3.8)
  assert(hints >= 90)
})

test('a split hit shares momentum and leaves a separate soft collision unchanged', () => {
  const balls = rack().slice(0, 5)
  const [cue, left, right, a, b] = balls
  Object.assign(cue, { x: 0, z: 0, vz: -1 })
  Object.assign(left, { x: -radius, z: -Math.sqrt(3) * radius - step * 0.99 })
  Object.assign(right, { x: radius, z: left.z })
  Object.assign(a, { x: 0, z: 0.5, vx: 0.5 })
  Object.assign(b, { x: ball.diameter, z: 0.5 })
  const isolated = structuredClone([a, b])
  tick(isolated)
  tick(balls)
  assert.deepEqual([a, b], isolated)
  assert(left.vx < 0 && right.vx > 0 && left.vz < -0.5 && right.vz < -0.5)
  assert(Math.abs(left.vz - right.vz) < 0.001)
})

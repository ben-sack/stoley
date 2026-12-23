import assert from 'node:assert/strict'
import { test } from 'node:test'
import { dropDuration, enterCup, sampleDrop } from './drop'
import { PoolGame } from './game'
import { Contact, rack, step, tick } from './physics'
import { ballHeight, halfWidth, pocket, pockets, radius, table } from './table'

function scratch() {
  const game = new PoolGame()
  game.balls = game.balls.slice(0, 1)
  Object.assign(game.balls[0], { x: 0.25, z: 0 })
  game.setAim({ power: 0.3, angle: Math.PI / 2 })
  return game
}

function replay(fps: number, pause = false) {
  const game = scratch(), events: Contact[] = [], samples = []
  const off = game.onContact(e => events.push(e))
  game.shoot()
  let frames = 0
  for (let i = 1; i < 2 * fps && game.busy; i++) {
    game.advance(1 / fps)
    const b = game.balls[0]
    if (b.drop) {
      assert(b.down)
      frames++
      if (i % (fps / 30) === 0) samples.push(sampleDrop(b.drop, step))
      if (pause && frames === 2) {
        const before = structuredClone(game.balls)
        game.setVisible(false)
        game.advance(0.2)
        assert.deepEqual(game.balls, before)
        game.setVisible(true)
      }
    } else if (frames) assert.deepEqual(b, rack()[0])
  }
  off()
  assert.equal(frames / fps, dropDuration)
  assert.equal(events.filter(e => e.type === 'pocket').length, 1)
  assert(!game.busy)
  return { samples, events, balls: game.balls }
}

test('scratch completes its full drop before replacement at 30/60/120 Hz and across pause', () => {
  const expected = replay(30)
  assert.deepEqual(replay(60), expected)
  assert.deepEqual(replay(120, true), expected)
  const reduced = scratch()
  reduced.setReduced(true)
  reduced.shoot()
  assert(!reduced.busy)
  assert.deepEqual(reduced.balls, expected.balls)
})

test('rack and reduced motion during a drop discard the animation', () => {
  for (const reset of [true, false]) {
    const game = scratch()
    game.shoot()
    game.advance(0.25)
    game.advance(0.25)
    game.advance(0.05)
    assert(game.balls[0].drop)
    if (reset) game.rackAgain()
    else game.setReduced(true)
    game.advance(0.2)
    assert(!game.busy)
    assert.deepEqual(game.balls, reset ? rack() : rack().slice(0, 1))
  }
})

test('object ball enters with momentum, stays inside the cup and leaves the same resting state', () => {
  const run = (animate: boolean) => {
    const balls = rack().slice(0, 2), events: Contact[] = []
    Object.assign(balls[1], { x: halfWidth - pocket.dropRadius - step, z: 0, vx: 2 })
    let frames = 0
    while (tick(balls, e => events.push(e), animate)) {
      const drop = balls[1].drop!
      const p = sampleDrop(drop, step)
      if (frames === 0) {
        assert.equal(p.x, balls[1].x)
        assert.equal(p.y, ballHeight)
        const next = sampleDrop({ ...drop, ticks: 1 }, step)
        assert(next.x > p.x && next.x - p.x <= drop.vx * step)
      }
      assert(p.y >= table.bedHeight - pocket.cupDepth + radius)
      if (p.y <= table.bedHeight) assert(Math.abs(p.x - halfWidth) + radius < pocket.dropRadius)
      frames++
      assert(frames <= dropDuration / step)
    }
    assert.equal(frames, animate ? dropDuration / step : 0)
    assert(balls[1].down && !balls[1].drop)
    return { balls, events }
  }
  assert.deepEqual(run(true), run(false))
})

test('oblique and fast drops in all six pockets clear the rolled cloth edge', () => {
  for (const p of pockets) {
    const length = Math.hypot(p.x, p.z)
    for (const speed of [0.01, 1, 9]) {
      const drop = enterCup({ x: p.x * (1 - pocket.dropRadius / length),
        z: p.z * (1 - pocket.dropRadius / length), vx: speed * Math.sign(p.x), vz: speed / 3 })
      for (drop.ticks = 0; drop.ticks < dropDuration / step; drop.ticks++) {
        const pos = sampleDrop(drop, step)
        const radial = Math.hypot(pos.x - p.x, pos.z - p.z)
        assert(radial <= pocket.dropRadius + 1e-12)
        if (pos.y < ballHeight) {
          const h = Math.max(0, pos.y - table.bedHeight)
          assert(radial + Math.sqrt(radius ** 2 - h ** 2) <= pocket.dropRadius - pocket.lipInset + 1e-12)
        }
      }
    }
  }
})

import assert from 'node:assert/strict'
import { test } from 'node:test'
import { PoolGame } from './game'
import { Contact } from './physics'
import { buildStroke, CuePlayer, impact, ready } from './stroke'

const shot = { angle: 0.013, power: 1, english: -0.35 }
const goal = { ...shot, x: 0, z: 0 }

function simulate(fps: number, pause = false, reduced = false) {
  const game = new PoolGame()
  const events: Contact[] = []
  const off = game.onContact(e => events.push(e))
  game.setReduced(reduced)
  game.setAim(shot)
  game.shoot()
  const checkpoints = []
  if (reduced) assert(!game.busy)
  for (let frame = 1; frame <= 15 * fps && game.busy; frame++) {
    game.advance(1 / fps)
    if (frame % (fps / 10) === 0 && frame <= fps) checkpoints.push(structuredClone(game.balls))
    if (pause && (frame === fps || frame === fps / 5)) {
      const snapshot = structuredClone([game.balls, game.frame, events])
      game.setVisible(false)
      game.advance(10)
      assert.deepEqual([game.balls, game.frame, events], snapshot)
      game.setVisible(true)
    }
  }
  assert(!game.busy)
  off()
  return { balls: game.balls, checkpoints, events }
}

test('identical paths, contacts and result across frame rates and view changes', () => {
  const expected = simulate(60)
  assert.deepEqual(simulate(30), expected)
  assert.deepEqual(simulate(120), expected)
  assert.deepEqual(simulate(60, true), expected)
  assert.equal(expected.events[0].type, 'cue')
  assert(expected.events.some(e => e.type === 'ball'))
  assert(expected.events.every(e => e.strength >= 0 && e.strength <= 1 && e.position.every(Number.isFinite)))
  const reduced = simulate(60, false, true)
  assert.deepEqual(reduced.balls, expected.balls)
  assert.deepEqual(reduced.events, [])
})

test('stroke is seekable, interruptible and independent of hands', () => {
  const timeline = buildStroke(ready(goal), goal)
  const frame = timeline.at(impact)
  assert.deepEqual(timeline.at(-1), timeline.at(0))
  assert.deepEqual(timeline.at(10), timeline.at(timeline.duration))
  assert.deepEqual(timeline.at(impact), frame)
  assert.deepEqual(frame.grips.map(g => g.pose), ['cue-bridge', 'cue-grip'])
  const player = new CuePlayer()
  player.play(goal)
  player.seek(impact)
  player.advance(1)
  player.interrupt({ ...goal })
  assert.deepEqual(player.get().frame, frame)
  player.interrupt({ ...goal, angle: 1 })
  assert.deepEqual(player.get().frame.nodes, frame.nodes)
  player.skip()
  assert.equal(player.get().status, 'idle')
  player.setReduced(true)
  player.play(goal)
  assert.deepEqual(player.get().frame, timeline.at(timeline.duration))
})

test('held stroke and reset neither launch nor leave queued shots', () => {
  const game = new PoolGame()
  let count = 0
  game.onContact(() => count++)
  game.shoot()
  game.player.seek(impact)
  game.advance(1)
  assert.equal(count, 0)
  game.rackAgain()
  game.advance(1)
  assert.deepEqual(game.balls, new PoolGame().balls)
  assert(!game.busy)
  assert.equal(count, 0)
})

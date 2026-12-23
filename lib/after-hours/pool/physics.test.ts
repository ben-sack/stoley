import { test } from 'node:test'
import assert from 'node:assert/strict'
import { kineticEnergy, rack, step, strike, tick } from './physics'
import { ball, halfLength, halfWidth, pockets } from './table'

test('128 seeded full-power breaks stay separated, contained and dissipative on every tick', () => {
  let seed = 3117
  const random = () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
    return seed / 2 ** 32
  }
  for (let i = 0; i < 128; i++) {
    const balls = rack()
    let hit = false
    const shot = { angle: i ? (random() - 0.5) * 0.108 : 0, power: 1, english: i ? 2 * random() - 1 : 0 }
    strike(balls, shot)
    let energy = kineticEnergy(balls)
    for (let frame = 0; ; frame++) {
      const moving = tick(balls, e => { if (e.type === 'ball') hit = true })
      const next = kineticEnergy(balls)
      assert(next <= energy + 1e-12)
      energy = next
      for (let j = 0; j < balls.length; j++) {
        const a = balls[j]
        if (a.down) continue
        assert(Math.abs(a.x) < halfWidth && Math.abs(a.z) < halfLength)
        for (let k = j + 1; k < balls.length; k++) {
          const b = balls[k]
          if (!b.down) assert((b.x - a.x) ** 2 + (b.z - a.z) ** 2 >= (ball.diameter - 1e-9) ** 2)
        }
      }
      if (!moving) break
      assert(frame * step < 20)
    }
    assert(hit)
    assert.equal(energy, 0)
    assert(!balls[0].down)
  }
})

for (const p of pockets) {
  test(`pocket at ${p.x}, ${p.z} takes an object ball and returns a scratch to free cloth`, () => {
    for (const index of [0, 1]) {
      const balls = rack().slice(0, 2)
      Object.assign(balls[1 - index], balls[0], { id: 1 - index })
      const b = balls[index]
      Object.assign(b, { x: 0, z: 0, vx: p.x * 4, vz: p.z * 4 })
      let drops = 0
      for (let n = 0; n < 1 / step; n++) {
        if (!tick(balls, e => { if (e.type === 'pocket') drops++ })) break
      }
      assert.equal(drops, 1)
      assert.equal(b.down, index === 1)
      if (index === 0) assert(Math.abs(b.x) >= ball.diameter)
    }
  })
}

test('opposite english reverses the deflection on a square bank', () => {
  const rebound = (english: number) => {
    const balls = rack().slice(0, 1)
    strike(balls, { angle: Math.PI / 2, power: 0.6, english })
    for (let i = 0; i < 0.15 / step; i++) tick(balls)
    assert(balls[0].vx < 0)
    return balls[0].vz
  }
  assert(rebound(-1) * rebound(1) < 0)
})

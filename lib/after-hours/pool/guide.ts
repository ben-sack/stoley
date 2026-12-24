import { Ball, Emit, Shot, strike, tick } from './physics'
import { ball, Point, pockets } from './table'

export interface Guide {
  end: Point
  scratch: boolean
  object?: { id: number; start: Point; end: Point; pocket: boolean }
}

const point = ({ x, z }: Point) => ({ x, z })

/** Stop each line at its first obstruction, drop or natural stop. The contact
 * callback runs inside the substep, before any subsequent rebound or respot. */
export function predict(balls: Ball[], shot: Shot): Guide {
  const copy: Ball[] = balls.filter(b => !b.down).map(b => ({ ...b, rotation: [...b.rotation] }))
  const white = copy[0]
  const guide: Guide = { end: point(white), scratch: false }
  let tracked = white, done = false
  const hit: Emit = ({ type, id, other }) => {
    if (done || (id !== tracked.id && other !== tracked.id)) return
    if (guide.object) {
      guide.object.end = point(tracked)
      guide.object.pocket = type === 'pocket'
      done = true
    } else {
      guide.end = point(white)
      guide.scratch = type === 'pocket'
      // The white is always first in a pair.
      if (other === undefined) done = true
      else {
        tracked = copy.find(b => b.id === other)!
        guide.object = { id: other, start: point(balls.find(b => b.id === other)!), end: point(tracked), pocket: false }
      }
    }
  }
  strike(copy, shot)
  do {
    tick(copy, hit, false)
    if (done) return guide
  } while (tracked.vx || tracked.vz || tracked.rollX || tracked.rollZ)
  if (guide.object) guide.object.end = point(tracked)
  else guide.end = point(white)
  return guide
}

/** A requested hint only changes aim. Rank short, square shots first, then
 * verify against real contacts at the player's chosen power and side spin. */
export function suggest(balls: Ball[], shot: Shot) {
  const white = balls[0]
  const routes = []
  for (const b of balls) {
    if (!b.id || b.down) continue
    for (const p of pockets) {
      const dx = p.x - b.x, dz = p.z - b.z, run = Math.hypot(dx, dz)
      // Aim at the white's centre when the ball is struck towards the pocket.
      const x = b.x - dx * ball.diameter / run - white.x
      const z = b.z - dz * ball.diameter / run - white.z
      const reach = Math.hypot(x, z)
      const cosine = (x * dx + z * dz) / (run * reach)
      if (cosine > 0.5) routes.push({ id: b.id, angle: Math.atan2(x, -z), score: run + reach - cosine })
    }
  }
  routes.sort((a, b) => a.score - b.score)
  for (const { id, angle } of routes.slice(0, 8)) {
    const { object } = predict(balls, { ...shot, angle })
    if (object?.id === id && object.pocket) return angle
  }
}

import { Ball, Emit, Shot, strike, tick } from './physics'
import { ball, Point, pockets, radius } from './table'

export const trailSize = 8

export interface Guide {
  end: Point
  scratch: boolean
  trail: Point[]
  object?: { id: number; start: Point; end: Point; pocket: boolean }
}

const point = ({ x, z }: Point) => ({ x, z })

// Only show the initial direction, even when the solver predicts a direct pot.
export function objectTip({ start, end, pocket }: NonNullable<Guide['object']>) {
  const dx = end.x - start.x, dz = end.z - start.z
  const distance = Math.hypot(dx, dz)
  const length = Math.max(0, Math.min(0.35, distance - (pocket ? radius : 0)))
  const scale = length / (distance || 1)
  return { x: start.x + dx * scale, z: start.z + dz * scale }
}

/** Stop each line at its first obstruction, drop or natural stop. The contact
 * callback runs inside the substep, before any subsequent rebound or respot. */
export function predict(balls: Ball[], shot: Shot): Guide {
  const copy: Ball[] = balls.filter(b => !b.down).map(b => ({ ...b, rotation: [...b.rotation] }))
  const white = copy[0]
  const guide: Guide = { end: point(white), scratch: false, trail: [] }
  let first = true, following = false
  let object: Ball | undefined
  const hit: Emit = ({ type, id, other }) => {
    if (first) {
      if (id !== white.id) return
      first = false
      guide.end = point(white)
      guide.scratch = type === 'pocket'
      following = !guide.scratch
      // The white is always first in a pair.
      if (other !== undefined) {
        object = copy.find(b => b.id === other)!
        guide.object = { id: other, start: point(balls.find(b => b.id === other)!), end: point(object), pocket: false }
      }
      return
    }
    if (id === white.id) following = false
    if (object && guide.object && (id === object.id || other === object.id)) {
      guide.object.end = point(object)
      guide.object.pocket = type === 'pocket'
      object = undefined
    }
  }
  strike(copy, shot)
  const resting = (b: Ball) => !(b.vx || b.vz || b.rollX || b.rollZ)
  do {
    tick(copy, hit, false)
    if (first && resting(white)) {
      guide.end = point(white)
      break
    }
    // Sample actual positions: the white can curve as it starts rolling.
    if (following) {
      const last = guide.trail[guide.trail.length - 1] ?? guide.end
      const spacing = guide.trail.length ? radius : radius * 1.5
      if ((white.x - last.x) ** 2 + (white.z - last.z) ** 2 >= spacing ** 2) guide.trail.push(point(white))
      if (guide.trail.length === trailSize || resting(white)) following = false
    }
    if (object && guide.object && resting(object)) {
      guide.object.end = point(object)
      object = undefined
    }
  } while (first || following || object)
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

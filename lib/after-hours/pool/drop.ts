import { ballHeight, pocket, pockets, Point, radius } from './table'

export interface Drop extends Point {
  vx: number
  vz: number
  centre: Point
  ticks: number
}

export function enterCup({ x, z, vx, vz }: Point & { vx: number; vz: number }): Drop {
  const distance = (p: Point) => (p.x - x) ** 2 + (p.z - z) ** 2
  const centre = pockets.reduce((a, b) => distance(a) < distance(b) ? a : b)
  return { x, z, vx, vz, centre, ticks: 0 }
}

export const dropDuration = 0.2
function ease(t: number) {
  t = Math.min(1, Math.max(0, t))
  return t * t * (3 - 2 * t)
}

// Only the drawing position changes. The contact solver keeps the entry
// position, zero velocity and the same "down" flag throughout.
export function sampleDrop(drop: Drop, step: number) {
  const time = drop.ticks * step
  const { x, z, vx, vz, centre } = drop
  const dx = x - centre.x, dz = z - centre.z
  // Start with the entry velocity. Dampen travel against leather and steer
  // towards the centre as the cup narrows. Use the inscribed circular part
  // of the slot, so side and corner cups share the same bounds.
  const travel = time / (1 + time * Math.hypot(vx, vz) / pocket.dropRadius)
  const px = dx + vx * travel, pz = dz + vz * travel
  const rim = Math.hypot(dx, dz)
  const inside = pocket.dropRadius - pocket.lipInset - radius
  const limit = rim + (inside - rim) * ease(time / 0.055)
  const factor = Math.min(1 - ease(time / dropDuration), limit / (Math.hypot(px, pz) || 1))
  // Briefly roll over the lip before free fall. Stop with the bottom of
  // the ball on the leather floor.
  const fallTime = Math.sqrt(2 * pocket.cupDepth / 9.81)
  const fall = Math.max(0, time - (dropDuration - fallTime)) / fallTime
  return {
    x: centre.x + px * factor, z: centre.z + pz * factor,
    y: ballHeight - pocket.cupDepth * fall ** 2,
    scale: 1 - ease(time / dropDuration),
  }
}

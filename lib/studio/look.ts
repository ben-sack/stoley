import type { View, V3 } from '../after-hours/scene-manifest'
import { turn, type Shape, type Shots } from './views'

export type SpotId = 'photo' | 'computer' | 'notebook' | 'tv' | 'console' | 'keys' | 'pads'
type Spot = {
  id: SpotId
  /** What one can click, in the room, and where its label hangs. */
  box: [V3, V3]
  mark: V3
  view: Record<Shape, View>
}

const RAD = Math.PI / 180
const STAND: Record<Shape, View> = {
  wide: { position: [-.1, 1.62, 1.15], target: [.93, 1.22, -1.05], fov: 66 },
  tall: { position: [-.6, 1.62, 1.3], target: [.72, 1.16, -1], fov: 78 },
}
// The picture ends where the room does: x and z of the last thing worth
// seeing on either side, just past the console and past the panels over the
// desk. Beyond are bare walls, and no fourth one. Then the floor to stand on.
export const EDGE = { left: [-1.62, -1.9], right: [2.8, .74] }
const FLOOR = { x: [-1.1, .2], z: [-.95, 1.6] }

export function spots(cameras: Shots): Spot[] {
  return [
    { id: 'photo', box: [[-.88, 1.7, -2.02], [.16, 2.42, -1.9]], mark: [-.36, 1.76, -1.94],
      view: { wide: { position: [-.25, 1.74, -.3], target: [-.2, 1.96, -1.98], fov: 48 }, tall: { position: [-.36, 1.7, -.1], target: [-.36, 1.98, -1.98], fov: 58 } } },
    { id: 'computer', box: [[1.85, 1, -.72], [2.05, 1.5, .04]], mark: [1.93, 1.44, -.34],
      view: { wide: { position: [.98, 1.34, -.3], target: [1.95, 1.2, -.24], fov: 50 }, tall: { position: [.9, 1.34, -.34], target: [1.95, 1.22, -.34], fov: 74 } } },
    { id: 'notebook', box: [[1.2, .72, .2], [1.64, .8, .58]], mark: [1.42, .79, .39],
      view: { wide: { position: [1.06, 1.3, .5], target: [1.43, .74, .47], fov: 42 }, tall: { position: [1.06, 1.34, .385], target: [1.42, .74, .385], fov: 32 } } },
    { id: 'tv', box: [[.76, .52, -1.95], [1.4, 1.12, -1.3]], mark: [1.05, .82, -1.42], view: cameras.room },
    { id: 'console', box: [[-1.6, 0, -2], [.76, 1, -1.42]], mark: [-.36, .86, -1.6], view: cameras.records },
    { id: 'keys', box: [[1.22, .7, -1.08], [1.66, .84, -.24]], mark: [1.36, .82, -.66], view: cameras.keys },
    { id: 'pads', box: [[1.22, .7, -.24], [1.6, .86, .2]], mark: [1.38, .81, -.01], view: cameras.instrument },
  ]
}

/** Where a ray enters a box, as a distance along it. */
export function enters(from: V3, way: V3, [lo, hi]: [V3, V3]) {
  let near = 0, far = Infinity
  for (let i = 0; i < 3; i++) {
    const a = (lo[i] - from[i]) / way[i], b = (hi[i] - from[i]) / way[i]
    near = Math.max(near, Math.min(a, b))
    far = Math.min(far, Math.max(a, b))
  }
  return near <= far ? near : undefined
}

/** How far the gaze may go to the left and right from here, in radians. */
export function reach(at: V3, fov: number, aspect: number): [number, number] {
  const half = Math.atan(Math.tan(fov * RAD / 2) * aspect)
  const to = ([x, z]: number[]) => Math.atan2(x - at[0], at[2] - z)
  const left = to(EDGE.left) + half, right = to(EDGE.right) - half
  return left < right ? [left, right] : [(left + right) / 2, (left + right) / 2]
}

const within = (n: number, a: number, b: number) => Math.max(a, Math.min(b, n))
const blank = (): View => ({ position: [0, 0, 0], target: [0, 0, 0], fov: 0 })
const copy = (a: View): View => ({ position: [...a.position], target: [...a.target], fov: a.fov })
const angles = ({ position: p, target: q }: View) => {
  const x = q[0] - p[0], y = q[1] - p[1], z = q[2] - p[2], flat = Math.hypot(x, z)
  return [Math.atan2(x, -z), Math.atan2(y, flat), Math.hypot(flat, y)]
}

// He got up. From here one looks round by dragging and walks up to things.
export function createLook(cameras: Shots) {
  const all = spots(cameras), listeners = new Set<() => void>()
  const now = blank(), base = blank()
  let spot: Spot | null = null, stand: View | null = null
  let from: View | null = null, t = 1, time = 1
  let yaw = 0, pitch = 0, toYaw = 0, toPitch = 0, card = 0
  const tell = () => listeners.forEach(fn => fn())
  function go(seconds: number) {
    from = now.fov ? copy(now) : null
    t = from ? 0 : 1
    time = seconds
    yaw = pitch = toYaw = toPitch = 0
  }
  return {
    all,
    get spot() { return spot?.id ?? null },
    /** How much of the card is up: 0 to 1. */
    get card() { return card },
    subscribe(fn: () => void) { listeners.add(fn); return () => { listeners.delete(fn) } },
    visit(id: SpotId | null) {
      if (id === (spot?.id ?? null)) return
      spot = all.find(s => s.id === id) ?? null
      go(1.3)
      tell()
    },
    /** Walks to a place on the floor and keeps looking the same way. */
    walk(x: number, z: number) {
      if (spot || !now.fov) return
      const [a, b, far] = angles(now), at: V3 = [within(x, FLOOR.x[0], FLOOR.x[1]), 1.62, within(z, FLOOR.z[0], FLOOR.z[1])]
      const flat = Math.cos(b) * far
      const way = Math.hypot(at[0] - now.position[0], at[2] - now.position[2])
      go(.5 + way * .45)
      stand = { position: at, target: [at[0] + Math.sin(a) * flat, at[1] + Math.sin(b) * far, at[2] - Math.cos(a) * flat], fov: STAND.wide.fov }
    },
    drag(x: number, y: number) { toYaw += x; toPitch += y },
    /** Back where he got up, for the next time. */
    reset() {
      stand = from = null
      t = 1
      yaw = pitch = toYaw = toPitch = 0
      now.fov = 0
      if (spot) { spot = null; tell() }
    },
    hit(origin: V3, way: V3): SpotId | null {
      let best = Infinity, id: SpotId | null = null
      for (const s of all) {
        const d = enters(origin, way, s.box)
        if (d !== undefined && d < best) { best = d; id = s.id }
      }
      return id
    },
    /** The view after dt more seconds, and whether anything still moves. */
    step(dt: number, shape: Shape, aspect: number, calm: boolean): { view: View; moving: boolean } {
      const goal = spot ? spot.view[shape] : stand ?? STAND[shape]
      t = calm ? 1 : Math.min(1, t + dt / time)
      const k = t * t * (3 - 2 * t)
      const view = from && t < 1 ? turn(from, goal, k, base) : goal
      const [a, b, far] = angles(view)
      const [left, right] = reach(view.position, view.fov, aspect)
      // A composed view may show more than that; where he walked to, he turns back to the room.
      const walked = stand && !spot
      toYaw = within(toYaw, walked ? left - a : Math.min(0, left - a), walked ? right - a : Math.max(0, right - a))
      toPitch = within(toPitch, Math.min(0, -.6 - b), Math.max(0, .3 - b))
      const ease = calm ? 1 : 1 - Math.exp(-dt * 14)
      yaw += (toYaw - yaw) * ease
      pitch += (toPitch - pitch) * ease
      card += (Number(!!spot) - card) * (calm ? 1 : 1 - Math.exp(-dt * 5))
      if (Math.abs(Number(!!spot) - card) < .002) card = Number(!!spot)
      const flat = Math.cos(b + pitch) * far, p = view.position
      // The step in his walk, as on the way to the console.
      const bob = from && t < 1 && !spot ? .009 * Math.sin(t * Math.PI) * Math.sin(t * Math.PI * 2 * Math.max(1, Math.round(time * 1.8))) : 0
      now.position = [p[0], p[1] + bob, p[2]]
      now.target = [p[0] + Math.sin(a + yaw) * flat, p[1] + bob + Math.sin(b + pitch) * far, p[2] - Math.cos(a + yaw) * flat]
      now.fov = view.fov
      return { view: now, moving: t < 1 || card !== Number(!!spot) || Math.abs(toYaw - yaw) + Math.abs(toPitch - pitch) > .0004 }
    },
  }
}
export type Look = ReturnType<typeof createLook>

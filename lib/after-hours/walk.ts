import type { V3, View, ViewName } from './scene-manifest'

/**
 * Where the camera may go. Pure: no clock and no scene, so walk.test.ts can check every route against the furniture.
 * Runtime axes, metres, [x, z]. Points and heights come from docs/after-hours/plans, option A.
 */
type P2 = [number, number]
type Point = 'front' | 'beside' | 'aisle' | 'opening' | 'inside' | 'behind' | 'turn' | 'sit'
export type Stop = Point | ViewName

/** `yaw` is where a walker looks at that point: 0 is straight away from the arrival camera, positive turns left. Not wrapped, so that the
 *  way to the television always turns left behind the brick and the way back turns right again, never through a full circle. */
const POINTS: Record<Point, { at: P2; yaw: number }> = {
  front: { at: [-0.3, 1.0], yaw: 0 }, //      in front of the rug, coming from the records
  beside: { at: [1.2, 1.4], yaw: -0.1 }, //   round the front of the chair
  aisle: { at: [2.3, 1.0], yaw: 0 }, //       right of the chair and the floor lamp
  opening: { at: [2.35, -1.6], yaw: 0 },
  inside: { at: [2.32, -2.72], yaw: 0.35 },
  behind: { at: [-0.1, -2.75], yaw: 1.75 }, // along the back of the brick wall
  turn: { at: [-0.6, -3.5], yaw: 2.1 },
  sit: { at: [-0.85, -4.4], yaw: 2.6 }, //     between the sofa's place and the story table's
}
const ROADS: [Stop, Stop][] = [
  ['overview', 'front'], ['overview', 'aisle'], ['cabinet', 'front'], ['cabinet', 'deck'], ['front', 'beside'], ['beside', 'aisle'],
  ['aisle', 'opening'], ['opening', 'pool'], ['opening', 'inside'], ['inside', 'behind'], ['pool', 'behind'], ['behind', 'turn'], ['turn', 'sit'], ['sit', 'lounge'],
]
/** The three approved views of the corner see each other: the camera glides straight between them, as it always has. */
const CORNER: Stop[] = ['overview', 'cabinet', 'deck']
export const straight = (from: Stop[], to: ViewName) => CORNER.includes(to) && from.every((s) => CORNER.includes(s))

export type EndViews = Record<ViewName, View>
export interface Pose { position: V3; yaw: number; pitch: number; fov: number }
export interface Walk {
  duration: number
  length: number
  /** Seconds' share (0..1) at which the walk stands in the opening, before anything behind the brick can be seen. Null if it never passes it. */
  gate: number | null
  /** Stops on either side of that moment, from which a new walk may set out. */
  between: (t: number) => Stop[]
  at: (t: number) => Pose
}

export function poseOf(v: View): Pose {
  const [x, y, z] = v.target.map((c, i) => c - v.position[i])
  return { position: v.position, yaw: Math.atan2(-x, -z), pitch: Math.atan2(y, Math.hypot(x, z)), fov: v.fov }
}

const dist = (a: P2, b: P2) => Math.hypot(a[0] - b[0], a[1] - b[1])
const isPoint = (s: Stop): s is Point => s in POINTS

function route(p: P2, from: Stop[], to: ViewName, where: (s: Stop) => P2) {
  const best = new Map<Stop, { d: number; way: Stop[] }>()
  for (const s of from) best.set(s, { d: dist(p, where(s)), way: [s] })
  const open = new Set(from)
  while (open.size) {
    const s = Array.from(open).reduce((a, b) => (best.get(b)!.d < best.get(a)!.d ? b : a))
    open.delete(s)
    const { d, way } = best.get(s)!
    if (s === to) return way
    for (const road of ROADS) {
      const i = road.indexOf(s)
      if (i < 0) continue
      const next = road[1 - i], far = d + dist(where(s), where(next))
      if (far < (best.get(next)?.d ?? Infinity)) { best.set(next, { d: far, way: [...way, next] }); open.add(next) }
    }
  }
  throw new Error(`no way to ${to}`)
}

const ease = (t: number) => t * t * t * (t * (6 * t - 15) + 10)
const clamp = (t: number, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, t))
const CORNERING = 0.45
const SPACING = 0.05

/** A walk to `to`. `from` is where the camera may set out: its view, or while walking the stops on either side of it. */
export function plan(start: Pose, from: Stop[], to: ViewName, views: EndViews): Walk {
  const where = (s: Stop): P2 => (isPoint(s) ? POINTS[s].at : [views[s].position[0], views[s].position[2]])
  const end = poseOf(views[to]), p0: P2 = [start.position[0], start.position[2]]
  const way = route(p0, from, to, where)
  // the stop the camera is standing on is not a corner to walk to
  const stops: (Stop | null)[] = dist(p0, where(way[0])) < 0.02 && way.length > 1 ? [way[0], ...way.slice(1)] : [null, ...way]
  const line = [p0, ...stops.slice(1).map((s) => where(s!))]

  // Straight runs with rounded corners, as in plan.py, cut into even steps.
  const raw: { p: P2; leg: number }[] = [{ p: p0, leg: 0 }]
  for (let i = 1; i < line.length - 1; i++) {
    const [a, b, c] = [line[i - 1], line[i], line[i + 1]], la = dist(a, b) || 1e-6, lc = dist(b, c) || 1e-6
    const k = Math.min(CORNERING, la / 2, lc / 2)
    const u = [0, 1].map((j) => b[j] + ((a[j] - b[j]) * k) / la), v = [0, 1].map((j) => b[j] + ((c[j] - b[j]) * k) / lc)
    for (let n = 0; n <= 8; n++) {
      const t = n / 8
      raw.push({ p: [0, 1].map((j) => (1 - t) ** 2 * u[j] + 2 * t * (1 - t) * b[j] + t * t * v[j]) as P2, leg: n <= 4 ? i - 1 : i })
    }
  }
  raw.push({ p: line[line.length - 1], leg: Math.max(0, line.length - 2) })
  const sums = [0]
  for (let i = 1; i < raw.length; i++) sums.push(sums[i - 1] + dist(raw[i - 1].p, raw[i].p))
  const length = sums[sums.length - 1], count = Math.max(2, Math.ceil(length / SPACING))
  const track: P2[] = [], legs: number[] = [], sinceLeg: number[] = []
  const legStart: number[] = []
  raw.forEach((r, i) => { if (legStart[r.leg] === undefined) legStart[r.leg] = sums[i] })
  for (let n = 0, i = 0; n <= count; n++) {
    const s = (length * n) / count
    while (i < raw.length - 2 && sums[i + 1] < s) i++
    const t = clamp((s - sums[i]) / (sums[i + 1] - sums[i] || 1))
    track.push([0, 1].map((j) => raw[i].p[j] + (raw[i + 1].p[j] - raw[i].p[j]) * t) as P2)
    const leg = raw[i + 1].leg; legs.push(leg)
    const next = legStart[leg + 1] ?? length
    sinceLeg.push(clamp((s - legStart[leg]) / (next - legStart[leg] || 1)))
  }

  // Look where the stops say, blended along each leg and then smoothed over about a metre, so that the head never snaps round.
  const yawAt = line.map((_, i) => (i === 0 ? start.yaw : i === line.length - 1 ? end.yaw : isPoint(stops[i]!) ? POINTS[stops[i] as Point].yaw : poseOf(views[stops[i] as ViewName]).yaw))
  let yaw = track.map((_, n) => yawAt[legs[n]] + (yawAt[legs[n] + 1] - yawAt[legs[n]]) * sinceLeg[n])
  const half = Math.round(0.6 / SPACING)
  for (let pass = 0; pass < 2; pass++) {
    yaw = yaw.map((_, n) => {
      const w = Math.min(half, n, count - n) // the window narrows towards the ends, which stay exact
      let sum = 0
      for (let i = n - w; i <= n + w; i++) sum += yaw[i]
      return sum / (2 * w + 1)
    })
  }

  const duration = clamp(length / 2.6, 2.5, 4)
  let gate: number | null = null
  if (track[0][1] > POINTS.opening.at[1]) {
    const n = track.findIndex((p) => p[1] <= POINTS.opening.at[1] + 0.05)
    if (n > 0) { let lo = 0, hi = 1; for (let i = 0; i < 30; i++) { const m = (lo + hi) / 2; if (ease(m) < n / count) lo = m; else hi = m } gate = lo }
  }
  const sample = (t: number) => { const f = ease(clamp(t)) * count, i = Math.min(count - 1, Math.floor(f)); return { i, k: f - i } }
  return {
    duration, length, gate,
    between: (t) => {
      if (t >= 1) return [to]
      const leg = legs[sample(t).i], ends = [stops[leg], stops[leg + 1]].filter((s): s is Stop => !!s)
      return leg === 0 && !stops[0] ? Array.from(new Set([...from, ...ends])) : ends
    },
    at: (t) => {
      const { i, k } = sample(t), e = ease(clamp(t)), mix = (a: number, b: number, w = k) => a + (b - a) * w
      if (t >= 1) return { ...end }
      return {
        position: [mix(track[i][0], track[i + 1][0]), mix(start.position[1], end.position[1], e), mix(track[i][1], track[i + 1][1])],
        yaw: mix(yaw[i], yaw[i + 1]), pitch: mix(start.pitch, end.pitch, e), fov: mix(start.fov, end.fov, e),
      }
    },
  }
}

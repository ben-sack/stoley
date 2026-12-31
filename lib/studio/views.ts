import type { View, V3 } from '../after-hours/scene-manifest'

export type Shape = 'wide' | 'tall'
export type Glass = { x: number; y: number; w: number; h: number }
/** Four corners from the top left, clockwise. */
export type Quad = [number, number][]
export type Shots = Record<'start' | 'room' | 'keys' | 'records' | 'deck' | 'instrument' | 'crt', Record<Shape, View>>
export type Path = { pull: number; room: number; listen: number; keys: number; make: number; look: number }
// Only count consecutive animation frames. Idle gaps and video cadence
// aren't evidence that the device can't keep up with a moving camera.
export function resolution() {
  let slow = 0
  return (dpr: number, delta: number, moving: boolean) => {
    if (!moving || delta > .15) slow = 0
    else if (delta > .026) slow++
    else slow = Math.max(0, slow - 2)
    if (slow < 12) return dpr
    slow = 0
    return Math.max(.75, dpr - .5) // One step: each costs a long frame.
  }
}

export const unit = (n: number) => Math.max(0, Math.min(1, n))
const soft = (n: number) => n * n * (3 - 2 * n)

export function path(scroll: number, listen: number, keys: number, make: number, look: number, calm: boolean): Path {
  const step = (a: number, b: number) => calm ? Number(scroll >= (a + b) / 2) : soft(unit((scroll - a) / (b - a)))
  return { pull: step(0, listen * .53), room: step(listen * .53, listen * .6),
    listen: step(listen * .58, listen), keys: step(listen, keys), make: step(keys, make), look: step(make, look) }
}

// The live deck and the shelf moved with the DJ console. The hands, their
// eyes and the records keep the frame they were fitted in: x carries that
// frame to the deck's new place, shelf is what the sleeves moved within it.
export const station = { x: -.1954, shelf: .3354 }
export function atStation(v: View): View {
  const along = (p: V3): V3 => [p[0] + station.x, p[1], p[2]]
  return { ...v, position: along(v.position), target: along(v.target) }
}

export function mix(a: View, b: View, t: number, into?: View): View {
  if (t <= 0) return a
  if (t >= 1) return b
  const out = into ?? { position: [0, 0, 0], target: [0, 0, 0], fov: 0 }
  for (let i = 0; i < 3; i++) {
    out.position[i] = a.position[i] + (b.position[i] - a.position[i]) * t
    out.target[i] = a.target[i] + (b.target[i] - a.target[i]) * t
  }
  out.fov = a.fov + (b.fov - a.fov) * t
  return out
}

// He sits and turns his head: the eyes move from one place to the other while
// the gaze swings round them, instead of the point looked at sliding through
// the room. `lean` lets the body follow later than the head.
export function turn(a: View, b: View, t: number, into: View, lean = t): View {
  const look = ({ position: p, target: q }: View) => {
    const x = q[0] - p[0], y = q[1] - p[1], z = q[2] - p[2], flat = Math.hypot(x, z)
    return [Math.atan2(x, -z), Math.atan2(y, flat), Math.hypot(flat, y)]
  }
  const from = look(a), to = look(b), fov = a.fov + (b.fov - a.fov) * lean
  const [yaw, pitch, far] = from.map((n, i) => n + (to[i] - n) * t)
  for (let i = 0; i < 3; i++) into.position[i] = a.position[i] + (b.position[i] - a.position[i]) * lean
  const [x, y, z] = into.position, flat = Math.cos(pitch) * far
  into.target[0] = x + Math.sin(yaw) * flat
  into.target[1] = y + Math.sin(pitch) * far
  into.target[2] = z - Math.cos(yaw) * flat
  into.fov = fov
  return into
}

// What he or a visitor plays fades as Shows comes up over the room. `end` is
// where the room ends on the page, `h` the height of the picture.
export const heard = (y: number, end: number, h: number) => 1 - soft(unit((y - end + h * .9) / (h * .65)))

// He plays with his hands two octaves apart: lean back until both are seen.
export function playing(v: View, shape: Shape, t: number): View {
  const wide = shape === 'wide'
  return { position: v.position, target: [v.target[0], v.target[1] - (wide ? 0 : .02) * t, v.target[2] + (wide ? -.05 : -.03) * t], fov: v.fov + (wide ? 3 : 21) * t }
}

// At the ends of the shelf the live gaze follows the chosen record. Back
// away just during extraction to make room across a portrait screen.
export function frameHands(eyes: View, step: string | null, time: number, aspect: number, away = 2.6, takes = .24): View {
  // Seconds since extraction started, even when there was a previous
  // record. Ease back further as jacket and disc move apart, then return
  // to the fitted view while the record is carried over to the platter.
  const spread = step === 'sleeve-and-record-out' || step === 'carry'
    ? soft(unit((time - 2.08) / .39)) * soft(unit((away + takes - time) / takes)) : 0
  if (aspect >= .9) {
    if (!spread) return eyes
    return mix(eyes, { position: [-.5, 1.66, -1.04], target: [-.485, 1.05, -1.81], fov: 56 }, spread)
  }
  if (step === 'tonearm-on') {
    return mix(eyes, { position: [-.87, 1.24, -1.24], target: [-.56, .85, -1.6], fov: 55 }, soft(unit(time / .46)))
  }
  if (step === 'lift') return mix(eyes, { position: [-.87, 1.24, -1.24], target: [-.56, .85, -1.6], fov: 55 }, soft(unit((1.7 - time) / .46)))
  if (step !== 'sleeve-and-record-out' && step !== 'carry' && step !== 'record-down') return eyes
  const k = soft(unit((eyes.position[2] + 1.16) / .03))
  const offset = (p: V3): V3 => [p[0] - .064 * k, p[1] + .07 * k, p[2] + .105 * k]
  const target = offset(eyes.target)
  target[1] += .028 * k
  const carry = { ...eyes, position: offset(eyes.position), target }
  const fov = 360 / Math.PI * Math.atan(.506 / aspect)
  return mix(carry, { position: [-.55, 1.76, -.84], target: [-.55, 1.15, -1.51], fov }, spread)
}

// The still and the perspective camera both crop about the image centre.
export function opening(w: number, h: number, glass: Glass, aspect: number, t: number) {
  const height = Math.max(h, w / aspect), width = height * aspect
  const x = w / 2 + (glass.x - .5) * width * t, y = h / 2 + (glass.y - .5) * height * t
  const scale = Math.pow(Math.max(w / (width * glass.w), h / (height * glass.h)), 1 - t)
  return { width: width * scale, height: height * scale, x, y }
}

// CSS for a w by h box whose corners come to lie on these four points.
export function laid(w: number, h: number, [a, b, c, d]: Quad) {
  const dx1 = b[0] - c[0], dx2 = d[0] - c[0], sx = a[0] - b[0] + c[0] - d[0]
  const dy1 = b[1] - c[1], dy2 = d[1] - c[1], sy = a[1] - b[1] + c[1] - d[1]
  const k = dx1 * dy2 - dx2 * dy1, g = (sx * dy2 - dx2 * sy) / k, i = (dx1 * sy - sx * dy1) / k
  const m = [(b[0] - a[0] + g * b[0]) / w, (b[1] - a[1] + g * b[1]) / w, 0, g / w,
    (d[0] - a[0] + i * d[0]) / h, (d[1] - a[1] + i * d[1]) / h, 0, i / h, 0, 0, 1, 0, a[0], a[1], 0, 1]
  return 'matrix3d(' + m.map(n => n.toFixed(9)).join(',') + ')'
}

// How far his hands have gone from what they were at, 0 to 1. It follows
// the scroll and not a clock, however fast one leaves.
export const left = {
  keys: (p: Path) => Math.max(unit((.93 - p.keys) / .13), unit(p.make / .14)),
  desk: (p: Path) => Math.max(unit((.85 - p.make) / .25), unit(p.look / .12)),
  deck: (p: Path) => Math.max(unit(p.keys / .1), unit((.98 - p.listen) / .09)),
}

// On a phone the panel covers the lower part of the stage. The tall shots
// of the console and the machine frame what is left above it, at least as
// wide as the shape they were composed for.
export function above(h: number, w: number, covered: number, shape: number) {
  const open = Math.max(1, h - covered)
  return h / open * Math.max(1, shape * open / w)
}

import { ball, ballHeight, corner, direction, halfLength, halfWidth, pocket, radius, side } from './table'
import type { Point } from './table'
import type { V3 } from '../scene-manifest'
import type { Quat } from '../timeline'
import { Drop, dropDuration, enterCup } from './drop'

export interface Ball extends Point {
  id: number
  down: boolean
  drop?: Drop
  vx: number
  vz: number
  // Surface speeds (m/s). Pure roll when rollX = vx, rollZ = vz.
  rollX: number
  rollZ: number
  spin: number // around +Y
  rotation: Quat
}

export interface Shot { angle: number; power: number; english: number }
export interface Contact {
  type: 'cue' | 'ball' | 'cushion' | 'pocket'
  id: number
  other?: number // second ball in a pair
  strength: number // 0..1
  position: V3 // table local
}
export type Emit = (contact: Contact) => void

export const step = 1 / 600
const breakSpeed = 9 // m/s
const inertia = 2 / 5 // I/(m r²), solid sphere
const slideLoss = 0.2 * 9.81
const rollLoss = 0.018 * 9.81
const spinLoss = 1.8
const tolerance = 1e-10

export function kineticEnergy(balls: Ball[]) {
  // Per unit ball mass, including rotational energy.
  let total = 0
  for (const b of balls) {
    total += b.vx ** 2 + b.vz ** 2 + inertia * (b.rollX ** 2 + b.rollZ ** 2 + b.spin ** 2)
  }
  return total / 2
}

function makeBall(id: number, x: number, z: number): Ball {
  return { id, x, z, down: false, vx: 0, vz: 0, rollX: 0, rollZ: 0, spin: 0, rotation: [0, 0, 0, 1] }
}

// Integrate the visible orientation at the same rate as contact physics.
// Angular velocity in table axes is (rollZ, spin, -rollX) / radius.
function rotate(b: Ball, dt: number) {
  const speed = Math.sqrt(b.rollZ ** 2 + b.spin ** 2 + b.rollX ** 2)
  if (!speed) return
  const half = speed * dt / (2 * radius), scale = Math.sin(half) / speed
  const x = b.rollZ * scale, y = b.spin * scale, z = -b.rollX * scale, w = Math.cos(half)
  const q = b.rotation
  const [i, j, k, r] = q
  q[0] = w * i + x * r + y * k - z * j
  q[1] = w * j + y * r + z * i - x * k
  q[2] = w * k + z * r + x * j - y * i
  q[3] = w * r - x * i - y * j - z * k
}

export function rack() {
  const balls = [makeBall(0, 0, halfLength / 2)]
  const order = [1, 10, 3, 4, 8, 12, 9, 5, 14, 7, 6, 15, 2, 11, 13]
  // Slight clearance between rows keeps the entire triangle from starting
  // in contact. Identical on every rack, with the apex on the foot spot.
  const spacing = ball.diameter + ball.rackGap
  for (let row = 0; row < 5; row++) {
    for (let col = 0; col <= row; col++) {
      balls.push(makeBall(order[balls.length - 1], (col - row / 2) * spacing,
        -halfLength / 2 - row * Math.sqrt(3) * (spacing / 2)))
    }
  }
  return balls
}

function contact(emit: Emit | undefined, type: Contact['type'], speed: number, x: number, z: number, id: number, other?: number) {
  emit?.({ type, id, other, strength: Math.min(1, speed / breakSpeed), position: [x, ballHeight, z] })
}

export function strike(balls: Ball[], shot: Shot, emit?: Emit) {
  const b = balls[0]
  const d = direction(shot.angle)
  const speed = breakSpeed * Math.max(0, Math.min(1, shot.power))
  b.vx = d.x * speed
  b.vz = d.z * speed
  b.spin = speed * Math.max(-1, Math.min(1, shot.english))
  contact(emit, 'cue', speed, b.x - d.x * radius, b.z - d.z * radius, b.id)
}

function cloth(b: Ball, dt: number) {
  const dx = b.vx - b.rollX, dz = b.vz - b.rollZ
  const slip = Math.sqrt(dx * dx + dz * dz)
  if (slip > tolerance) {
    // Friction cancels slip at the contact patch without reversing it.
    const f = Math.min(slideLoss * dt / slip, 1 / (1 + 1 / inertia))
    b.vx -= f * dx
    b.vz -= f * dz
    b.rollX += f * dx / inertia
    b.rollZ += f * dz / inertia
  } else {
    const speed = Math.sqrt(b.vx * b.vx + b.vz * b.vz)
    const f = speed > rollLoss * dt ? 1 - rollLoss * dt / speed : 0
    b.rollX = b.vx *= f
    b.rollZ = b.vz *= f
  }
  b.spin = Math.sign(b.spin) * Math.max(0, Math.abs(b.spin) - spinLoss * dt)
}

// Tangential impulse limited by both slip and Coulomb friction.
function friction(slip: number, limit: number, bodies: number) {
  return Math.sign(-slip) * Math.min(limit, Math.abs(slip) / (bodies * (1 + 1 / inertia)))
}

interface Impact {
  a: Ball
  b: Ball
  jx: number
  jz: number
  spin: number
}

function pair(a: Ball, b: Ball, impacts: Impact[], emit?: Emit) {
  const dx = b.x - a.x, dz = b.z - a.z
  const squared = dx * dx + dz * dz
  if (squared > (ball.diameter + tolerance) ** 2) return false
  const distance = Math.sqrt(squared)
  const nx = distance ? dx / distance : 1, nz = distance ? dz / distance : 0
  const depth = ball.diameter - distance
  if (depth > 0) {
    a.x -= nx * depth / 2
    a.z -= nz * depth / 2
    b.x += nx * depth / 2
    b.z += nz * depth / 2
  }
  const vx = b.vx - a.vx, vz = b.vz - a.vz
  const closing = -(vx * nx + vz * nz)
  if (closing > tolerance) {
    const normal = (1 + 0.95) * closing / 2
    const tangent = friction(vz * nx - vx * nz + a.spin + b.spin, normal * 0.045, 2)
    const jx = nx * normal - nz * tangent, jz = nz * normal + nx * tangent
    impacts.push({ a, b, jx, jz, spin: tangent / inertia })
    contact(emit, 'ball', closing, (a.x + b.x) / 2, (a.z + b.z) / 2, a.id, b.id)
  }
  return depth > tolerance || closing > tolerance
}

function apply({ a, b, jx, jz, spin }: Impact, scale: number) {
  a.vx -= scale * jx
  a.vz -= scale * jz
  b.vx += scale * jx
  b.vz += scale * jz
  a.spin += scale * spin
  b.spin += scale * spin
}

// All closing pairs in a pass see the same incoming velocities. Otherwise
// the first neighbour in a tight triangle takes nearly the entire impulse.
function applyImpacts(impacts: Impact[]) {
  if (impacts.length === 1) return apply(impacts[0], 1)
  // Work on each connected set separately. An unrelated collision across
  // the table must never affect this group's restitution.
  while (impacts.length) {
    const group = [impacts.pop()!]
    const net = new Map<Ball, { x: number; z: number; spin: number }>()
    let isolated = 0
    const add = (b: Ball, x: number, z: number, spin: number) => {
      const v = net.get(b)
      if (v) {
        v.x += x
        v.z += z
        v.spin += spin
      } else {
        net.set(b, { x, z, spin })
        for (let i = impacts.length - 1; i >= 0; i--) {
          if (impacts[i].a === b || impacts[i].b === b) group.push(...impacts.splice(i, 1))
        }
      }
      isolated += x * x + z * z + inertia * spin * spin
    }
    for (const { a, b, jx, jz, spin } of group) {
      add(a, -jx, -jz, spin)
      add(b, jx, jz, spin)
    }
    // Twice the energy change is 2v·J + |J|² in mass-weighted units.
    // The linear term adds exactly. Limit the quadratic term when several
    // impulses reinforce on one ball, retaining equal and opposite forces.
    let combined = 0
    net.forEach(v => { combined += v.x * v.x + v.z * v.z + inertia * v.spin * v.spin })
    const scale = combined > isolated ? isolated / combined : 1
    for (const impact of group) apply(impact, scale)
  }
}

function rail(b: Ball, x: number, z: number, emit?: Emit) {
  const dx = b.x - x, dz = b.z - z
  const distance = Math.sqrt(dx * dx + dz * dz)
  if (distance >= radius) return false
  const nx = dx / distance, nz = dz / distance
  b.x = x + nx * radius
  b.z = z + nz * radius
  const closing = -(nx * b.vx + nz * b.vz)
  if (closing > tolerance) {
    const normal = (1 + 0.76) * closing
    const tangent = friction(nx * b.vz - nz * b.vx + b.spin, normal * 0.16, 1)
    b.vx += normal * nx - tangent * nz
    b.vz += normal * nz + tangent * nx
    b.spin += tangent / inertia
    contact(emit, 'cushion', closing, x, z, b.id)
  }
  return radius - distance > tolerance
}

function boundary(b: Ball, emit?: Emit) {
  const x = Math.abs(b.x), z = Math.abs(b.z)
  const dx = halfWidth - x, dz = halfLength - z
  if (dx >= pocket.dropRadius && dz >= radius) return false
  const nearest = Math.min(z, dz)
  if (dx <= 0 || dz <= 0 || dx * dx + nearest * nearest <= pocket.dropRadius ** 2) {
    contact(emit, 'pocket', Math.hypot(b.vx, b.vz), b.x, b.z, b.id)
    b.drop = enterCup(b)
    b.down = true
    b.vx = b.vz = b.rollX = b.rollZ = b.spin = 0
    return false
  }
  // Closest points on the two finite nose segments in this quadrant.
  const sx = Math.sign(b.x), sz = b.z < 0 ? -1 : 1
  const hit = dx < radius && rail(b, sx * halfWidth, sz * Math.max(side, Math.min(z, halfLength - corner)), emit)
  return (dz < radius && rail(b, sx * Math.min(x, halfWidth - corner), sz * halfLength, emit)) || hit
}

function resolve(balls: Ball[], emit?: Emit) {
  // Project positions in rack order, propagate impulses one layer per pass.
  const impacts: Impact[] = []
  for (let pass = 0; pass < 128; pass++) {
    let changed = false
    for (const b of balls) {
      if (!b.down && boundary(b, emit)) changed = true
    }
    for (let i = 0; i < balls.length; i++) {
      const a = balls[i]
      if (a.down) continue
      for (let j = i + 1; j < balls.length; j++) {
        if (!balls[j].down && pair(a, balls[j], impacts, emit)) changed = true
      }
    }
    if (!changed) break
    if (impacts.length) {
      applyImpacts(impacts)
      impacts.length = 0
    }
  }
}

function replaceCue(balls: Ball[]) {
  // Sixteen disjoint candidate sites in the head half. At most fifteen blocked.
  for (let row = 0; row < 4; row++) {
    for (const column of [0, -1, 1, -2]) {
      const x = column * 2 * ball.diameter, z = halfLength / 2 + row * 2 * ball.diameter
      if (balls.every(b => b.down || (b.x - x) ** 2 + (b.z - z) ** 2 >= ball.diameter ** 2)) {
        Object.assign(balls[0], makeBall(0, x, z))
        return
      }
    }
  }
}

function moving(b: Ball) {
  return b.vx || b.vz || b.rollX || b.rollZ || b.spin
}

function simulate(balls: Ball[], emit?: Emit) {
  // Max launch energy bounds any one speed to ~10.65 m/s. Keep fast
  // impacts under 4.5 mm of travel per ball to reduce penetration bias.
  const count = balls.some(b => b.vx ** 2 + b.vz ** 2 > 25) ? 4 : 1
  const dt = step / count
  for (let i = 0; i < count; i++) {
    for (const b of balls) {
      if (b.down || !moving(b)) continue
      cloth(b, dt)
      rotate(b, dt)
      b.x += b.vx * dt
      b.z += b.vz * dt
    }
    resolve(balls, emit)
  }
}

/** One fixed tick. Returns false once settled, including scratch replacement. */
export function tick(balls: Ball[], emit?: Emit, animate = true) {
  for (const b of balls) {
    if (b.drop && ++b.drop.ticks * step >= dropDuration) delete b.drop
  }
  // Once only drops remain, never project the resting balls again.
  if (balls.some(moving)) simulate(balls, emit)
  if (!animate) {
    for (const b of balls) if (b.drop) delete b.drop
  }
  if (balls.some(b => moving(b) || b.drop)) return true
  if (balls[0].down) replaceCue(balls)
  return false
}

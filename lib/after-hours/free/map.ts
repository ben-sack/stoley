import type { V3 } from '../scene-manifest'

/** On the floor, runtime axes: [x, z]. */
export type P2 = [number, number]
/** An upright prism. */
export interface Prism { poly: P2[]; z0: number; z1: number }
export interface Solid extends Prism { id: string }

/** Plan data has y away from the arrival camera; the runtime has z towards it. */
export const fromPlan = (poly: number[][]): P2[] => poly.map(([x, y]) => [x, -y])

const CELL = 0.1
const EPS = 1e-4
export const dist = (a: P2, b: P2) => Math.hypot(a[0] - b[0], a[1] - b[1])

/** Signed distance from p to a polygon's edge (negative inside) and the direction straight away from it. */
function edge(p: P2, poly: P2[]) {
  let best = Infinity, nx = 0, nz = 0, inside = false
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [ax, az] = poly[j], [bx, bz] = poly[i], dx = bx - ax, dz = bz - az
    const t = Math.max(0, Math.min(1, ((p[0] - ax) * dx + (p[1] - az) * dz) / (dx * dx + dz * dz || 1)))
    const x = p[0] - ax - t * dx, z = p[1] - az - t * dz, d = Math.hypot(x, z)
    if (d < best) {
      best = d
      if (d > 1e-9) { nx = x / d; nz = z / d } else { const l = Math.hypot(dx, dz) || 1; nx = dz / l; nz = -dx / l }
    }
    if (az > p[1] !== bz > p[1] && p[0] < ((bx - ax) * (p[1] - az)) / (bz - az) + ax) inside = !inside
  }
  return inside ? { d: -best, nx: -nx, nz: -nz } : { d: best, nx, nz }
}

/** Distance along a ray to an upright prism, or Infinity. Convex outlines only, which all of the plan's are. */
export function hit(o: V3, dir: V3, { poly, z0, z1 }: Prism) {
  let near = 1e-4, far = Infinity
  const clip = (den: number, num: number) => { // inside where den * t <= num
    if (Math.abs(den) < 1e-12) { if (num < 0) far = -1 } else if (den > 0) far = Math.min(far, num / den); else near = Math.max(near, num / den)
  }
  clip(dir[1], z1 - o[1]); clip(-dir[1], o[1] - z0)
  let area = 0
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) area += poly[j][0] * poly[i][1] - poly[i][0] * poly[j][1]
  const s = Math.sign(area)
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const nx = s * (poly[i][1] - poly[j][1]), nz = -s * (poly[i][0] - poly[j][0])
    clip(nx * dir[0] + nz * dir[2], nx * (poly[j][0] - o[0]) + nz * (poly[j][1] - o[2]))
  }
  return near < far ? near : Infinity
}

/**
 * Where a person can stand. Pure geometry: no scene, no clock. Everything comes from room.json, which docs/after-hours/plans/plan.py writes.
 * A solid blocks if any of it is between the floor and the top of a head.
 */
export class WalkMap {
  private blocks: Solid[]
  private gate: P2[] | null = null
  private x0: number; private z0: number; private w: number; private h: number
  /** 1 where somebody can get to from the start. */
  private open: Uint8Array

  constructor(solids: Solid[], readonly radius: number, start: P2, head = 1.75) {
    this.blocks = solids.filter((s) => s.z0 < head)
    const xs = this.blocks.flatMap((s) => s.poly.map((p) => p[0])), zs = this.blocks.flatMap((s) => s.poly.map((p) => p[1]))
    this.x0 = Math.min(...xs); this.z0 = Math.min(...zs)
    this.w = Math.ceil((Math.max(...xs) - this.x0) / CELL) + 1; this.h = Math.ceil((Math.max(...zs) - this.z0) / CELL) + 1
    this.open = new Uint8Array(this.w * this.h)
    const first = this.cell(start), todo = [first]
    this.open[first] = 1
    while (todo.length) for (const n of this.around(todo.pop()!)) if (!this.open[n] && this.clearance(this.at(n)) >= radius) { this.open[n] = 1; todo.push(n) }
  }

  /** Closes or opens the way into the back room. It never changes what counts as reachable. */
  setGate(poly: P2[] | null) { this.gate = poly }
  get gated() { return !!this.gate }

  private cell([x, z]: P2) { return Math.max(0, Math.min(this.h - 1, Math.round((z - this.z0) / CELL))) * this.w + Math.max(0, Math.min(this.w - 1, Math.round((x - this.x0) / CELL))) }
  private at(i: number): P2 { return [this.x0 + (i % this.w) * CELL, this.z0 + Math.floor(i / this.w) * CELL] }
  private around(i: number) {
    const x = i % this.w, out: number[] = []
    for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) {
      const n = i + dz * this.w + dx
      if ((dx || dz) && x + dx >= 0 && x + dx < this.w && n >= 0 && n < this.w * this.h) out.push(n)
    }
    return out
  }

  /** Distance from p to the nearest solid; negative inside one. */
  clearance(p: P2, gate = false) {
    let d = gate && this.gate ? edge(p, this.gate).d : Infinity
    for (const s of this.blocks) d = Math.min(d, edge(p, s.poly).d)
    return d
  }
  reachable(p: P2) {
    if (this.clearance(p) < this.radius - 2 * EPS) return false
    const c = this.cell(p)
    return !!this.open[c] || this.around(c).some((n) => this.open[n])
  }
  /** Every cell somebody can get to, for tests and for the audit. */
  cells() { return Array.from(this.open.keys()).filter((i) => this.open[i]).map((i) => this.at(i)) }

  /** The closest place to p that somebody can get to. p itself if it is one. */
  nearest(p: P2): P2 {
    if (this.reachable(p)) return p
    let best: P2 = p, d = Infinity
    for (let i = 0; i < this.open.length; i++) if (this.open[i]) { const q = this.at(i), e = dist(p, q); if (e < d) { d = e; best = q } }
    // cells are 10 cm apart: go on towards p until something is in the way
    return this.move(best, [p[0] - best[0], p[1] - best[1]])
  }

  /** Walks from a clear place by `by`, sliding along whatever is in the way. The result is always clear. */
  move(from: P2, by: P2): P2 {
    const n = Math.max(1, Math.ceil(Math.hypot(by[0], by[1]) / 0.04)), sx = by[0] / n, sz = by[1] / n
    let p = from
    for (let i = 0; i < n; i++) {
      let q: P2 = [p[0] + sx, p[1] + sz]
      for (let k = 0; k < 8; k++) {
        let worst = { d: this.radius - EPS, nx: 0, nz: 0 }
        for (const s of this.blocks) { const e = edge(q, s.poly); if (e.d < worst.d) worst = e }
        if (this.gate) { const e = edge(q, this.gate); if (e.d < worst.d) worst = e }
        if (!worst.nx && !worst.nz) break
        const push = this.radius - worst.d
        q = [q[0] + worst.nx * push, q[1] + worst.nz * push]
      }
      if (this.clearance(q, true) < this.radius - 2 * EPS) break // wedged between two things: stay where it was clear
      p = q
    }
    return p
  }

  /** Can somebody walk straight from a to b? */
  straight(a: P2, b: P2) {
    const n = Math.ceil(dist(a, b) / 0.05)
    for (let i = 1; i < n; i++) if (this.clearance([a[0] + ((b[0] - a[0]) * i) / n, a[1] + ((b[1] - a[1]) * i) / n]) < this.radius - 0.004) return false
    return true
  }

  /** Corners of a short way from a to b, ending at b. Null if there is none. Ignores the gate, which opens in time. */
  route(a: P2, b: P2): P2[] | null {
    if (this.straight(a, b)) return [b]
    const from = this.openNear(a), to = this.openNear(b)
    if (from < 0 || to < 0) return null
    const cost = new Float32Array(this.open.length).fill(Infinity), before = new Int32Array(this.open.length).fill(-1), goal = this.at(to)
    const heap: [number, number][] = [[0, from]]
    cost[from] = 0
    const up = (i: number) => { while (i) { const j = (i - 1) >> 1; if (heap[j][0] <= heap[i][0]) return; [heap[i], heap[j]] = [heap[j], heap[i]]; i = j } }
    const down = () => { for (let i = 0; ; ) { let k = i; for (const c of [2 * i + 1, 2 * i + 2]) if (c < heap.length && heap[c][0] < heap[k][0]) k = c; if (k === i) return; [heap[i], heap[k]] = [heap[k], heap[i]]; i = k } }
    while (heap.length) {
      const [, i] = heap[0], last = heap.pop()!
      if (heap.length) { heap[0] = last; down() }
      if (i === to) break
      const p = this.at(i)
      for (const n of this.around(i)) if (this.open[n]) {
        const c = cost[i] + dist(p, this.at(n))
        if (c < cost[n] - 1e-6) { cost[n] = c; before[n] = i; heap.push([c + dist(this.at(n), goal), n]); up(heap.length - 1) }
      }
    }
    if (from !== to && before[to] < 0) return null
    const cells: P2[] = [b]
    for (let i = to; i >= 0; i = before[i]) cells.unshift(this.at(i))
    // keep only the corners that are needed
    const way: P2[] = []
    for (let p = a, i = 0; i < cells.length; ) {
      let k = cells.length - 1
      while (k > i && !this.straight(p, cells[k])) k--
      p = cells[k]; way.push(p); i = k + 1
    }
    return way
  }
  private openNear(p: P2) {
    const c = this.cell(p)
    if (this.open[c]) return c
    return this.around(c).filter((n) => this.open[n]).sort((x, y) => dist(p, this.at(x)) - dist(p, this.at(y)))[0] ?? -1
  }
}

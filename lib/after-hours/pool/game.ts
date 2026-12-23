import { Contact, Emit, rack, Shot, step, strike, tick } from './physics'
import { CuePlayer, impact, ready } from './stroke'
import { ball, direction, halfLength, halfWidth, Point, radius } from './table'

const initial: Shot = { angle: 0, power: 1, english: 0 }

/** One instance per table, shared by the active renderer, hands and HTML controls. */
export class PoolGame {
  balls = rack()
  readonly player = new CuePlayer()
  private shot = initial
  private running = false
  private launched = false
  private visible = true
  private reduced = false
  private remainder = 0
  private listeners = new Set<() => void>()
  private contacts = new Set<Emit>()

  get aim() { return this.shot }
  get busy() { return this.running }
  get frame() { return this.running ? this.player.get().frame : ready(this.goal()) }
  private goal() {
    const { x, z } = this.balls[0]
    return { x, z, ...this.shot }
  }

  // Control changes and shot boundaries only. Motion is sampled imperatively.
  subscribe = (fn: () => void) => {
    this.listeners.add(fn)
    return () => { this.listeners.delete(fn) }
  }
  onContact(fn: Emit) {
    this.contacts.add(fn)
    return () => { this.contacts.delete(fn) }
  }
  private emit = (e: Contact) => this.contacts.forEach(fn => fn(e))
  private notify() { this.listeners.forEach(fn => fn()) }

  setAim(change: Partial<Shot>) {
    if (this.running) return
    const { angle, power, english } = { ...this.shot, ...change }
    if (![angle, power, english].every(Number.isFinite)) return
    this.shot = { angle: Math.atan2(Math.sin(angle), Math.cos(angle)),
      power: Math.min(1, Math.max(0.05, power)), english: Math.min(1, Math.max(-1, english)) }
    this.notify()
  }
  pointAt({ x, z }: Point) {
    const b = this.balls[0]
    if (Math.hypot(x - b.x, z - b.z) > radius) this.setAim({ angle: Math.atan2(x - b.x, b.z - z) })
  }
  guideLength() {
    const b = this.balls[0], d = direction(this.shot.angle)
    const edge = (pos: number, dir: number, half: number) =>
      dir === 0 ? Infinity : (Math.sign(dir) * half - pos) / dir
    let length = Math.min(edge(b.x, d.x, halfWidth), edge(b.z, d.z, halfLength))
    for (const a of this.balls) {
      if (a === b || a.down) continue
      const x = a.x - b.x, z = a.z - b.z
      const along = x * d.x + z * d.z
      const cross = x * d.z - z * d.x
      if (along > 0 && Math.abs(cross) < ball.diameter) {
        length = Math.min(length, along - Math.sqrt(ball.diameter ** 2 - cross ** 2))
      }
    }
    return Math.max(0, length)
  }

  rackAgain = () => {
    this.player.skip()
    this.running = false
    this.balls = rack()
    this.shot = initial
    this.notify()
  }
  shoot = () => {
    if (this.running || !this.visible) return
    this.running = true
    this.launched = false
    this.remainder = 0
    this.player.play(this.goal())
    if (this.reduced) this.finish()
    this.notify()
  }
  setVisible(visible: boolean) {
    this.visible = visible
    if (visible && this.reduced && this.running) this.finish()
  }
  setReduced(reduced: boolean) {
    this.reduced = reduced
    this.player.setReduced(reduced)
    if (reduced && this.visible && this.running) this.finish()
  }
  private launch(emit?: Emit) {
    this.launched = true
    strike(this.balls, this.player.get().goal!, emit)
  }
  private settle() {
    this.running = false
    this.shot = { ...this.shot, power: 0.35, english: 0 }
    this.notify()
  }
  private finish() {
    if (!this.launched) this.launch()
    while (tick(this.balls, undefined, false)) { /* same ticks, without animation or effects */ }
    this.settle()
  }

  advance(seconds: number) {
    if (!this.running || !this.visible || this.player.get().status === 'held') return
    this.remainder += Math.min(seconds, 0.25) / step
    const count = Math.floor(this.remainder + 1e-9)
    this.remainder -= count
    for (let i = 0; i < count && this.running; i++) {
      const before = this.player.get().frame.time
      this.player.advance(step)
      const { status, frame } = this.player.get()
      if (!this.launched && frame.time >= impact) {
        this.launch(before < impact ? this.emit : undefined)
      }
      if (this.launched && !tick(this.balls, this.emit) && status === 'idle') this.settle()
    }
  }
}

import { Contact, Emit, rack, Shot, step, strike, tick } from './physics'
import { Guide, predict, suggest } from './guide'
import { CuePlayer, impact, ready } from './stroke'
import { Point, radius } from './table'

const initial: Shot = { angle: 0, power: 1, english: 0 }
interface Result { left: number; potted: number; scratch: boolean }
type Advice = 'line' | 'bank' | ''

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
  private extra = 0
  private breakTicks = 0
  private preview?: Guide
  private scratch = false
  private before = 0
  private last?: Result
  private hint: Advice = ''
  private listeners = new Set<() => void>()
  private contacts = new Set<Emit>()

  get aim() { return this.shot }
  get busy() { return this.running }
  get result() { return this.last }
  get advice() { return this.hint }
  get cleared() { return this.last?.left === 0 }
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
  private record = (e: Contact) => {
    if (e.type === 'pocket' && e.id === 0) this.scratch = true
  }
  private emit = (e: Contact) => {
    this.record(e)
    this.contacts.forEach(fn => fn(e))
  }
  private notify() { this.listeners.forEach(fn => fn()) }

  setAim(change: Partial<Shot>, advice: Advice = '') {
    if (this.running || this.cleared) return
    const { angle, power, english } = { ...this.shot, ...change }
    if (![angle, power, english].every(Number.isFinite)) return
    this.shot = { angle: Math.atan2(Math.sin(angle), Math.cos(angle)),
      power: Math.min(1, Math.max(0.05, power)), english: Math.min(1, Math.max(-1, english)) }
    this.preview = undefined
    this.hint = advice
    this.notify()
  }
  pointAt({ x, z }: Point) {
    const b = this.balls[0]
    if (Math.hypot(x - b.x, z - b.z) > radius) this.setAim({ angle: Math.atan2(x - b.x, b.z - z) })
  }
  guide() {
    return this.preview ??= predict(this.balls, this.shot)
  }
  lineUp = () => {
    if (this.running || this.cleared) return
    if (!this.last) return this.setAim({ angle: 0 })
    const angle = suggest(this.balls, this.shot)
    if (angle === undefined) {
      this.hint = 'bank'
      this.notify()
    } else {
      this.setAim({ angle }, 'line')
    }
  }

  rackAgain = () => {
    this.player.skip()
    this.running = false
    this.balls = rack()
    this.shot = initial
    this.last = this.preview = undefined
    this.hint = ''
    this.notify()
  }
  shoot = () => {
    if (this.running || this.cleared || !this.visible) return
    this.running = true
    this.before = this.remaining()
    this.breakTicks = !this.last && this.before === 15 ? Math.round(1 / step) : 0
    this.scratch = false
    this.hint = ''
    this.launched = false
    this.remainder = this.extra = 0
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
  private remaining() { return this.balls.filter(b => b.id !== 0 && !b.down).length }
  private settle() {
    const left = this.remaining()
    this.last = { left, potted: this.before - left, scratch: this.scratch }
    this.preview = undefined
    this.running = false
    this.shot = { ...this.shot, power: 0.35, english: 0 }
    this.notify()
  }
  private finish() {
    if (!this.launched) this.launch()
    while (tick(this.balls, this.record, false)) { /* same ticks, without animation or effects */ }
    this.settle()
  }

  // Spend fewer display ticks on the last centimetres. Never skip a physics
  // tick, accelerate a drop, or change the timing of the stroke.
  private roll() {
    let speed2 = 0
    for (const b of this.balls) {
      if (b.drop) return tick(this.balls, this.emit)
      speed2 = Math.max(speed2, b.vx ** 2 + b.vz ** 2)
    }
    // Approach a constant visible pace, fading back to rest below 4 cm/s.
    if (speed2 < 0.2 ** 2) this.extra += 0.2 / Math.max(0.04, Math.sqrt(speed2)) - 1
    while (this.extra >= 1) {
      this.extra--
      if (!tick(this.balls, this.emit)) return false
      if (this.balls.some(b => b.drop)) { this.extra = 0; return true }
    }
    return tick(this.balls, this.emit)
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
      if (!this.launched) continue
      const natural = this.breakTicks > 0 || status !== 'idle'
      if (this.breakTicks > 0) this.breakTicks--
      const moving = natural ? tick(this.balls, this.emit) : this.roll()
      if (!moving && status === 'idle') this.settle()
    }
  }
}

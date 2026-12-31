import type { Change, ChangeFrame, buildChange, buildLift, buildNeedle, Eyes, HandData } from '@/art/after-hours/hands/pov/change.mjs'
import { SLEEVE_IDS } from '../../content'
import type { NodeState, Quat } from '../../timeline'
import type { PlaybackState } from '../../playback'
import { TONEARM } from '../../scene-manifest'
import { disc } from '../paths'
import { povCues } from './sounds'

/** How fast the whole change plays: 1 is the approved 12 s, 1.25 would be 9.6 s. Movement and sounds follow it together. */
export const PACE = 1

/** change.mjs, fetched when somebody comes to the turntable. */
export interface Builders { buildChange: typeof buildChange; buildNeedle: typeof buildNeedle; buildLift?: typeof buildLift }
export interface Arm { x: number; y: number }
type Op = { built: Change; time: number; cues: ReturnType<typeof povCues>; hands: boolean; rebuild: (data: HandData | null) => Change; run: number } & (
  | { kind: 'change'; from: string; to: string; yaw: number; needle: number | null; arm: Arm }
  | { kind: 'needle'; down: number }
  | { kind: 'lift'; up: number; free: () => void }
  | { kind: 'lower'; down: number })

/** A sound this late is dropped, as in the ritual's player. */
const STALE = 0.15
/** Lowering a lifted needle again after a pause, seconds. No hand: it is the arm's own lift. */
const LOWER = 0.3
const slot = (id: string) => { const i = (SLEEVE_IDS as readonly string[]).indexOf(id); return { id, slotX: i < 0 ? null : -0.5 + (i - 2) * 0.345 } }
const on = (y: number) => y < TONEARM.outer * 0.5
/** Turns a record about its own middle, which only its label shows. */
function spin(n: NodeState, yaw: number): NodeState {
  if (!yaw || !n.rotation) return n
  const [x, y, z, w] = n.rotation, s = Math.sin(yaw / 2), c = Math.cos(yaw / 2)
  return { ...n, rotation: [x * c - z * s, w * s + y * c, z * c + x * s, w * c - y * s] as Quat }
}

/**
 * The record change in first person, for ?move=free at the turntable. No scene, no browser, no clock of its own.
 * One thing happens at a time: a change, or the needle going down for Play. The ritual's player already stands at the end of a change when it starts,
 * so whatever ends one early (skip, leaving, another record) shows that resting state, and nothing can be left in the air.
 * Hands are data that may come late or never: the objects are the same without them.
 */
export class ChangePlayer {
  private op: Op | null = null
  private frame: ChangeFrame | null = null
  private data: HandData | null = null
  private aspect = 1.6
  private runs = 0
  private held = false
  /** The needle is down and waits for the music to start: its angle. */
  private resting: number | null = null
  private idle = 0
  private waiting: (() => void)[] = []
  private listeners = new Set<() => void>()
  /** A record is chosen but change.mjs is still on its way. */
  blocked = false
  onCue: ((cue: { id: string; gain: number }) => void) | null = null

  constructor(private build: Builders | null = null, readonly pace = PACE) {}

  get ready() { return !!this.build }
  setBuilders(b: Builders) { this.build = b }
  get active() { return !!this.op }
  get kind() { return this.op?.kind ?? null }
  get time() { return this.op?.time ?? 0 }
  get duration() { return this.op?.built.duration ?? 0 }
  get status(): 'idle' | 'playing' | 'held' { return this.op ? (this.held ? 'held' : 'playing') : 'idle' }
  get now() { return this.frame }
  /** Where to look from, and which run it belongs to: a new number is a new place to move to. Null leaves the eyes to the visitor. */
  get eyes(): (Eyes & { run: number }) | null { return this.op && this.op.kind !== 'lower' && this.frame ? { ...this.frame.eyes, run: this.op.run } : null }
  /** The tonearm while it is not the turntable's own. */
  get arm(): Arm | null { return this.op ? this.frame!.nodes.arm : this.resting !== null ? { x: 0, y: this.resting } : null }
  get needleDown() { return this.resting !== null && !this.op ? true : !!this.op && (this.op.kind === 'lift' ? this.op.time < this.op.up : this.op.kind !== 'change' && this.op.time >= this.op.down) }
  /** Records and sleeves over the ritual's resting state. `yaw` is how far the new record's label has turned. */
  nodes(yaw: number): Record<string, NodeState> | null {
    if (this.op?.kind !== 'change') return null
    const { arm: _, ...n } = this.frame!.nodes, { from, to } = this.op, out: Record<string, NodeState> = { ...n }
    out[disc(from)] = spin(out[disc(from)], this.op.yaw); out[disc(to)] = spin(out[disc(to)], yaw)
    return out
  }
  subscribe = (fn: () => void) => { this.listeners.add(fn); return () => { this.listeners.delete(fn) } }
  private tell() { this.listeners.forEach((fn) => fn()) }

  setHands(data: HandData | null) { this.data = data }
  setAspect(aspect: number) {
    if (aspect === this.aspect) return
    this.aspect = aspect
    if (this.op) { this.op.built = this.op.rebuild(this.op.hands ? this.data : null); this.show() }
  }

  private begin(op: Omit<Op, 'built' | 'time' | 'cues' | 'hands' | 'run'> & { rebuild: Op['rebuild'] }) {
    const built = op.rebuild(this.data)
    this.op = { ...op, built, time: 0, cues: povCues(built), hands: !!this.data, run: ++this.runs } as Op
    this.held = false; this.show(); this.tell()
  }
  private show() { const op = this.op!, f = op.built.at(op.time)
    // a needle that hung over the record is taken from where it is
    if (op.kind === 'change' && op.arm.x) f.nodes.arm = { ...f.nodes.arm, x: f.nodes.arm.x + op.arm.x * Math.max(0, 1 - op.time / 0.4) }
    this.frame = f }
  private release() { const w = this.waiting; this.waiting = []; w.forEach((fn) => fn()) }

  /** Another record has been chosen. `from` and `yaw` describe the one on the platter, `arm` where the tonearm is. */
  start(to: string, now: { from: string; yaw: number; arm: Arm }) {
    this.blocked = false; this.resting = null
    let { from, yaw } = now, arm = now.arm
    if (this.op?.kind === 'change') {
      const o = this.op, a = o.built.at(0).nodes, b = this.frame!.nodes
      // nothing but the needle has been touched yet: the old record is still the one to take off
      if (Object.keys(a).every((k) => k === 'arm' || JSON.stringify(a[k]) === JSON.stringify(b[k]))) { from = o.from; yaw = o.yaw; arm = b.arm } else { from = o.to; yaw = now.yaw; arm = { x: 0, y: 0 } }
    }
    if (this.op?.kind === 'lift') this.op.free()
    this.op = null; this.frame = null
    if (from === to) return this.tell()
    const needle = on(arm.y) ? Math.max(TONEARM.inner, arm.y) : null
    this.begin({ kind: 'change', from, to, yaw, needle, arm: needle === null ? { x: 0, y: 0 } : arm, rebuild: (d: HandData | null) => this.build!.buildChange({ from: slot(from), to: slot(to), needle, play: false, aspect: this.aspect }, d) } as Parameters<ChangePlayer['begin']>[0])
  }

  /** Play was pressed. Settles when the needle is on the record, and never fails. `arm` is where it is now; `quick` puts it there at once. */
  needle(arm: Arm, quick = false): Promise<void> {
    return new Promise((done) => {
      this.waiting.push(done)
      if (this.op || this.blocked) return // it follows by itself
      if (this.resting !== null) return this.release()
      if (quick || !this.build) { this.resting = on(arm.y) ? arm.y : TONEARM.outer; return this.release() }
      this.put(arm)
    })
  }
  /** Stop was pressed: a hand lifts the needle. Settles when it has left the record, or at once if there is nothing to lift. */
  lift(arm: Arm): Promise<void> {
    if (this.op || !on(arm.y) || !this.build?.buildLift) return Promise.resolve()
    this.resting = null
    return new Promise((free) => {
      const needle = Math.max(TONEARM.inner, arm.y); let up = 0
      const rebuild = (d: HandData | null) => { const b = this.build!.buildLift!({ needle, aspect: this.aspect }, d); up = b.up; return b }
      rebuild(null); this.begin({ kind: 'lift', up, free, rebuild } as Parameters<ChangePlayer['begin']>[0])
    })
  }
  private put(arm: Arm) {
    if (on(arm.y)) {
      const at = (t: number): ChangeFrame => ({ time: t, nodes: { arm: { x: arm.x * (1 - Math.min(1, t / LOWER)), y: arm.y } } as unknown as ChangeFrame['nodes'], eyes: { position: [0, 0, 0], target: [0, 0, 0], fov: 0 }, left: null, right: null, step: null })
      this.begin({ kind: 'lower', down: LOWER, rebuild: () => ({ at, duration: LOWER, beats: [], steps: [] }) } as Parameters<ChangePlayer['begin']>[0])
    } else {
      let down = 0
      const rebuild = (d: HandData | null) => { const b = this.build!.buildNeedle({ aspect: this.aspect }, d); down = b.down; return b }
      rebuild(null); this.begin({ kind: 'needle', down, rebuild } as Parameters<ChangePlayer['begin']>[0])
    }
  }

  private finish() {
    const op = this.op!, y = op.kind === 'change' || op.kind === 'lift' ? null : op.built.at(op.built.duration).nodes.arm.y
    this.op = null; this.frame = null; this.held = false
    if (op.kind === 'lift') op.free()
    if (y !== null) { this.resting = y; this.release() }
  }
  /** Straight to the resting state. If Play was pressed, the needle is down and the music may start. */
  skip = () => {
    if (!this.op) return
    this.finish()
    if (this.waiting.length) { this.resting = TONEARM.outer; this.release() }
    this.tell()
  }
  /** Play no longer counts: another record was chosen, or something else took over the sound. */
  forget() { this.release() }
  /** Every frame: once no hand is on the arm, it is the turntable's again as soon as the music has started or will not. */
  settle(status: PlaybackState['status'], dt: number) {
    if (this.op || this.resting === null || status === 'loading') { this.idle = 0; return }
    if (status !== 'paused' || (this.idle += dt) > 0.8) { this.resting = null; this.idle = 0 } // going on after a pause, `paused` lasts until the first sound
  }
  /** The visitor chose while change.mjs could not be had. Nobody may wait for a needle that never comes. */
  giveUp() { this.blocked = false; this.release() }

  /** For captures and tests: shows that moment and stays there. */
  seek = (t: number) => { if (this.op) { this.op.time = Math.max(0, Math.min(this.op.built.duration, t)); this.held = true; this.show(); this.tell() } }
  resume = () => { this.held = false }

  /** `turned` is how far the platter has turned since the last frame. */
  advance(dt: number, turned = 0) {
    const op = this.op
    if (!op) return
    if (op.kind === 'change') { const lift = op.built.steps.find((s) => s.name === 'old-record-off'); if (lift && op.time < lift.start + 1.1 / lift.rate) op.yaw += turned }
    if (this.held) return
    const from = op.time, to = from + dt * this.pace
    // hands that came late join where a step begins: there they are still on their way into the picture
    if (this.data && !op.hands && op.built.steps.some((s) => s.takes > from && s.takes <= to)) { op.built = op.rebuild(this.data); op.hands = true }
    op.time = Math.min(op.built.duration, to); this.show()
    for (const c of op.cues) if (c.at >= from && c.at < to && to - c.at < STALE * Math.max(1, this.pace)) this.onCue?.({ id: c.id, gain: c.gain })
    if (op.kind === 'lift') { if (op.time >= op.up) op.free() } else if (op.kind !== 'change' && op.time >= op.down) this.release() // the hand may still be on its way out
    if (to < op.built.duration) return
    this.finish()
    if (this.waiting.length) this.put({ x: 0, y: 0 })
    this.tell()
  }
}

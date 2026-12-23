import type { TimelinePlayer } from '../timeline'
import { disc, rotation } from './paths'
import { buildRitual, rest, type Name } from './timeline'

/** A sound this late is dropped: the picture has moved on, usually because the tab was hidden. */
const STALE = 0.15

/** A frame clock driven by the renderer. No media or wall-clock dependencies. */
export class RitualPlayer implements TimelinePlayer<string, Name> {
  private timeline: ReturnType<typeof buildRitual> | null = null
  private listeners = new Set<() => void>()
  private reduced = false
  private status: 'idle' | 'playing' | 'held' = 'idle'
  private frame
  private lastAngle: number
  private goal: string
  /** Called when playback crosses a sound. Never by seek, skip or reduced motion. */
  onCue: ((cue: { id: string; gain: number }) => void) | null = null

  constructor(initial: string, platterAngle = 0) {
    this.goal = initial
    this.frame = rest(initial)
    this.lastAngle = platterAngle
  }

  get = () => ({ frame: this.frame, goal: this.goal, status: this.status })
  get beats() { return this.timeline?.beats ?? [] }
  get duration() { return this.timeline?.duration ?? 0 }
  subscribe = (fn: () => void) => {
    this.listeners.add(fn)
    return () => { this.listeners.delete(fn) }
  }

  private show(time: number, held = false) {
    if (!this.timeline) return
    this.frame = this.timeline.at(time)
    this.status = held ? 'held' : this.frame.time === this.duration ? 'idle' : 'playing'
    this.listeners.forEach((fn) => fn())
  }

  interrupt = (goal: string) => {
    if (goal === this.goal) return
    this.timeline = buildRitual(this.frame, goal)
    this.goal = goal
    this.show(this.reduced ? this.duration : 0)
  }
  play = this.interrupt
  seek = (time: number) => this.show(this.reduced ? this.duration : time, true)
  skip = () => { if (this.status !== 'idle') this.show(this.duration) }
  resume = () => { if (this.status === 'held') this.show(this.frame.time) }
  setReduced = (value: boolean) => {
    this.reduced = value
    if (value) this.skip()
  }

  advance(dt: number, platterAngle: number) {
    // tt_record cancels the parent rotation. Only a seated disc inherits
    // *changes* in yaw, starting with the first frame after landing.
    const delta = platterAngle - this.lastAngle
    this.lastAngle = platterAngle
    if (this.status === 'playing') {
      const from = this.frame.time, to = from + dt
      this.show(to)
      for (const { start, sounds } of this.beats) for (const s of sounds ?? []) {
        const at = start + s.at
        if (at >= from && at < to && to - at < STALE) this.onCue?.({ id: s.id, gain: s.gain ?? 1 })
      }
    }
    else if (this.status === 'idle' && delta) {
      const { motion, nodes } = this.frame
      const angle = motion.yaw + delta
      const yaw = Math.atan2(Math.sin(angle), Math.cos(angle))
      const name = disc(this.goal)
      this.frame = {
        ...this.frame, motion: { ...motion, yaw },
        nodes: { ...nodes, [name]: { ...nodes[name], rotation: rotation(0, yaw) } },
      }
      this.listeners.forEach((fn) => fn())
    }
  }
}

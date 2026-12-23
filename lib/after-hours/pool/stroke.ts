import type { Beat, BuildTimeline, Frame, GripTarget, NodeState, Quat, Timeline, TimelinePlayer } from '../timeline'
import type { V3 } from '../scene-manifest'
import type { Shot } from './physics'
import { ballHeight, cue, direction, Point, radius } from './table'

export type Stroke = Shot & Point
type Phase = 'cue-back' | 'cue-strike' | 'cue-away'
const back = 0.32
export const impact = back + 0.1
const duration = impact + 0.28
const pitch = 0.09

function pose(goal: Stroke, gap: number): NodeState {
  const { x, z } = direction(goal.angle)
  const offset = radius * goal.english * 0.4
  const distance = Math.sqrt(radius ** 2 - offset ** 2) + gap
  const yaw = -goal.angle / 2
  const c = Math.cos(yaw), s = Math.sin(yaw)
  const cp = Math.cos(pitch / 2), sp = Math.sin(pitch / 2)
  return {
    position: [goal.x - x * distance - z * offset, ballHeight + gap * Math.tan(pitch),
      goal.z - z * distance + x * offset],
    rotation: [-c * sp, s * cp, s * sp, c * cp],
    visible: true,
  }
}

export function ready(goal: Stroke): Frame<Phase> {
  return { time: 0, nodes: { pool_cue: pose(goal, cue.readyGap) }, active: [], grips: [] }
}

function grips(gap: number): GripTarget[] {
  // The bridge stays put while the shaft slides between the fingers.
  return [
    { hand: 'left', node: 'pool_cue', pose: 'cue-bridge', rotation: [0, 0, 0, 1],
      position: [0, 0, (cue.bridgeFromBall - gap) / Math.cos(pitch)] },
    { hand: 'right', node: 'pool_cue', pose: 'cue-grip', rotation: [0, 0, 0, 1],
      position: [0, 0, cue.length - cue.gripFromButt] },
  ]
}

function blend(a: NodeState, b: NodeState, t: number): NodeState {
  const p = a.position!, q = a.rotation!, r = b.rotation!
  const sign = q.reduce((sum, v, i) => sum + v * r[i], 0) < 0 ? -1 : 1
  const rot = q.map((v, i) => v * (1 - t) + t * sign * r[i])
  const norm = Math.hypot(...rot)
  return {
    position: p.map((v, i) => v + (b.position![i] - v) * t) as V3,
    rotation: rot.map(v => v / norm) as Quat,
    visible: true,
  }
}

export const buildStroke: BuildTimeline<Stroke, Phase> = (from, goal) => {
  const pull = cue.backswing * (0.4 + goal.power * 0.6)
  const beats: Beat<Phase>[] = [
    { name: 'cue-back', start: 0, duration: back, grips: grips(cue.readyGap) },
    { name: 'cue-strike', start: back, duration: impact - back, grips: grips(pull) },
    { name: 'cue-away', start: impact, duration: duration - impact, grips: grips(0) },
  ]
  const initial = from.nodes.pool_cue
  const pulled = pose(goal, pull)
  return { beats, duration, at(t) {
    const time = Math.max(0, Math.min(t, duration))
    const beat = beats[time < back ? 0 : time < impact ? 1 : 2]
    const progress = (time - beat.start) / beat.duration
    const smooth = progress ** 2 * (3 - 2 * progress)
    let gap: number, node: NodeState
    if (time < back) {
      gap = cue.readyGap + (pull - cue.readyGap) * smooth
      node = time === 0 ? initial : blend(initial, pulled, smooth)
    } else if (time < impact) {
      gap = pull * (1 - progress ** 2)
      node = pose(goal, gap)
    } else {
      gap = cue.readyGap * smooth - cue.followThrough * goal.power * Math.sin(progress * Math.PI)
      node = time === duration ? { ...pose(goal, cue.readyGap), visible: false } : pose(goal, gap)
    }
    return { time, nodes: { pool_cue: node }, active: [{ name: beat.name, progress }],
      grips: time === duration ? [] : grips(gap) }
  } }
}

export class CuePlayer implements TimelinePlayer<Stroke, Phase> {
  private goal: Stroke | null = null
  private timeline?: Timeline<Phase>
  private reduced = false
  private status: 'idle' | 'playing' | 'held' = 'idle'
  private frame: Frame<Phase> = { time: 0, active: [], nodes: {}, grips: [] }
  private listeners = new Set<() => void>()

  get = () => ({ status: this.status, goal: this.goal, frame: this.frame })
  subscribe = (fn: () => void) => {
    this.listeners.add(fn)
    return () => { this.listeners.delete(fn) }
  }
  private show(time: number, held = false) {
    if (!this.timeline) return
    this.frame = this.timeline.at(time)
    this.status = held ? 'held' : this.frame.time === duration ? 'idle' : 'playing'
    this.listeners.forEach(fn => fn())
  }
  private start(from: Frame<Phase>, goal: Stroke) {
    this.goal = { ...goal }
    this.timeline = buildStroke(from, this.goal)
    this.show(this.reduced ? duration : 0)
  }
  play = (goal: Stroke) => this.start(ready(goal), goal)
  interrupt = (goal: Stroke) => {
    const g = this.goal
    if (!g) return this.play(goal)
    if (g.x === goal.x && g.z === goal.z && g.angle === goal.angle &&
        g.power === goal.power && g.english === goal.english) return
    this.start(this.frame, goal)
  }
  seek = (time: number) => this.show(this.reduced ? duration : time, true)
  resume = () => this.show(this.frame.time)
  skip = () => this.show(duration)
  setReduced = (reduced: boolean) => {
    this.reduced = reduced
    if (reduced) this.skip()
  }
  advance(dt: number) {
    if (this.status === 'playing') this.show(this.frame.time + dt)
  }
}

import type { Beat, BuildTimeline, Frame, GripTarget, NodeState, Timeline, TimelinePlayer } from '../timeline'
import type { Shot } from './physics'
import { ballHeight, cue, cushion, direction, halfLength, halfWidth, pocket, Point, radius, table } from './table'

export type Stroke = Shot & Point
type Phase = 'cue-back' | 'cue-strike' | 'cue-away'
const back = 0.32
export const impact = back + 0.1
const duration = impact + 0.28
const basePitch = 0.09

// A rounded maximum keeps the axis above both constraints as the aim crosses
// a corner or transitions back to a level shot.
function above(a: number, b: number) {
  const width = 0.025
  return Math.max(a, b) + Math.max(0, width - Math.abs(a - b)) ** 2 / (4 * width)
}

function stance(goal: Stroke) {
  const { x, z } = direction(goal.angle)
  // The front portion of both tapers fits this radius. Even at base pitch
  // the thicker remainder is already above the highest collar.
  const pad = cue.tipDiameter * 0.8
  const clearance = Math.min(halfWidth - Math.abs(goal.x), halfLength - Math.abs(goal.z))
  // At the very lip of an open jaw keep the contact line over the cloth.
  const offset = Math.min(radius * 0.4, Math.max(0, clearance) / 2) * goal.english
  const centreX = goal.x - z * offset, centreZ = goal.z + x * offset
  const contact = Math.sqrt(radius ** 2 - offset ** 2)
  let pitch = basePitch, forward = Infinity
  const top = table.railTop - ballHeight
  for (const [distance, rear] of [
    [halfWidth - centreX, -x], [halfWidth + centreX, x],
    [halfLength - centreZ, -z], [halfLength + centreZ, z],
  ]) {
    // Enclose the curved cushion, wood and collar in three steps. Inflate
    // each step by the shaft radius before testing the centre line.
    const run = distance - pad
    if (rear > 0) {
      pitch = above(pitch, Math.atan2((cushion.shoulderHeightAboveBed - radius + pad) * rear, Math.max(0, run)))
      pitch = above(pitch, Math.atan2((top + pad) * rear, run + cushion.shoulderDepth))
      pitch = above(pitch, Math.atan2((top + pocket.collarRise + pad) * rear, run + cushion.depth))
    }
    if (rear < 0) forward = Math.min(forward, Math.max(0, run) / -rear)
  }
  // A ball can stop over a jaw, with less than a tip's width to the nose
  // line. Come down from above there, including when nearly parallel.
  const margin = Math.min(halfWidth - Math.abs(centreX), halfLength - Math.abs(centreZ)) - pad
  const nearLip = Math.max(0, Math.min(1, 1 - margin / (pad / 2)))
  pitch += (Math.PI / 2 - pitch) * nearLip ** 2 * (3 - 2 * nearLip)
  const sin = Math.sin(pitch), cos = Math.cos(pitch)
  const limit = Math.min(contact + forward / cos,
    contact + (radius - pad) / sin, (1 - nearLip) * cue.followThrough)
  const yaw = -goal.angle / 2, c = Math.cos(yaw), s = Math.sin(yaw)
  const cp = Math.cos(pitch / 2), sp = Math.sin(pitch / 2)
  return { limit, pose(gap: number): NodeState {
    // Travel along the inclined shaft. At zero gap the tip is exactly on
    // the sphere even when side spin moves it off the centre line.
    const along = contact + gap
    return {
      position: [centreX - x * along * cos, ballHeight + along * sin, centreZ - z * along * cos],
      rotation: [-c * sp, s * cp, s * sp, c * cp],
      visible: true,
    }
  } }
}

type CueFrame = Frame<Phase> & { stroke?: Stroke; gap?: number }

export function ready(goal: Stroke): CueFrame {
  // Preview power with the first part of the draw, leaving room for the backswing.
  const gap = cue.readyGap + cue.backswing * 0.55 * goal.power
  return { time: 0, nodes: { pool_cue: stance(goal).pose(gap) }, active: [], grips: [],
    stroke: { ...goal }, gap }
}

function grips(gap: number): GripTarget[] {
  // The bridge stays put while the shaft slides between the fingers.
  return [
    { hand: 'left', node: 'pool_cue', pose: 'cue-bridge', rotation: [0, 0, 0, 1],
      position: [0, 0, cue.bridgeFromBall - gap] },
    { hand: 'right', node: 'pool_cue', pose: 'cue-grip', rotation: [0, 0, 0, 1],
      position: [0, 0, cue.length - cue.gripFromButt] },
  ]
}

// Interpolate aim and recompute clearance instead of blending through a rail.
function turn(from: Stroke, to: Stroke, t: number): Stroke {
  const delta = to.angle - from.angle
  return {
    x: from.x + (to.x - from.x) * t, z: from.z + (to.z - from.z) * t,
    angle: from.angle + Math.atan2(Math.sin(delta), Math.cos(delta)) * t,
    english: from.english + (to.english - from.english) * t, power: to.power,
  }
}

export const buildStroke: BuildTimeline<Stroke, Phase> = (from, goal) => {
  const start = from as CueFrame
  const initialGap = start.gap ?? cue.readyGap
  const target = stance(goal)
  const pull = cue.backswing * (0.4 + goal.power * 0.6)
  const beats: Beat<Phase>[] = [
    { name: 'cue-back', start: 0, duration: back, grips: grips(initialGap) },
    { name: 'cue-strike', start: back, duration: impact - back, grips: grips(pull) },
    { name: 'cue-away', start: impact, duration: duration - impact, grips: grips(0) },
  ]
  const initial = from.nodes.pool_cue
  return { beats, duration, at(t): CueFrame {
    const time = Math.max(0, Math.min(t, duration))
    const beat = beats[time < back ? 0 : time < impact ? 1 : 2]
    const progress = (time - beat.start) / beat.duration
    const smooth = progress ** 2 * (3 - 2 * progress)
    let stroke = goal
    let gap: number, node: NodeState
    if (time < back) {
      gap = initialGap + (pull - initialGap) * smooth
      stroke = turn(start.stroke ?? goal, goal, smooth)
      const path = stance(stroke)
      gap = Math.max(-path.limit, gap)
      node = time === 0 ? initial : path.pose(gap)
    } else if (time < impact) {
      gap = pull * (1 - progress ** 2)
      node = target.pose(gap)
    } else {
      const follow = Math.min(target.limit, cue.followThrough * goal.power)
      gap = cue.readyGap * smooth - follow * Math.sin(progress * Math.PI)
      node = time === duration ? { ...target.pose(cue.readyGap), visible: false } : target.pose(gap)
    }
    return { time, stroke, gap, nodes: { pool_cue: node }, active: [{ name: beat.name, progress }],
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

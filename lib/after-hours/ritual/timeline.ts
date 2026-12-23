import type { Beat, BuildTimeline, Frame, GripTarget, Hand, Timeline } from '../timeline'
import { disc, incoming, jacket, outgoing, restingNodes, sleeved } from './paths'
import { cues } from './sounds'

export type Name = 'sleeve-out' | 'record-out' | 'old-record-off' | 'old-record-home' | 'record-down' | 'sleeve-home'
type Travel = { id: string; p: number }
// Include both path coordinates in the frame so an interrupt, even during
// recovery from another interrupt, needs no history or access to the scene.
interface Motion {
  source: string | null
  yaw: number
  lift: number
  take?: Travel
}
export interface RitualFrame extends Frame<Name> { motion: Motion }

function nodes({ source, yaw, lift, take }: Motion) {
  const result = restingNodes(source, yaw)
  if (source && lift > 0) outgoing(result, source, lift, yaw)
  if (take) incoming(result, take.id, take.p)
  return result
}

export function rest(id: string, yaw = 0): RitualFrame {
  return { time: 0, active: [], nodes: restingNodes(id, yaw), grips: [], motion: { source: id, yaw, lift: 0 } }
}

function rim(id: string, hand: Hand): GripTarget {
  const side = hand === 'left' ? -1 : 1
  return { node: disc(id), hand, pose: 'flat-edges', position: [side * 0.1495, 0.00105, 0],
    rotation: [0, side * Math.SQRT1_2, 0, Math.SQRT1_2] }
}

function hold(id: string): GripTarget {
  return { node: jacket(id), hand: 'left', pose: 'pinch-edge', position: [-0.155, 0.18, 0], rotation: [0.5, -0.5, -0.5, 0.5] }
}

interface Travelling { sleeved: boolean; back: boolean; fresh: boolean }
interface Step extends Beat<Name> { sample: (progress: number) => Motion; travel: Travelling }

export function buildRitual(from: Frame<Name>, goal: string): Omit<Timeline<Name>, 'at'> & { at: (time: number) => RitualFrame } {
  const steps: Step[] = []
  let cursor = (from as RitualFrame).motion
  let duration = 0
  const add = (name: Name, seconds: number, grips: GripTarget[], travel: Travelling, sample: Step['sample']) => {
    steps.push({ name, start: duration, duration: seconds, grips, travel, sample })
    duration += seconds
    cursor = sample(1)
  }

  function take(id: string, end: number, name: Name, seconds: number) {
    const start = cursor.take?.p ?? 0
    const before = cursor
    const grip = name === 'sleeve-out' || name === 'sleeve-home' ? [hold(id)]
      : name === 'record-down' || !sleeved(id) ? [rim(id, 'left'), rim(id, 'right')] : [hold(id), rim(id, 'right')]
    add(name, seconds, grip, { sleeved: sleeved(id), back: end < start, fresh: start === Math.floor(start) }, (t) => ({ ...before, take: { id, p: start + t * (end - start) } }))
  }

  function lift(end: number, seconds: number) {
    const before = cursor
    const id = before.source!
    const left = sleeved(id) ? hold(id) : rim(id, 'left')
    add(end === 1 ? 'old-record-off' : 'old-record-home', seconds, [left, rim(id, 'right')],
      { sleeved: sleeved(id), back: false, fresh: before.lift === Math.floor(before.lift) }, (t) => ({ ...before, lift: before.lift + t * (end - before.lift) }))
  }

  // Clear only occupied paths. A partly lifted disc finishes filing before
  // the front pair retreat. A cancelled choice never lands on the platter.
  if (cursor.lift > 0) {
    if (cursor.lift < 1) lift(1, (1 - cursor.lift) * 0.32)
    if (cursor.lift < 2) lift(2, (2 - cursor.lift) * 0.42)
    cursor = { source: null, yaw: 0, lift: 0, take: cursor.take }
  }
  if (cursor.take) {
    const { id, p } = cursor.take
    if (p >= 3) {
      if (p < 4 && sleeved(id)) take(id, 4, 'sleeve-home', (4 - p) * 0.36)
      cursor = { source: id, yaw: 0, lift: 0 }
    } else {
      if (p > 2) take(id, 2, 'record-down', (p - 2) * 0.42)
      if (sleeved(id)) {
        if (p > 1) take(id, 1, 'record-out', (Math.min(p, 2) - 1) * 0.24)
        if (p > 0) take(id, 0, 'sleeve-home', Math.min(p, 1) * 0.34)
      } else if (p > 0) take(id, 0, 'record-out', Math.min(p, 2) * 0.24)
      cursor = { ...cursor, take: undefined }
    }
  }

  if (cursor.source !== goal) {
    if (sleeved(goal)) take(goal, 1, 'sleeve-out', 0.68)
    take(goal, 2, 'record-out', sleeved(goal) ? 0.48 : 0.89)
    if (cursor.source) {
      lift(1, 0.62)
      lift(2, 0.87)
      cursor = { source: null, yaw: 0, lift: 0, take: cursor.take }
    }
    take(goal, 3, 'record-down', sleeved(goal) ? 0.81 : 0.92)
    if (sleeved(goal)) take(goal, 4, 'sleeve-home', 0.53)
  }

  // Re-selecting the still-seated disc must not reset its label angle.
  const endYaw = cursor.source === goal ? cursor.yaw : 0
  const scale = Math.max(1, duration / 4)
  duration /= scale
  const beats = steps.map(({ name, start, duration, grips, travel }) => ({ name, start: start / scale, duration: duration / scale, grips,
    sounds: cues(name, { ...travel, seconds: duration / scale }) }))
  function at(seconds: number): RitualFrame {
    const time = Math.max(0, Math.min(duration, seconds))
    const index = beats.findIndex((b, i) => i === beats.length - 1 || time < beats[i + 1].start)
    const beat = beats[index]
    const done = time === duration
    const progress = done ? 1 : Math.min(1, (time - beat.start) / beat.duration)
    const active = beat ? [{ name: beat.name, progress }] : []
    if (done) return { ...rest(goal, endYaw), time, active }
    const motion = steps[index].sample(progress)
    return { motion, time, active, grips: beat.grips, nodes: time === 0 ? from.nodes : nodes(motion) }
  }
  return { beats, duration, at }
}

export const buildTimeline: BuildTimeline<string, Name> = buildRitual

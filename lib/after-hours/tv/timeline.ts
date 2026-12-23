import type { Beat, Frame, GripTarget, Timeline } from '../timeline'

export type Settings = { power: boolean; channel: number; volume: number }
export const initial: Settings = { power: false, channel: 0, volume: 0.5 }
export type Control = keyof Settings
export type Knobs = Record<Control, string>
export type TvFrame = Frame<Control> & {
  target: Settings
  heat: number
  snow: number
  dial: number
  level: number
  picture: number
  // Keep independent tracks alive when a different control is touched.
  tuning: number
}
export interface TvTimeline extends Timeline<Control> {
  at: (t: number) => TvFrame
}

const clamp = (n: number) => Math.min(1, Math.max(0, n))
const mix = (a: number, b: number, t: number) => t >= 1 ? b : a + (b - a) * clamp(t)
const turn = (angle: number) => ({ rotation: [0, 0, Math.sin(angle / 2), Math.cos(angle / 2)] as [number, number, number, number] })
const nodes = (names: Knobs, heat: number, dial: number, level: number) => ({
  [names.power]: turn(-heat * 0.55),
  [names.channel]: turn(-dial * Math.PI / 6),
  [names.volume]: turn((0.5 - level) * 4.7),
})

export function cold(names: Knobs): TvFrame {
  return { time: 0, active: [], grips: [], nodes: nodes(names, 0, 0, initial.volume),
    target: initial, heat: 0, snow: 0, dial: 0, level: initial.volume, picture: 0, tuning: 0 }
}

export function tune(names: Knobs, from: TvFrame, goal: Settings): TvTimeline {
  const switching = from.target.power !== goal.power
  const changing = from.target.channel !== goal.channel
  const control = switching ? 'power' : changing ? 'channel' : 'volume'
  const grip: GripTarget = { hand: 'right', node: names[control], pose: 'turn-knob',
    position: [0, 0, 0], rotation: [0, 0, 0, 1] }
  const warm = Math.abs(+goal.power - from.heat) * (goal.power ? 1.15 : 0.46)
  const burst = !goal.power ? 0 : changing ? 0.46 : from.tuning
  const dialTime = from.dial === goal.channel ? 0 : 0.18
  const levelTime = from.level === goal.volume ? 0 : 0.12
  const duration = Math.max(warm, burst, dialTime, levelTime, 0.12)
  const beats: Beat<Control>[] = [{
    name: control, start: 0, duration: Math.min(0.18, duration), grips: [grip],
    sounds: switching ? [{ at: 0, id: 'tv-switch' }] :
      changing && goal.power && !from.tuning ? [{ at: 0, id: 'tv-static' }] : [],
  }]

  function at(t: number): TvFrame {
    const time = Math.min(duration, Math.max(0, t))
    const heat = mix(from.heat, +goal.power, warm ? time / warm : 1)
    const dial = mix(from.dial, goal.channel, dialTime ? time / dialTime : 1)
    const level = mix(from.level, goal.volume, levelTime ? time / levelTime : 1)
    const tuning = Math.max(0, burst - time)
    // Switch sources behind the peak of the noise, even after a second retune.
    const picture = (tuning > 0.36 || (!goal.power && heat > 0)) ? from.picture : goal.channel
    const snow = goal.power
      ? tuning > 0.36 ? mix(from.snow, 1, time / (burst - 0.36)) : clamp(tuning / 0.125)
      : mix(from.snow, 0, warm ? time / warm : 1)
    const active: TvFrame['active'] = time < beats[0].duration ? [{ name: control, progress: time / beats[0].duration }] : []
    return { time, target: goal, heat, snow, picture, tuning, dial, level,
      nodes: nodes(names, heat, dial, level), active, grips: active.length ? [grip] : [] }
  }
  return { beats, duration, at }
}

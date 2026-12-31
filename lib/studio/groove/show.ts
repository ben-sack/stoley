import { initial, padName } from './state'
import type { Groove } from './player'

// He builds the demo beat from nothing, one press at a time: kick, clap,
// hats, bass, then a turn of the main level. What he presses is what sounds.
export function presses() {
  const [pattern] = initial().patterns
  return [0, 2, 1, 3].flatMap(row => pattern[row].flatMap((on, step) => on ? [{ row, step }] : []))
}

export function createShow(groove: Groove) {
  let timers: number[] = [], on = false
  const listeners = new Set<() => void>()
  const tell = () => listeners.forEach(fn => fn())
  function stop() {
    if (!on) return
    on = false
    timers.forEach(clearTimeout)
    timers = []
    groove.aim(null)
    tell()
  }
  function start() {
    stop()
    on = true
    groove.change({ pattern: 0 })
    groove.change({ clear: true })
    const later = (seconds: number, fn: () => void) => timers.push(window.setTimeout(fn, seconds * 1000))
    // One press a beat, a breath between the tracks.
    const beat = Math.max(.42, 60 / groove.get().settings.values.tempo)
    // The sound has to begin inside the click that asked for it.
    if (!groove.get().playing) groove.play()
    let t = 1.3, row = 0
    for (const p of presses()) {
      if (p.row !== row) { row = p.row; t += beat }
      later(t - beat * .8, () => groove.aim(padName(p.row, p.step)))
      later(t, () => groove.change({ pad: p.row, step: p.step }))
      t += beat
    }
    const level = groove.get().settings.values.level, low = Math.round(level * .45)
    t += beat
    later(t - .6, () => groove.aim('knob_level'))
    for (let i = 0; i <= 60; i++) {
      const k = (1 - Math.cos(i / 60 * 2 * Math.PI)) / 2
      later(t + i * .05, () => groove.change({ knob: 'level', value: level + (low - level) * k }))
    }
    later(t + 3.6, stop)
    tell()
  }
  return { start, stop, on: () => on, subscribe(fn: () => void) { listeners.add(fn); return () => { listeners.delete(fn) } } }
}

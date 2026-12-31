export const tracks = ['Kick', 'Hat', 'Clap', 'Bass'] as const
export const steps = Array.from({ length: 16 }, (_, i) => i)
export const knobs = {
  tempo: [60, 180], swing: [50, 75], level: [0, 100],
  track_0: [0, 100], track_1: [0, 100], track_2: [0, 100], track_3: [0, 100],
} as const
export type Knob = keyof typeof knobs
export const channel = (row: number) => `track_${row}` as Knob
export const padName = (row: number, step: number) => `pad_${row}_${String(step).padStart(2, '0')}`

// Original demo rhythms. Keep edits when switching between the two bars.
export function initial() {
  const patterns = [
    ['x...x...x...x...', '..x..xx...x..xxx', '....x.......x...', '...x..x..x.x..x.'],
    ['x...x..xx...x...', '.xx...xx..xx..x.', '....x.....x.x...', '..xx.x....x..x.x'],
  ].map(pattern => pattern.map(row => Array.from(row, c => c === 'x')))
  return {
    patterns, pattern: 0, muted: tracks.map(() => false),
    values: { tempo: 128, swing: 54, level: 70, track_0: 92, track_1: 66, track_2: 78, track_3: 84 },
  }
}
export type Settings = ReturnType<typeof initial>
export type Edit = { pad: number; step: number } | { mute: number } |
  { knob: Knob; value: number } | { pattern: number } | { clear: true }

export function edit(state: Settings, action: Edit): Settings {
  if ('knob' in action) {
    const [min, max] = knobs[action.knob]
    const v = Math.max(min, Math.min(max, Math.round(action.value)))
    if (!Number.isFinite(v) || state.values[action.knob] === v) return state
    return { ...state, values: { ...state.values, [action.knob]: v } }
  }
  if ('pattern' in action) return state.patterns[action.pattern] ? { ...state, pattern: action.pattern } : state
  if ('clear' in action) return { ...state, patterns: state.patterns.map((p, i) => i === state.pattern ? p.map(row => row.map(() => false)) : p) }
  if ('mute' in action) return { ...state, muted: state.muted.map((v, i) => i === action.mute ? !v : v) }
  const patterns = state.patterns.slice()
  const rows = patterns[state.pattern] = patterns[state.pattern].slice()
  rows[action.pad] = rows[action.pad].map((v, i) => i === action.step ? !v : v)
  return { ...state, patterns }
}

type Timing = Pick<Settings['values'], 'tempo' | 'swing'>
// Swing is the first sixteenth's share of an eighth. The pair always
// occupies exactly half a beat, even at the ends of the knob's travel.
export function interval(step: number, { tempo, swing }: Timing) {
  return 30 / tempo * (step % 2 ? 100 - swing : swing) / 100
}

export interface Tick { step: number; time: number; hits: boolean[] }
export interface Clock {
  next: number
  time: number
  last: number | null
  timing: Timing
}

export function start(now: number, timing: Timing): Clock {
  return { next: 0, time: now + .025, last: null, timing }
}

// Keep all committed audio fixed. Scale the unqueued fraction of the
// current interval, even if the last committed hit is still in the future.
export function retime(clock: Clock, now: number, timing: Timing): Clock {
  if (clock.last === null || now >= clock.time) return { ...clock, timing }
  const pivot = Math.max(now, clock.last)
  const step = (clock.next + 15) % 16
  const remaining = (clock.time - pivot) / interval(step, clock.timing)
  return { ...clock, timing, time: pivot + remaining * interval(step, timing) }
}

export function schedule(clock: Clock, now: number, state: Settings, ahead = .085) {
  const ticks: Tick[] = []
  let { next, time, last } = clock
  const timing = clock.timing
  const bar = 240 / timing.tempo
  if (time < now - bar) time += Math.floor((now - time) / bar) * bar
  while (time < now + ahead) {
    if (time >= now) {
      const hits = state.patterns[state.pattern].map(row => row[next])
      ticks.push({ step: next, time, hits })
    }
    last = time
    time += interval(next, timing)
    next = (next + 1) % 16
  }
  return { clock: { next, time, last, timing }, ticks }
}

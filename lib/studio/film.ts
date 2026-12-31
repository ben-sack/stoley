import { sound } from './sound'

// Sound for the moving opening. Off until someone asks. It fills the page
// on the stage, then shrinks with the picture until it comes out of the
// little television, and is silent at the records. It stays wanted there:
// scrolled back up to the television it comes in again, unless something
// else is playing or it was turned off.
const URL = '/studio/open/stage.m4a', LONG = 12 * 4 * 60 / 130
type Rig = { ctx: AudioContext; gain: GainNode; tone: BiquadFilterNode; low: BiquadFilterNode }
let rig: Rig | null = null
let away = false, level = 0
let at = { pull: 0, room: 0, listen: 0 }
let report: (on: boolean) => void = () => {}

export const mixFor = ({ pull, room, listen }: typeof at) => ({
  gain: (1 - .35 * pull) * (1 - .3 * room) * Math.max(0, 1 - listen * 1.7),
  // A small speaker has neither the top nor the bottom of a club system.
  tone: 18000 * Math.pow(3600 / 18000, pull),
  low: 20 * Math.pow(130 / 20, pull),
})

// Leaves with the scroll and comes back more slowly.
function set(now: Rig, ease?: number) {
  const m = away ? { ...mixFor(at), gain: 0 } : mixFor(at), t = now.ctx.currentTime
  ease ??= m.gain > level ? .4 : .08
  level = m.gain
  now.gain.gain.setTargetAtTime(m.gain, t, ease)
  now.tone.frequency.setTargetAtTime(m.tone, t, ease)
  now.low.frequency.setTargetAtTime(m.low, t, ease)
}

// Someone else plays, or the page is past the television.
function rest() {
  if (!rig || away) return
  away = true
  set(rig)
  sound.release('film')
  report(false)
}

function back() {
  if (!rig || !away) return
  away = false
  sound.claim('film', rest)
  report(true)
  set(rig)
}

export function stop() {
  const old = rig
  if (!old) return
  rig = null
  away = false
  level = 0
  sound.release('film')
  report(false)
  old.gain.gain.cancelScheduledValues(old.ctx.currentTime)
  old.gain.gain.setTargetAtTime(0, old.ctx.currentTime, .03)
  setTimeout(() => void old.ctx.close().catch(() => {}), 160)
}

// Call from a click: the context has to start inside the gesture.
export async function start(onChange: (on: boolean) => void) {
  if (rig) return back()
  const ctx = new AudioContext()
  const low = new BiquadFilterNode(ctx, { type: 'highpass', frequency: 20 })
  const tone = new BiquadFilterNode(ctx, { type: 'lowpass', frequency: 18000 })
  const gain = new GainNode(ctx, { gain: 0 })
  low.connect(tone).connect(gain).connect(ctx.destination)
  const mine = rig = { ctx, gain, tone, low }
  report = onChange
  sound.claim('film', rest)
  onChange(true)
  try {
    const res = await fetch(URL)
    if (!res.ok) throw new Error('No sound')
    const buffer = await ctx.decodeAudioData(await res.arrayBuffer())
    if (rig !== mine) return
    const src = new AudioBufferSourceNode(ctx, { buffer, loop: true, loopStart: .1, loopEnd: .1 + LONG })
    src.connect(low)
    src.start(0, .1)
    set(mine, .15)
  } catch { if (rig === mine) stop() }
}

export function follow(next: typeof at) {
  at = next
  if (!rig) return
  if (next.listen > .6) return rest()
  if (away && sound.current() === null) back()
  else set(rig)
}

import type { Track } from '@/art/studio/seat/seat.mjs'
import { claim, current, release, subscribe } from './sound'

export const range = [36, 84] as const
// One hand's worth each: the root low, the rest around middle C.
export const chords = [
  { name: 'Am9', notes: [45, 60, 64, 71] },
  { name: 'Fmaj9', notes: [41, 60, 64, 67] },
  { name: 'C6/9', notes: [48, 57, 62, 64] },
  { name: 'Em7', notes: [40, 59, 62, 67] },
]
// The usual row for playing on a computer: A is C. Left hand A to G, right
// hand H to ;, as his lie on the piano.
export const row = 'awsedftgyhujkolp;'
export const noteFor = (key: string, octave = 0) => {
  const i = row.indexOf(key.toLowerCase())
  return key.length !== 1 || i < 0 ? undefined : 60 + 12 * octave + i
}

// A soft electric piano: a sine whose bell-like partial fades quickly.
export function piano(ctx: BaseAudioContext) {
  const out = ctx.createGain(), warm = ctx.createBiquadFilter(), limit = ctx.createDynamicsCompressor()
  out.gain.value = .8
  warm.type = 'lowpass'
  warm.frequency.value = 4200
  limit.threshold.value = -12
  limit.ratio.value = 8
  limit.attack.value = .002
  out.connect(warm).connect(limit).connect(ctx.destination)
  return {
    fade(share: number) { out.gain.setTargetAtTime(.8 * share, ctx.currentTime, .18) },
    on(note: number, force = .8, at = ctx.currentTime) {
      const hz = 440 * 2 ** ((note - 69) / 12)
      const length = Math.min(5, 3.2 * (220 / hz) ** .35)
      const loud = .34 * force * Math.min(1, (400 / hz) ** .25)
      const body = ctx.createGain(), hand = ctx.createGain()
      const tone = ctx.createOscillator(), warmth = ctx.createOscillator(), bell = ctx.createOscillator()
      const depth = ctx.createGain(), strike = ctx.createGain()
      tone.frequency.value = warmth.frequency.value = hz
      warmth.detune.value = 3
      bell.frequency.value = hz * (hz < 700 ? 7 : 3)
      depth.gain.setValueAtTime(hz * 1.15 * force, at)
      depth.gain.exponentialRampToValueAtTime(hz * .12, at + length * .4)
      strike.gain.setValueAtTime(hz * .9 * force, at)
      strike.gain.exponentialRampToValueAtTime(1, at + .16)
      warmth.connect(depth).connect(tone.frequency)
      bell.connect(strike).connect(tone.frequency)
      body.gain.setValueAtTime(0, at)
      body.gain.linearRampToValueAtTime(loud, at + .004)
      body.gain.setTargetAtTime(loud * .42, at + .01, .22)
      body.gain.setTargetAtTime(0, at + .5, length / 3)
      tone.connect(body).connect(hand).connect(out)
      const parts = [tone, warmth, bell]
      parts.forEach(o => { o.start(at); o.stop(at + length * 1.6) })
      tone.onended = () => [...parts, depth, strike, body, hand].forEach(n => n.disconnect())
      return (when = ctx.currentTime) => {
        hand.gain.setTargetAtTime(0, when, .07)
        parts.forEach(o => o.stop(Math.max(at, when) + .5))
      }
    },
  }
}

type Listener = (note: number, down: boolean, by?: string) => void

// A piece as art/studio/seat/perform.mjs writes it: notes as start, length,
// key and force in seconds, and the hands' way through it.
export type Piece = Track & { length: number; tempo: number; notes: [number, number, number, number][] }
export async function piece(url: string): Promise<Piece> {
  const r = await fetch(url)
  if (!r.ok) throw new Error('piece ' + r.status)
  const data = await r.json()
  // Written as the change from frame to frame, one row for each number.
  const unpack = (rows: number[][]) => {
    const out = new Float32Array(data.frames * rows.length)
    rows.forEach((row, j) => row.reduce((sum, d, i) => {
      out[i * rows.length + j] = (sum + d) / (j < 3 ? 1e5 : 100)
      return sum + d
    }, 0))
    return out
  }
  return { ...data, left: unpack(data.left), right: unpack(data.right) }
}

// Keys are held by whoever pressed them: a finger, a letter or a chord.
export function createKeys() {
  let ctx: AudioContext | undefined, sound: ReturnType<typeof piano> | undefined, heard = 1
  const held = new Map<number, { by: Set<string>; off?: () => void }>()
  const listeners = new Set<Listener>()
  const tell = (note: number, down: boolean, by?: string) => listeners.forEach(fn => fn(note, down, by))
  // Opening the sound device takes the browser a moment, so it happens as
  // he sits down at the keys, silent until the first one is pressed.
  function ready(allowed = false) {
    if (ctx && allowed) void ctx.resume()
    if (ctx || typeof AudioContext === 'undefined') return
    try {
      ctx = new AudioContext({ latencyHint: 'interactive' })
      sound = piano(ctx)
      if (heard < 1) sound.fade(heard)
      void ctx.suspend()
    } catch { ctx = undefined }
  }
  function lift(note: number, by?: string) {
    const key = held.get(note)
    if (!key || by && !key.by.delete(by) || by && key.by.size) return
    key.off?.()
    held.delete(note)
    tell(note, false)
  }
  // He plays: the sound's own clock leads, the hands follow it.
  let show: { piece: Piece; at: number; next: number; timer: number; off: Set<(when?: number) => void> } | undefined
  const watchers = new Set<() => void>()
  function rest() {
    if (!show) return
    clearInterval(show.timer)
    show.off.forEach(off => off())
    show = undefined
    watchers.forEach(fn => fn())
  }
  function perform(p: Piece, lead = .9) {
    stop()
    ready()
    if (!ctx || !sound) return
    if (current() !== 'groove') claim('keys', stop)
    void ctx.resume()
    const s = show = { piece: p, at: ctx.currentTime + lead, next: 0, timer: 0, off: new Set() }
    const pump = () => {
      for (;;) {
        const [start, length, note, force] = p.notes[s.next % p.notes.length]
        const at = s.at + Math.floor(s.next / p.notes.length) * p.length + start
        if (at > ctx!.currentTime + .15) return
        s.next++
        if (at < ctx!.currentTime - .05) continue
        const off = sound!.on(note, force, at), end = at + length
        s.off.add(off)
        setTimeout(() => { if (s.off.delete(off)) off(Math.max(end, ctx?.currentTime ?? 0)) }, (end - ctx!.currentTime - .03) * 1000)
      }
    }
    pump()
    s.timer = window.setInterval(pump, 40)
    watchers.forEach(fn => fn())
  }
  function stop() {
    rest()
    Array.from(held.keys()).forEach(note => lift(note))
    void ctx?.suspend()
    release('keys')
  }
  return {
    ready, stop, lift, perform, rest,
    fade(share: number) {
      if (share === heard) return
      heard = share
      sound?.fade(share)
    },
    /** The piece he plays and where in it what one hears now is, in seconds. */
    get playing() { return show && ctx ? { piece: show.piece, at: ctx.currentTime - (ctx.outputLatency || 0) - show.at } : null },
    performing: () => Boolean(show),
    watch(fn: () => void) { watchers.add(fn); return () => { watchers.delete(fn) } },
    press(note: number, by: string, force?: number) {
      if (note < range[0] || note > range[1]) return
      const key = held.get(note)
      if (key) { key.by.add(by); return }
      rest() // Whoever touches the keys has them.
      ready()
      // Playing along with the beat is the point. Anything else makes way.
      if (current() !== 'groove') claim('keys', stop)
      void ctx?.resume()
      held.set(note, { by: new Set([by]), off: sound?.on(note, force) })
      tell(note, true, by)
    },
    down: () => Array.from(held.keys()),
    subscribe(fn: Listener) { listeners.add(fn); return () => { listeners.delete(fn) } },
    mount() {
      const hide = () => { if (document.hidden) stop() }
      const others = subscribe(name => { if (name && name !== 'keys' && name !== 'groove') stop() })
      addEventListener('pagehide', stop)
      addEventListener('blur', stop)
      document.addEventListener('visibilitychange', hide)
      return () => {
        others()
        removeEventListener('pagehide', stop)
        removeEventListener('blur', stop)
        document.removeEventListener('visibilitychange', hide)
        stop()
        void ctx?.close()
        ctx = sound = undefined
      }
    },
  }
}
export type Keys = ReturnType<typeof createKeys>

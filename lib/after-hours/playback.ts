import { getItem, DEFAULT_ID } from './content'

/**
 * selected -> loading -> ready -> playing <-> paused
 * `unavailable`: no approved audio exists for the item. `error`: the file failed to load or play.
 * One <audio> element is the only sound source, and `playing` is only ever set by its own events.
 */
export type Status = 'loading' | 'ready' | 'playing' | 'paused' | 'unavailable' | 'error'
export interface PlaybackState { id: string; status: Status; muted: boolean; error: string | null }

export class Playback {
  private state: PlaybackState = { id: DEFAULT_ID, status: 'ready', muted: false, error: null }
  private listeners = new Set<() => void>()
  private audio: HTMLAudioElement | null = null
  private ctx: AudioContext | null = null
  private gain: GainNode | null = null
  private analyser: AnalyserNode | null = null
  private buf: Float32Array<ArrayBuffer> | null = null
  private off: (() => void) | null = null
  private token = 0
  private room = 1

  subscribe = (fn: () => void) => { this.listeners.add(fn); return () => { this.listeners.delete(fn) } }
  get = () => this.state
  private set(p: Partial<PlaybackState>) { this.state = { ...this.state, ...p }; this.listeners.forEach((l) => l()) }

  /** Selecting never starts sound. */
  select = (id: string) => {
    if (id === this.state.id) return
    const item = getItem(id)
    if (!item) return
    this.release()
    this.set({ id, status: item.media ? 'ready' : 'unavailable', error: null })
  }

  /** Must be called from a user gesture. */
  play = async () => {
    const item = getItem(this.state.id)
    if (!item?.media) return
    if (this.state.status === 'playing' || this.state.status === 'loading') return
    if (this.state.status === 'error') this.release()
    const token = this.audio ? this.token : this.open(item.media.src)
    if (this.state.status !== 'paused') this.set({ status: 'loading', error: null })
    try {
      if (this.ctx?.state === 'suspended') await this.ctx.resume()
      if (token !== this.token) return
      await this.audio!.play()
    } catch (e) {
      if (token !== this.token || (e as Error).name === 'AbortError') return
      this.fail()
    }
  }

  pause = () => { this.audio?.pause() }
  toggle = () => (this.state.status === 'playing' ? this.pause() : void this.play())

  setMuted = (muted: boolean) => { if (this.audio) this.audio.muted = muted; this.set({ muted }) }

  /** Gentle distance change only. The stereo signal itself is untouched. */
  setRoom = (g: number) => {
    this.room = g
    if (this.gain && this.ctx) this.gain.gain.setTargetAtTime(g, this.ctx.currentTime, 0.35)
  }

  /** 0..1 RMS level for the meters. */
  level = () => {
    if (!this.analyser || !this.buf || this.state.status !== 'playing') return 0
    this.analyser.getFloatTimeDomainData(this.buf)
    let s = 0
    for (let i = 0; i < this.buf.length; i++) s += this.buf[i] * this.buf[i]
    return Math.min(1, Math.sqrt(s / this.buf.length) * 3)
  }

  progress = () => (this.audio && this.audio.duration ? this.audio.currentTime / this.audio.duration : 0)

  private open(src: string) {
    const token = ++this.token
    const a = new Audio()
    a.loop = true; a.preload = 'auto'; a.muted = this.state.muted; a.src = src
    const on = (type: string, fn: () => void) => {
      const h = () => { if (token === this.token) fn() }
      a.addEventListener(type, h)
      return () => a.removeEventListener(type, h)
    }
    const offs = [
      on('playing', () => this.set({ status: 'playing', error: null })),
      on('waiting', () => this.set({ status: 'loading' })),
      on('pause', () => { if (!a.error) this.set({ status: 'paused' }) }),
      on('error', () => this.fail()),
    ]
    this.audio = a
    if (!this.ctx) {
      const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
      if (AC) {
        this.ctx = new AC()
        this.gain = this.ctx.createGain(); this.gain.gain.value = this.room
        this.analyser = this.ctx.createAnalyser(); this.analyser.fftSize = 1024
        this.buf = new Float32Array(1024)
        this.gain.connect(this.analyser); this.analyser.connect(this.ctx.destination)
      }
    }
    const node = this.ctx && this.gain ? this.ctx.createMediaElementSource(a) : null
    node?.connect(this.gain!)
    this.off = () => { offs.forEach((f) => f()); a.pause(); node?.disconnect(); a.removeAttribute('src'); a.load() }
    return token
  }

  private fail() {
    this.release()
    this.set({ status: 'error', error: 'This audio could not be played. Check your connection and try again.' })
  }

  private release() { this.token++; this.off?.(); this.off = null; this.audio = null }

  dispose = () => {
    this.release()
    void this.ctx?.close(); this.ctx = null; this.gain = null; this.analyser = null
    if (this.state.status !== 'unavailable') this.set({ status: 'ready', error: null })
  }
}

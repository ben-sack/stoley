import type { Effects, SoundOwner, SoundState, TvSound } from './sound'
import { getItem, DEFAULT_ID } from './content'
import { limiter } from './limiter'

/**
 * selected -> loading -> ready -> playing <-> paused
 * `unavailable`: no approved audio exists for the item. `error`: the file failed to load or play.
 * The record UI keeps its own state. The shared programme follows the active element.
 */
export type Status = 'loading' | 'ready' | 'playing' | 'paused' | 'unavailable' | 'error'
export interface PlaybackState { id: string; status: Status; muted: boolean; error: string | null }

export class Playback {
  private state: PlaybackState = { id: DEFAULT_ID, status: 'ready', muted: false, error: null }
  private programme: SoundState = { ...this.state, programme: null, effectsMuted: false }
  private intent = 0
  private volume = 0.5
  private video: HTMLVideoElement | null = null
  private videoGain: GainNode | null = null
  private detachTV?: () => void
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
  private publish(p: Partial<SoundState>) {
    this.programme = { ...this.programme, ...p }
    this.listeners.forEach(fn => fn())
  }
  private set(p: Partial<PlaybackState>) {
    if (p.status && p.status !== 'loading') this.stopRunIn()
    this.state = { ...this.state, ...p }
    this.publish(this.programme.programme === 'tv' ? { muted: this.state.muted, id: this.state.id } : p)
  }

  private fxGain: GainNode | null = null
  private buffers = new Map<string, AudioBuffer>()
  private voices = new Map<AudioBufferSourceNode, GainNode>()

  private unlock = () => {
    try {
      this.ensureGraph()
      if (this.ctx?.state === 'suspended') void this.ctx.resume().catch(() => {})
    } catch { /* A silent picture still works. */ }
  }

  private loadEffects(ctx: AudioContext, out: AudioNode) {
    const bus = ctx.createGain()
    this.fxGain = bus
    bus.gain.value = this.programme.effectsMuted ? 0 : 0.8
    bus.connect(out)
    const ids = [
      'tv-switch', 'tv-static', 'needle-drop', 'run-in', 'sleeve-out', 'sleeve-in',
      'record-lift', 'record-land', 'cue-strike', 'ball-roll', 'pocket-drop',
      'ball-contact-1', 'ball-contact-2', 'ball-contact-3', 'cushion-1', 'cushion-2', 'cushion-3',
    ]
    for (const id of ids) {
      void this.file(id).then(async bytes => {
        if (!bytes || this.ctx !== ctx) return
        const buffer = await ctx.decodeAudioData(bytes.slice(0)) // decoding empties what it is given
        if (this.ctx === ctx) this.buffers.set(id, buffer)
      }).catch(() => {}) // Late or missing buffers simply miss their beat.
    }
  }

  private files = new Map<string, Promise<ArrayBuffer | null>>()
  private file(id: string) {
    let file = this.files.get(id)
    if (!file) {
      file = fetch(`/after-hours/audio/sfx/${id}.m4a`).then(r => r.ok ? r.arrayBuffer() : null).catch(() => null)
      this.files.set(id, file)
      void file.then(bytes => { if (!bytes) this.files.delete(id) }) // ask again next time
    }
    return file
  }

  private crackle?: AudioBufferSourceNode
  private fadeOut(source: AudioBufferSourceNode) {
    const gain = this.voices.get(source)
    if (!gain || !this.ctx) return
    const now = this.ctx.currentTime
    gain.gain.setTargetAtTime(0, now, 0.002)
    source.stop(now + 0.014)
  }

  private stopRunIn() {
    if (this.crackle) this.fadeOut(this.crackle)
    this.crackle = undefined
  }

  private effects: Effects = {
    prepare: ids => ids.forEach(id => void this.file(id)),
    setMuted: muted => {
      if (this.fxGain && this.ctx) {
        this.fxGain.gain.setTargetAtTime(muted ? 0 : 0.8, this.ctx.currentTime, 0.003)
        if (muted) this.voices.forEach((_, source) => this.fadeOut(source))
      }
      this.publish({ effectsMuted: muted })
    },
    play: (id, { gain = 1, rate = 1, pan = 0 } = {}) => {
      const ctx = this.ctx, buffer = this.buffers.get(id)
      if (!ctx || ctx.state !== 'running' || !this.fxGain || !buffer || this.programme.effectsMuted) return
      // Six coherent copies of the loudest effect still leave headroom.
      if (this.voices.size >= 6 || gain <= 0) return
      if (id === 'run-in' && (this.crackle || this.state.status !== 'loading')) return
      try {
        const source = ctx.createBufferSource()
        source.buffer = buffer
        source.playbackRate.value = Math.max(0.75, Math.min(1.25, rate))
        const level = ctx.createGain()
        level.gain.value = Math.min(1, gain)
        const stereo = ctx.createStereoPanner()
        stereo.pan.value = Math.max(-1, Math.min(1, pan))
        source.connect(level).connect(stereo).connect(this.fxGain)
        source.onended = () => {
          this.voices.delete(source)
          if (this.crackle === source) this.crackle = undefined
          source.disconnect()
          level.disconnect()
          stereo.disconnect()
        }
        source.start()
        this.voices.set(source, level)
        if (id === 'run-in') this.crackle = source
      } catch { /* Optional audio must never interrupt an interaction. */ }
    },
  }

  soundOwner(): SoundOwner {
    return { unlock: this.unlock, get: () => this.programme, subscribe: this.subscribe, tv: this.tv, effects: this.effects }
  }

  private tv: TvSound = {
    attach: el => {
      this.detachTV?.()
      el.muted = true
      this.video = el
      const listen = (name: string, fn: () => void) => {
        const listener = () => {
          if (this.video === el && this.programme.programme === 'tv') fn()
        }
        el.addEventListener(name, listener)
        return () => el.removeEventListener(name, listener)
      }
      const off = [
        listen('playing', () => { if (!el.paused) this.publish({ status: 'playing', error: null }) }),
        listen('waiting', () => { if (!el.paused) this.publish({ status: 'loading' }) }),
        listen('pause', () => { if (el.paused && !el.error) this.publish({ status: 'paused' }) }),
        listen('ended', () => this.publish({ status: 'paused' })),
        listen('error', () => this.publish({ status: 'error', error: 'Video unavailable.' })),
      ]
      let source: MediaElementAudioSourceNode | undefined
      this.routeTV = () => {
        if (!this.ctx || !this.gain || source) return
        source = this.ctx.createMediaElementSource(el)
        this.videoGain = this.ctx.createGain()
        this.videoGain.gain.value = this.volume
        source.connect(this.videoGain)
        this.videoGain.connect(this.gain)
      }
      const detach = () => {
        if (this.detachTV !== detach) return
        this.tv.pause()
        off.forEach(fn => fn())
        source?.disconnect()
        this.videoGain?.disconnect()
        this.videoGain = this.video = null
        this.routeTV = this.detachTV = undefined
        if (this.programme.programme === 'tv') this.publish({ ...this.state, programme: null })
      }
      this.detachTV = detach
      return detach
    },
    setVolume: v => {
      this.volume = Math.max(0, Math.min(1, v))
      if (this.videoGain) this.videoGain.gain.value = this.volume
      else if (this.video) this.video.volume = this.volume
    },
    pause: () => {
      if (this.programme.programme === 'tv') {
        ++this.intent
        this.video?.pause()
        if (this.video) this.video.muted = true
        this.publish({ status: 'paused' })
      }
    },
    play: async () => {
      const video = this.video
      if (!video) return false
      this.pause()
      const intent = ++this.intent
      this.publish({ programme: 'tv', status: 'loading', error: null })
      try {
        this.ensureGraph()
        this.routeTV?.()
        video.volume = this.videoGain ? 1 : this.volume
        video.muted = this.state.muted
        const ready = this.ctx?.state === 'suspended' ? this.ctx.resume() : undefined
        await Promise.all([ready, video.play()])
        return intent === this.intent && !video.paused
      } catch {
        if (intent === this.intent) {
          video.pause()
          video.muted = true
          this.publish({ status: 'error', error: 'Video unavailable.' })
        }
        return false
      }
    },
  }
  private routeTV?: () => void

  /** Selecting never starts sound. */
  select = (id: string) => {
    if (id === this.state.id) return
    const item = getItem(id)
    if (!item) return
    this.release()
    this.set({ id, status: item.media ? 'ready' : 'unavailable', error: null })
  }

  /** Set at the turntable while walking about: settles when the needle is on the record. The music starts after it, and only if Play still counts. */
  beforeSound: (() => Promise<void>) | null = null

  /** Must be called from a user gesture. */
  play = async () => {
    const item = getItem(this.state.id)
    if (!item?.media) return
    if (this.state.status === 'playing' || this.state.status === 'loading') return
    if (this.state.status === 'error') this.release()
    this.tv.pause()
    const intent = ++this.intent
    this.publish({ ...this.state, programme: 'record' })
    const token = this.audio ? this.token : this.open(item.media.src)
    if (this.state.status !== 'paused') this.set({ status: 'loading', error: null })
    const needle = this.beforeSound?.()
    if (needle && this.audio && !this.audio.readyState) this.audio.load() // inside the press: Safari then lets it start a moment later
    try {
      if (this.ctx?.state === 'suspended') await this.ctx.resume()
      if (intent !== this.intent || token !== this.token) return
      if (needle) { await needle; if (intent !== this.intent || token !== this.token) return }
      this.effects.play('run-in', { gain: 0.75 }) // only heard while the record is loading; fades when the music starts
      await this.audio!.play()
    } catch (e) {
      if (intent !== this.intent || token !== this.token || (e as Error).name === 'AbortError') return
      this.fail()
    }
  }

  pause = () => {
    if (this.programme.programme === 'record') {
      ++this.intent
      this.audio?.pause()
      if (this.state.status === 'loading' || this.state.status === 'playing') this.set({ status: 'paused' })
    }
  }
  toggle = () => (this.state.status === 'playing' ? this.pause() : void this.play())

  setMuted = (muted: boolean) => { if (this.audio) this.audio.muted = muted
    if (this.video && this.programme.programme === 'tv' && !this.video.paused) this.video.muted = muted
    this.set({ muted }) }

  /** Gentle distance change only. The stereo signal itself is untouched. */
  setRoom = (g: number) => {
    this.room = g
    if (this.gain && this.ctx) this.gain.gain.setTargetAtTime(g, this.ctx.currentTime, 0.35)
  }

  /** 0..1 RMS level for the meters. */
  level = () => {
    if (!this.analyser || !this.buf || this.programme.status !== 'playing') return 0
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
      on('playing', () => { if (!a.paused) this.set({ status: 'playing', error: null }) }),
      on('waiting', () => { if (!a.paused) this.set({ status: 'loading' }) }),
      on('pause', () => { if (a.paused && !a.error) this.set({ status: 'paused' }) }),
      on('error', () => this.fail()),
    ]
    this.audio = a
    this.ensureGraph()
    const node = this.ctx && this.gain ? this.ctx.createMediaElementSource(a) : null
    node?.connect(this.gain!)
    this.off = () => { offs.forEach((f) => f()); a.pause(); node?.disconnect(); a.removeAttribute('src'); a.load() }
    return token
  }

  private ensureGraph() {
    if (!this.ctx) {
      const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
      if (AC) {
        this.ctx = new AC()
        this.gain = this.ctx.createGain(); this.gain.gain.value = this.room
        this.analyser = this.ctx.createAnalyser(); this.analyser.fftSize = 1024
        this.buf = new Float32Array(1024)
        const out = limiter(this.ctx); out.output.connect(this.ctx.destination)
        this.gain.connect(this.analyser); this.analyser.connect(out.input)
        try { this.loadEffects(this.ctx, out.input) } catch { /* Programme remains available. */ }
      }
    }
  }

  private fail() {
    this.release()
    this.set({ status: 'error', error: 'This audio could not be played. Check your connection and try again.' })
  }

  private release() { this.token++; this.off?.(); this.off = null; this.audio = null }

  dispose = () => {
    this.detachTV?.()
    this.stopRunIn()
    this.fxGain?.disconnect()
    this.fxGain = null
    this.voices.clear()
    this.buffers.clear()
    this.release()
    void this.ctx?.close(); this.ctx = null; this.gain = null; this.analyser = null
    if (this.state.status !== 'unavailable') this.set({ status: 'ready', error: null })
  }
}

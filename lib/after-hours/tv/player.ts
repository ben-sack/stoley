import type { SoundOwner } from '../sound'
import type { TimelinePlayer } from '../timeline'
import { channels } from './channels'
import type { ClipState, Station } from './clip'
import { cold, initial, tune, type Control, type Knobs, type Settings, type TvTimeline } from './timeline'

type Status = 'idle' | 'playing' | 'held'

/** Shared by the room and the simple view. Only the room needs to supply frame deltas. */
export class Television implements TimelinePlayer<Settings, Control> {
  private listeners = new Set<() => void>()
  private track: TvTimeline | null = null
  private status: Status = 'idle'
  private goal = initial
  private frame
  private start = 0
  private detach?: () => void
  private elapsed = 0
  private reduced = false
  private view?: { simple: boolean }
  private element: HTMLVideoElement | null = null
  private clipState: ClipState = 'none'
  /** Somebody can see the screen. Only silent clips care. */
  private seen = true
  /** The visitor stopped the silent clip, so coming back must not start it again. */
  private stopped = false

  constructor(
    readonly names: Knobs,
    readonly sound: SoundOwner,
    readonly stations: readonly Station[] = channels,
    private createVideo = () => document.createElement('video'),
  ) { this.frame = cold(names) }

  get video() { return this.element }
  clip = () => this.clipState
  get seconds() { return this.reduced ? 0 : this.elapsed }
  get = () => ({ status: this.status, goal: this.goal, frame: this.frame })
  // React reads only settings, whose identity stays stable across animated frames.
  settings = () => this.goal
  subscribe = (fn: () => void) => { this.listeners.add(fn); return () => { this.listeners.delete(fn) } }
  private notify() { this.listeners.forEach(fn => fn()) }

  private release() {
    if (!this.element) return
    if (this.detach) {
      this.sound.tv.pause()
      this.detach()
      this.detach = undefined
    } else this.element.pause()
    this.element.removeAttribute('src')
    this.element.load()
    this.element = null
  }

  private select() {
    this.release()
    this.clipState = 'none'
    const station = this.stations[this.goal.channel]
    if (!this.goal.power || station.kind !== 'clip') return
    if (station.silent) return this.openSilent(station)
    const el = this.createVideo()
    el.muted = true
    el.playsInline = true
    el.preload = 'auto'
    this.element = el
    this.detach = this.sound.tv.attach(el)
    this.sound.tv.setVolume(this.goal.volume)
    el.src = station.src
  }

  /** A silent clip never touches the sound owner, so whatever record is on goes on playing. */
  private openSilent(station: { src: string; poster?: string }) {
    if (!this.seen) { this.clipState = 'idle'; return }
    const el = this.createVideo()
    el.muted = true
    el.loop = true
    el.playsInline = true
    const hold = this.reduced || this.stopped // the visitor's pause outlives a change of view, though the element does not
    el.preload = hold ? 'none' : 'auto'
    if (station.poster) el.poster = station.poster
    const on = (name: string, state: () => ClipState | null) => el.addEventListener(name, () => {
      const next = this.element === el ? state() : null
      if (next) this.setClip(next)
    })
    on('playing', () => 'playing')
    on('pause', () => this.clipState === 'playing' ? 'paused' : null)
    on('error', () => 'unavailable')
    this.element = el
    this.clipState = hold ? 'waiting' : 'loading'
    el.src = station.src
    if (!hold) void this.startSilent()
  }
  private setClip(state: ClipState) {
    if (state === this.clipState || this.clipState === 'unavailable') return
    this.clipState = state
    this.notify()
  }
  private async startSilent() {
    const el = this.element!
    this.stopped = false
    try {
      await el.play()
      return this.element === el && !el.paused
    } catch (e) {
      // Interrupted by our own pause or by another channel: not a refusal. A missing file is not one either.
      const { name } = e as Error
      if (this.element === el && name !== 'AbortError') this.setClip(el.error || name === 'NotSupportedError' ? 'unavailable' : 'waiting')
      return false
    }
  }

  /** Only called from the Play button. No implicit retries after a pause or a refusal. */
  playClip = () => !this.element ? Promise.resolve(false) : this.detach ? this.sound.tv.play() : this.startSilent()
  /** From the Pause button. */
  pauseClip = () => {
    if (this.detach) return this.sound.tv.pause()
    this.stopped = true
    this.element?.pause()
  }
  /** False while the screen cannot be seen: another view, a hidden tab, scrolled away. A silent clip rests until then. Clips with sound are the
   *  sound owner's business and go on. */
  setSeen = (seen: boolean) => {
    if (seen === this.seen) return
    this.seen = seen
    if (this.clipState === 'none' || this.clipState === 'unavailable') return
    if (!seen) this.element?.pause()
    else if (!this.element) { this.select(); this.notify() }
    else if (this.element.paused && !this.stopped && !this.reduced && this.clipState !== 'waiting') void this.startSilent()
  }

  private change(next: Settings, gesture: boolean) {
    const previous = this.goal
    const sourceChanged = next.power !== previous.power || next.channel !== previous.channel
    if (!sourceChanged && next.volume === previous.volume) return
    this.goal = next
    this.track = tune(this.names, this.frame, next)
    this.start = this.elapsed
    this.status = 'playing'
    this.frame = this.track.at(0)
    if (sourceChanged) { this.stopped = false; this.select() }
    if (next.volume !== previous.volume) this.sound.tv.setVolume(next.volume)
    if (gesture) {
      for (const beat of this.track.beats) {
        beat.sounds?.forEach(sound => this.sound.effects.play(sound.id))
      }
    }
    if (this.reduced || this.view?.simple) this.skip()
    else this.notify()
  }

  toggle = () => {
    if (!this.goal.power) this.sound.unlock() // switching it on is asking for sound
    this.change({ ...this.goal, power: !this.goal.power }, true)
  }
  step = (direction: 1 | -1) => {
    const n = this.stations.length
    this.change({ ...this.goal, channel: (this.goal.channel + n + direction) % n }, true)
  }
  volume = (v: number) => this.change({ ...this.goal, volume: Math.max(0, Math.min(1, v)) }, true)
  interrupt = (goal: Settings) => this.change(goal, false)
  play = this.interrupt

  advance(dt: number) {
    if (this.status === 'held' || this.reduced || this.view?.simple || !this.goal.power && this.status === 'idle') return
    this.elapsed += dt
    if (this.status !== 'playing' || !this.track) return
    this.frame = this.track.at(this.frame.time + dt)
    if (this.frame.time === this.track.duration) this.status = 'idle'
    this.notify()
  }

  seek = (time: number) => {
    if (!this.track || this.reduced) return
    this.frame = this.track.at(time)
    this.elapsed = this.start + this.frame.time
    this.status = 'held'
    this.notify()
  }
  skip = () => {
    if (!this.track) return
    this.frame = this.track.at(this.track.duration)
    this.status = 'idle'
    this.notify()
  }
  resume = () => {
    if (this.status !== 'held') return
    this.status = 'playing'
    this.notify()
  }
  setReduced = (value: boolean) => {
    const changed = value !== this.reduced
    this.reduced = value
    if (!value) return
    this.skip()
    if (!changed || !this.element || this.detach) return
    this.element.pause()
    if (this.clipState === 'loading') this.setClip('waiting') // it never ran, so no pause event comes: offer Play
  }
  /** A Canvas may unmount after its replacement has mounted in the DOM. Only
   * the active view may release the shared video. A new view never resumes it. */
  mount(simple: boolean) {
    const view = { simple }
    this.view = view
    this.skip()
    this.select()
    return () => {
      if (this.view !== view) return
      this.view = undefined
      this.skip()
      this.release()
    }
  }

  dispose = () => {
    this.view = undefined
    this.release()
    this.listeners.clear()
    this.track = null
    this.clipState = 'none'
    this.goal = initial
    this.status = 'idle'
    this.frame = cold(this.names)
    this.start = this.elapsed = 0
  }
}

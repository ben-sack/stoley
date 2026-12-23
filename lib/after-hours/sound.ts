import type { PlaybackState } from './playback'

// Types only. The rules are in docs/after-hours/contracts.md, "Sound". Playback.soundOwner() in playback.ts implements SoundOwner.

/** Long-form sound. Only one plays at a time. */
export type Programme = 'record' | 'tv'

export interface TvSound {
  /** Hands over the TV's <video>. The owner routes its sound. The element's own volume, muted and play() are the owner's from then on. */
  attach: (el: HTMLVideoElement) => () => void
  /** From a user gesture. Pauses the record first. Resolves to false if the browser refused. */
  play: () => Promise<boolean>
  pause: () => void
  /** The TV's own volume knob, 0..1. */
  setVolume: (v: number) => void
}

export interface EffectOptions { gain?: number; /** -1 left to 1 right */ pan?: number; /** playback rate, for variation */ rate?: number }

export interface Effects {
  /** Fire and forget. Does nothing if effects are muted, sound has not been unlocked, or the file is missing. Never throws. */
  play: (id: string, o?: EffectOptions) => void
  /** Fetches files early, so that an effect can follow at once on the press that unlocks sound. Makes no sound and no AudioContext. */
  prepare: (ids: readonly string[]) => void
  /** Separate from the music's mute, in both directions. */
  setMuted: (muted: boolean) => void
}

export interface SoundState extends PlaybackState { programme: Programme | null; effectsMuted: boolean }
export interface SoundOwner {
  /** Call from the visitor's own gesture when it asks for sound: switching the television on, or Shoot. Never on a view change, a seek, aiming
   *  or a switch-off. Play does this by itself. It starts no record and no clip. */
  unlock: () => void
  tv: TvSound; effects: Effects; get: () => SoundState; subscribe: (fn: () => void) => () => void
}

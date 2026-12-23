import type { Channel } from './channels'

/** A real clip. channels.ts lists them. */
export interface TvClip {
  title: string
  src: string
  /** Who approved it. */
  clearance: string
  /** Local image for the screen until the first frame, and if the file fails. */
  poster?: string
  /** No sound of its own: the record keeps playing, and it starts by itself. */
  silent?: true
}
export type Station = Exclude<Channel, { kind: 'clip' }> | ({ kind: 'clip' } & TvClip)

/**
 * Where a silent clip stands. `none`: another channel, a clip with sound, or the set is off. `idle`: chosen, but nobody is looking, so nothing is
 * loaded. `waiting`: the poster is up and Play is offered, because the browser refused to start it, the visitor asked for less motion, or paused it before
 * changing the view.
 */
export type ClipState = 'none' | 'idle' | 'loading' | 'playing' | 'paused' | 'waiting' | 'unavailable'

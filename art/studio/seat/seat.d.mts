// Types for seat.mjs.
import type { Object3D } from 'three'
import type { HandData, HandPose } from '../../after-hours/hands/pov/change.mjs'
export type Side = 'left' | 'right'
/** Room axes, metres. `travel`: how far the control goes down. The last three are a key's: where its axis is, its length, and whether it is black. */
export interface Target { name: string; position: number[]; up?: number[]; travel?: number; free?: number[]; hinge?: number; length?: number; black?: boolean; /** Radius of a knob. */ round?: number }
/** `finger`: 1 thumb to 5 little finger. `depth`: metres the control is down right now; of a key, its front end. */
export interface Press { name: string; hand: Side; finger: number; depth: number }
export interface SeatFrame { time: number; nodes: Record<string, never>; left: HandPose | null; right: HandPose | null; press: Press[]; /** Each hand as 17 balls for shade.mjs: x, y, z, radius. */ solid: Record<Side, Float32Array | null> }
/** A piece from perform.mjs, unpacked: 31 numbers a hand and frame; for each frame the keys that are down: hand, note, finger, tenths of a millimetre. */
export interface Track { frames: number; hz: number; left: Float32Array; right: Float32Array; keys: [number, number, number, number][][] }
export interface Seat {
  readonly now: SeatFrame | null
  readonly place: 'desk' | 'keys' | null
  setHands(data: HandData | null): void
  show(where: 'desk' | 'keys' | null, cut?: boolean): void
  /** At the keyboard: both hands lie an octave lower (-1), in the middle (0) or higher (1). `wide`: nobody plays, so they rest apart. */
  octave(n: number, wide?: boolean): void
  hover(target: Target | Target[] | null): void
  /** `by`: the finger to use, unless it is busy. */
  down(target: Target, by?: [Side, string]): void
  up(target: Target): void
  /** A knob now stands at `angle`, degrees: a hand takes it and turns with it. False: no hand is there. */
  turn(target: Target, angle: number): boolean
  /** Plays a piece: `t` is where its sound is now, in seconds; below 0 the hands come to their first keys. null: he lets go. */
  perform(track: Track | null, t?: number): void
  /** Both fingers are on this knob. */
  holds(name: string): boolean
  advance(dt: number): boolean
}
export const PLAY: { strike: number; quick: number; release: number; hold: number; stay: number; fastest: number; hover: number; enter: number }
/** A key by its MIDI number, 36 to 84, where the keyboard stands on the desk. */
export function keyOf(n: number): Target
/** From a mesh or group: pad_0_03, transport_play, knob_tempo, key_60 … */
export function targetOf(node: Object3D): Target
export function createSeat(o?: { calm?: boolean }): Seat

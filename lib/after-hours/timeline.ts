import type { V3 } from './scene-manifest'

// Types only. The rules are in docs/after-hours/contracts.md, "Interaction timeline". Record, TV and pool all use these.

export type Quat = [number, number, number, number]
export type Hand = 'left' | 'right'

/** Hand shapes the timelines may ask for. A hand model supplies one per name; add names here, not in a model. */
export type PoseName = 'rest' | 'pinch-edge' | 'flat-edges' | 'press' | 'turn-knob' | 'cue-bridge' | 'cue-grip'

/** Where a hand should be, in the local space of `node`, so that it follows the object without the object knowing. */
export interface GripTarget {
  hand: Hand
  pose: PoseName
  node: string
  position: V3
  rotation: Quat
}

/** Everything an interaction may change on one node, in that node's parent space. Left-out fields stay at their authored value. */
export interface NodeState { position?: V3; rotation?: Quat; visible?: boolean }

export interface Beat<Name extends string = string> {
  name: Name
  /** Seconds from the start of the timeline. Beats may overlap and are sorted by start. */
  start: number
  duration: number
  grips: readonly GripTarget[]
  /** Effects to start when playback crosses these times (seconds from the beat's start). Never fired by seek or skip. */
  sounds?: readonly { at: number; id: string; gain?: number }[]
}

/** The complete state of an interaction at one moment. */
export interface Frame<Name extends string = string> {
  time: number
  /** Beats under way, in order of start. Empty only when the timeline has no beats. */
  active: readonly { name: Name; progress: number }[]
  nodes: Readonly<Record<string, NodeState>>
  /** At most one per hand. Empty when no hand is needed. Objects never read this. */
  grips: readonly GripTarget[]
}

export interface Timeline<Name extends string = string> {
  beats: readonly Beat<Name>[]
  duration: number
  /** Pure: the same time always gives the same frame, in any order of calls. Clamped to 0..duration. No clock, no randomness. */
  at: (time: number) => Frame<Name>
}

/** Pure too. `from` is any frame, including one taken in the middle of another timeline. */
export type BuildTimeline<Goal, Name extends string = string> = (from: Frame<Name>, goal: Goal) => Timeline<Name>

/** Plays timelines. The only part with a clock. One per interaction. */
export interface TimelinePlayer<Goal, Name extends string = string> {
  /** Starts towards a goal from the resting state. */
  play: (goal: Goal) => void
  /** Jumps to a time and stays there until resume(). For captures and tests. */
  seek: (time: number) => void
  resume: () => void
  /** Goes to the end state now. */
  skip: () => void
  /** Changes the goal midway: builds a new timeline from the current frame, so nothing jumps. The latest goal wins; nothing queues. */
  interrupt: (goal: Goal) => void
  /** When true, play and interrupt go straight to the end state and grips stay empty. */
  setReduced: (reduced: boolean) => void
  get: () => { status: 'idle' | 'playing' | 'held'; goal: Goal | null; frame: Frame<Name> }
  subscribe: (fn: () => void) => () => void
}

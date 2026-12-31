import type { ChangePlayer } from '@/lib/after-hours/ritual/pov/player'
import type { Release } from '@/components/proto-a/content'
import type { Groove } from '@/components/studio/instrument'
import type { LightDef } from '@/lib/after-hours/scene-manifest'
import type { Keys } from './keys'
import type { Look, SpotId } from './look'
import type { PerspectiveCamera } from 'three'
import type { Glass, Path, Quad, Shape, Shots } from './views'

type MapFile = { url: string; scale: number }
export type SceneData = {
  cameras: Shots
  files: Record<string, { url: string; small?: { url: string } }>
  hide?: string[]
  /** Where the piano's keys turn, in the room, and how far. */
  keys?: { hinge: [number, number, number][]; axis: [number, number, number]; angle: number }
  lamps: Record<'day' | 'night', (LightDef & { bakedOnly?: boolean })[]>
  tone: { exposure: Record<'day' | 'night', number>; contrast: number; pivot: number; gamma: number }
  lightmaps?: Record<string, { night: MapFile; day: MapFile; neon?: MapFile }>
  reflections?: Record<'day' | 'night', { url: string }>
  outside?: { node: string; day?: { url: string; strength: number } }
  glass: Record<Shape, Glass>
  placements: Record<string, {position: [number, number, number]; quaternion: [number, number, number, number]}>
}

export type Session = {
  scene: SceneData
  path: Path
  video: HTMLVideoElement
  change?: ChangePlayer
  /** Where the eyes have arrived; empty while they are on their way. */
  eyes?: 'hands' | 'deck' | 'seat' | ''
  /** `cued`: Play was pressed, the platter turns and the music is still to come. */
  transport: { playing: boolean; progress: number; cued: boolean }
  /** The needle is on the record: the music may start. */
  lowered: () => void
  panel: HTMLElement
  tool: HTMLElement
  card: HTMLElement
  /** Looking round the room, after the beat pad. */
  look: Look
  marks?: Map<SpotId, HTMLElement>
  sheet?: HTMLElement
  /** Called once the camera stands: his arms leave the picture with him. */
  carry?: (camera: PerspectiveCamera) => void
  /** The television's glass in the opening picture, corner by corner, once the room is there. */
  glass?: Record<Shape, Quad>
  /** The typing hands lie an octave lower or higher. */
  octave: number
  /** Somebody plays on their own keyboard: he leans over the keys. */
  typing?: boolean
  /** Lifts the needle by hand and then stops the music. False: there is none to lift. */
  lift?: () => boolean
  /** Stops the music at once. */
  /** How much of the beat and the piano is heard from here, 0 to 1. */
  hear: (share: number) => void
  halt: () => void
  /** Plays or stops the record that lies there. */
  toggle: () => void
  /** 0 to 1 while the room comes in. */
  progress: (n: number) => void
  setLooking: (on: boolean) => void
  sync?: () => void
  setMaking: (on: boolean) => void
  setPlaying: (on: boolean) => void
  select: (release: Release) => void
  setBusy: (busy: boolean) => void
  ready: () => void
  fail: () => void
}
export type StageProps = { session: Session; active: boolean; release: Release | null; calm: boolean; wanted: boolean; playing: boolean; groove: Groove; keys: Keys; making: boolean; atKeys: boolean; looking: boolean }

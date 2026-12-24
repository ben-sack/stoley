import type { ComponentType } from 'react'
import type * as THREE from 'three'
import type { LightDef, View, ViewName } from '../scene-manifest'
import type { Playback, PlaybackState } from '../playback'
import type { PoolGame } from '../pool/game'
import type { SoundOwner } from '../sound'
import type { Television } from '../tv/player'
import type { Eyes } from '@/art/after-hours/hands/pov/change.mjs'

/** Where an interaction wants the visitor to look from. Whoever sets it only writes; FreeRig moves the camera there and back. `run` changes with each new one. */
export type EyesRef = { current: (Eyes & { run: number }) | null }

/** Every zone the site knows. Add the id here, then its entry in components/after-hours/zones/registry.ts. */
export type ZoneId = 'corner' | 'entrance' | 'beyond' | 'bar' | 'shelf' | 'lounge' | 'pool' | 'posters' | 'wall' | 'games' | 'tvcorner' | 'cornerwalls'

/** lib/after-hours/zones/<id>.json, written by art/after-hours/postprocess.sh. Never edit it by hand. */
export interface ZoneData {
  id: string
  model: string
  /** Lightmap group -> file and scale. Group g belongs to the mesh `static_<g>` in the model. */
  lightmaps: Record<string, { path: string; scale: number }>
  lights: LightDef[]
  cameras: Record<string, View>
}

export interface ZoneDef {
  id: ZoneId
  data: ZoneData
  /** 'first-view' zones load at once and are waited for before data-ready. Otherwise: load when one of these views is opened. */
  loadOn: 'first-view' | ViewName[]
  /** Fetched right after the first view whatever the visitor does, before every other on-demand zone. */
  next?: boolean
  /** A required zone that fails sends the visitor to the simple view. Any other zone is left out and the rest carries on. */
  required?: boolean
  /** The zone whose walls, floor or furniture it stands on. It is only drawn with that one, and left out if that one fails. */
  within?: ZoneId
  /** Extra images that belong to this zone, loaded and disposed with it. */
  textures?: Record<string, string>
  /** Return a material to replace the default treatment of `src`, or null to keep the default. */
  material?: (src: THREE.MeshStandardMaterial, mesh: THREE.Mesh, textures: Record<string, THREE.Texture>) => THREE.Material | null
  /** Distinguishes meshes that share a source material but need different ones. */
  materialKey?: (src: THREE.MeshStandardMaterial, mesh: THREE.Mesh) => string
  /** Baked materials whose highlights from the runtime lights are scaled. Default 1. */
  gloss?: Record<string, number>
  /** Stands behind the brick wall: the corner's lamps reach it only through the opening. */
  behindWall?: boolean
  /** Materials whose glow is neon: drawn in NEON's red (materials.ts), untouched by the tone curve. */
  pureGlow?: string[]
  /** Materials that keep alpha blending. All others with alpha become cut-outs. */
  blend?: string[]
  /** Nodes that must exist. A missing one fails the load instead of breaking an animation later. */
  nodes?: string[]
  /** Interactive part. Leave out for a static zone. It renders `zone.root` itself. */
  View?: ComponentType<ZoneViewProps>
}

export interface LoadedZone {
  id: ZoneId
  root: THREE.Group
  /** Throws if the node is missing. */
  node: (name: string) => THREE.Object3D
  /** First material made from the named Blender material, if any. */
  material: (name: string) => THREE.Material | undefined
  textures: Record<string, THREE.Texture>
  /** Frees every geometry, material and texture this zone brought in. Safe to call twice. */
  dispose: () => void
}

export type ZoneState =
  | { status: 'loading' }
  | { status: 'ready'; zone: LoadedZone }
  | { status: 'error'; error: Error }
/** A zone with no entry is idle: never asked for, or disposed. */
export type ZoneStates = Readonly<Partial<Record<ZoneId, ZoneState>>>

export interface ZoneStore {
  /** Idempotent while loading or ready. After an error it tries again. Resolves when settled and never rejects. */
  load: (id: ZoneId) => Promise<void>
  dispose: (id: ZoneId) => void
  /** Marks a zone as failed and frees it, for errors that happen after loading. */
  fail: (id: ZoneId, error: Error) => void
  get: () => ZoneStates
  subscribe: (fn: () => void) => () => void
}

/** What every zone's View receives. */
export interface ZoneViewProps {
  zone: LoadedZone
  view: ViewName
  state: PlaybackState
  playback: Playback
  reduced: boolean
  high: boolean
  /** ?move=free: the eyes can be anywhere, and `view` is 'overview' while nothing is in use. */
  free: boolean
  /** Zones that are drawn in this same render. */
  loaded: ReadonlySet<ZoneId>
  sound: SoundOwner
  /** One of each for the whole visit, shared with the simple view. */
  tv: Television
  pool: PoolGame
  eyes: EyesRef
  /** A first-person change of record has begun (with a way to skip it) or ended. */
  onChanging: (c: { skip: () => void } | null) => void
  onView: (v: ViewName) => void
  onSelect: (id: string) => void
}

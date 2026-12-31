// Types for change.mjs, which the site and the tools here share.
import type { NodeState } from '../../../../lib/after-hours/timeline'
import type { V3 } from '../../../../lib/after-hours/scene-manifest'
export interface Eyes { position: V3; target: V3; fov: number }
export interface Bone { p?: { x: number; y: number; z: number }; q: { x: number; y: number; z: number; w: number } }
export interface HandPose { bones: Record<string, Bone> }
export interface ChangeFrame { time: number; nodes: Record<string, NodeState> & { arm: { x: number; y: number } }; eyes: Eyes; left: HandPose | null; right: HandPose | null; step: string | null }
export interface Change { at: (time: number) => ChangeFrame; duration: number; beats: { name: string; start: number; duration: number }[]; steps: { name: string; start: number; takes: number; rate: number }[] }
/** pov.json: bones, grips and poses. Only the hands need it. */
export type HandData = { bones: { name: string; parent: string | null; head: V3 }[]; shapes: Record<'left' | 'right', [number, number]>; skinTile: [number, number] } & Record<string, unknown>
export interface Slot { id: string; slotX: number | null }
export function buildChange(o: { from: Slot | null; to: Slot; needle?: number | null; play?: boolean; carry?: boolean; aspect?: number }, data?: HandData | null): Change & { carry: { start: number; takes: number } | null }
/** The angle at which a carried record comes to lie. */
export const LAID: number
export function buildNeedle(o?: { aspect?: number }, data?: HandData | null): Change & { down: number }
/** The hand takes the needle off again: `up` is when it leaves the record at angle `needle`. */
export function buildLift(o: { needle: number; aspect?: number }, data?: HandData | null): Change & { up: number }
export function shelved(slotX: number): NodeState

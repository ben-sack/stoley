import type { NodeState } from '@/lib/after-hours/timeline'
import type { HandData, HandPose } from '../pov/change.mjs'

export interface Cut { L: number }
export interface Sleeve { rows: number; around: number; s: number[]; v: number[] }
export interface Thing { name: string; nearest: (c: number[]) => number[] }
export interface Woven { position: Float32Array; normal: Float32Array; shade: Float32Array; uv: Float32Array; index: number[]; split: number }
export function sewing(data: HandData): Cut
export function unpack(buffer: ArrayBuffer): Sleeve
export function weave(sleeve: Sleeve, side: 'left' | 'right'): Woven
export function things(nodes: Record<string, NodeState | { x: number; y: number }>, ids: readonly string[]): Thing[]
export function drape(cut: Cut, sleeve: Sleeve, side: 'left' | 'right', bones: HandPose['bones'], objects: Thing[], out: Woven, /** The cuff lies on the wrist and the crook of the elbow folds. */ worn?: boolean): Woven
export function knit(size?: number): Uint8Array<ArrayBuffer>
export const PRINT: { half: number; height: number; reach: number; w: number; h: number }
export function flames(w?: number, h?: number): Uint8Array<ArrayBuffer>

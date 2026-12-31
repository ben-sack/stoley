import type { HandData, HandPose } from '../../after-hours/hands/pov/change.mjs'
export interface Flex { bent: Float32Array[]; lift: Float32Array }
export function digits(data: HandData, position: Float32Array, normal: Float32Array, sign?: number): { ray: Float32Array; spot: Float32Array }
export function createFlex(data: HandData): (bones: HandPose['bones'], side: 'left' | 'right', out?: Flex) => Flex

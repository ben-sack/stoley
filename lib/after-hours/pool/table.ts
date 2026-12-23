import dimensions from './dimensions.json'

export const { table, cue, ball, pocket, cushion } = dimensions
export const radius = ball.diameter / 2
export const ballHeight = table.bedHeight + radius
export const halfWidth = table.playWidth / 2
export const halfLength = table.playLength / 2
export const corner = pocket.cornerMouth / Math.SQRT2
export const side = pocket.sideMouth / 2

export interface Point { x: number; z: number }

export const pockets: Point[] = [-1, 1].flatMap(sign =>
  [-halfLength, 0, halfLength].map(z => ({ x: sign * halfWidth, z }))
)

// Negative Z is straight ahead. Positive angles turn right as seen from above.
export function direction(angle: number) {
  return { x: Math.sin(angle), z: -Math.cos(angle) }
}

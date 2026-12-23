import { test } from 'node:test'
import assert from 'node:assert/strict'
import type { Frame } from '../timeline'
import { buildStroke, impact, ready, Stroke } from './stroke'
import { ballHeight, cue, cushion, halfLength, halfWidth, pocket, radius, table } from './table'

// Transform the shaft's local +Z axis independently of the stroke builder.
function axis(frame: Frame) {
  const [i, j, k, w] = frame.nodes.pool_cue.rotation!
  return [2 * (i * k + w * j), 2 * (j * k - w * i), 1 - 2 * (i * i + j * j)]
}

function check(frame: Frame) {
  const [x, y, z] = frame.nodes.pool_cue.position!
  const [dx, dy, dz] = axis(frame)
  // Bound the full shaft by overlapping spheres, down to the leather tip.
  // The taper bound covers F's wider grip as well as the preview cylinder.
  for (let i = 0; i <= 300; i++) {
    const s = i * cue.length / 300
    const r = Math.min(cue.buttDiameter / 2, cue.tipDiameter / 2 + s * (cue.buttDiameter - cue.tipDiameter) / cue.length * 0.6)
    const bottom = y + s * dy - r
    if (bottom >= table.railTop + pocket.collarRise && dy > 0.01) break
    const depth = Math.max(Math.abs(x + s * dx) - halfWidth, Math.abs(z + s * dz) - halfLength) + r
    const height = depth < 0 ? table.bedHeight :
      depth < cushion.shoulderDepth ? table.bedHeight + cushion.shoulderHeightAboveBed :
        depth < cushion.depth ? table.railTop : table.railTop + pocket.collarRise
    if (bottom < height) assert.fail(JSON.stringify({ x, y, z, s, depth, bottom, height }))
  }
  const bridge = frame.grips[0].position[2]
  return [x + dx * bridge, y + dy * bridge, z + dz * bridge]
}

test('rail, collar and cloth clearance, tip contact and a stationary bridge across the stroke', () => {
  for (const distance of [radius, 0.045, 0.08, 0.16, 0.23, 0.32, 0.45]) {
    for (const [x, z] of [[halfWidth - distance, 0.2], [-halfWidth + distance, -0.07],
      [0.15, halfLength - distance], [halfWidth - distance, -halfLength + 0.075],
      [-halfWidth + 0.05, halfLength - distance]]) {
      for (const english of [-1, 0, 1]) {
        for (let i = 0; i < 72; i++) {
          const goal: Stroke = { x, z, english, angle: i * Math.PI / 36, power: 1 }
          const timeline = buildStroke(ready(goal), goal)
          const hit = timeline.at(impact)
          const [px, py, pz] = hit.nodes.pool_cue.position!
          assert(Math.abs(Math.hypot(px - x, py - ballHeight, pz - z) - radius) < 1e-12)
          const bridge = check(hit)
          for (const t of [0, 0.16, 0.32, 0.38, 0.46, 0.55, 0.59, 0.69]) {
            const grip = check(timeline.at(t))
            assert(grip.every((value, n) => Math.abs(value - bridge[n]) < 1e-12))
          }
        }
      }
    }
  }
})

test('continuous aim around a corner and interrupt while pulled back', () => {
  const goal = { x: halfWidth - radius, z: halfLength - 0.06, angle: 0, english: 1, power: 1 }
  const start = buildStroke(ready(goal), goal).at(0.24)
  let previous = axis(start)
  for (let i = 1; i <= 3600; i++) {
    const angle = i * Math.PI / 1800
    const next = axis(ready({ ...goal, angle }))
    assert(next.every((value, n) => Math.abs(value - previous[n]) < 0.01))
    previous = next
  }
  const turned = buildStroke(start, { ...goal, angle: -2.7, english: -1 })
  assert.deepEqual(turned.at(0).nodes, start.nodes)
  assert.deepEqual(turned.at(0).grips, start.grips)
  for (let i = 0; i < 70; i++) check(turned.at(i / 100))
})

import { ITEMS, SLEEVE_IDS } from '../content'
import type { NodeState, Quat } from '../timeline'
import type { V3 } from '../scene-manifest'

export const SPINDLE: V3 = [-0.655, 0.8463, -1.7]
const HALF = 0.1575
const UPRIGHT = Math.PI / 2
const LEAN = -8 * Math.PI / 180
const slots = new Map<string, number>(SLEEVE_IDS.map((id, i) => [id, -0.5 + (i - 2) * 0.345]))
export const sleeved = (id: string) => slots.has(id)
export const disc = (id: string) => 'record_' + id
export const jacket = (id: string) => 'sleeve_' + id

type Nodes = Record<string, NodeState>
type Pose = [x: number, y: number, z: number, pitch: number]

const mix = (a: number, b: number, t: number) => a + (b - a) * t
function ease(t: number, start = 0, end = 1) {
  const p = Math.min(1, Math.max(0, (t - start) / (end - start)))
  return p * p * (3 - 2 * p)
}

// Pitch in world axes, then label rotation about the disc's own normal.
export function rotation(pitch: number, yaw = 0): Quat {
  const c = Math.cos(pitch / 2), s = Math.sin(pitch / 2)
  const a = Math.cos(yaw / 2), b = Math.sin(yaw / 2)
  return [s * a, c * b, s * b, c * a]
}

function record(nodes: Nodes, id: string, [x, y, z, pitch]: Pose, yaw = 0, visible = true) {
  nodes[disc(id)] = {
    position: [x - SPINDLE[0], y - SPINDLE[1], z - SPINDLE[2]],
    rotation: rotation(pitch, yaw), visible,
  }
}

// Author the sleeve about its centre, export the bottom-edge pivot. During
// extraction both parts use exactly the same plane, even while tilting.
function sleeve(nodes: Nodes, id: string, [x, y, z, pitch]: Pose, slide?: number) {
  const c = Math.cos(pitch), s = Math.sin(pitch)
  nodes[jacket(id)] = { position: [x, y - HALF * c, z - HALF * s], rotation: rotation(pitch) }
  if (slide !== undefined) {
    record(nodes, id, [x + slide, y + 0.00105 * s, z - 0.00105 * c, UPRIGHT + pitch], 0, slide > 0)
  }
}

// Lift above the retaining lip before drawing forward, clear the adjacent
// covers before moving sideways, and stay above the 1.125 m lampshade.
function draw(id: string, p: number, [x, y, z, pitch]: Pose): Pose {
  return [
    mix(slots.get(id)!, x, ease(p, 0.24, 1)),
    mix(1.212 + HALF * Math.cos(LEAN) + 0.029 * ease(p, 0, 0.24), y, ease(p, 0.38, 1)),
    mix(-1.937 + HALF * Math.sin(LEAN), z, ease(p, 0.13, 0.94)),
    mix(LEAN, pitch, ease(p, 0.22, 1)),
  ]
}

const front: Pose = [-0.478, 1.241, -1.397, -0.225]
const aside: Pose = [-0.286, 1.337, -1.827, -0.10]
const back: Pose = [-1.056, 1.339, -1.698, -0.14]
const reach = 0.332
function extracted([x, y, z, pitch]: Pose): Pose {
  return [x + reach, y + 0.00105 * Math.sin(pitch), z - 0.00105 * Math.cos(pitch), UPRIGHT + pitch]
}

export function restingNodes(id: string | null, yaw = 0) {
  const nodes: Nodes = {}
  for (const item of ITEMS) {
    if (sleeved(item.id)) sleeve(nodes, item.id, draw(item.id, 0, front), item.id === id ? undefined : 0)
    else if (item.id !== id) record(nodes, item.id, [-0.1, 0.18, item.id.endsWith('a') ? -1.34 : -1.32, UPRIGHT], 0, false)
  }
  if (id) record(nodes, id, [...SPINDLE, 0], yaw)
  return nodes
}

// Four intervals: draw, extract, lower, replace.
export function incoming(nodes: Nodes, id: string, p: number) {
  const [x, y, z, pitch] = extracted(front)
  if (sleeved(id)) {
    if (p <= 2) {
      const pose = draw(id, p, front)
      pose[0] += 0.058 * (ease(p, 0.32, 1) - ease(p, 1, 2))
      sleeve(nodes, id, pose, reach * ease(p, 1, 2))
    } else if (p < 3) {
      // Move away from the viewer first. By the time the two silhouettes
      // cross, the sleeve is behind the disc, rising towards the ledge.
      sleeve(nodes, id, [
        mix(front[0], aside[0], ease(p, 2.16, 2.78)),
        mix(front[1], aside[1], ease(p, 2, 2.62)),
        mix(front[2], aside[2], ease(p, 2, 2.39)),
        mix(front[3], aside[3], ease(p, 2, 2.5)),
      ])
    } else {
      sleeve(nodes, id, draw(id, 4 - p, aside))
    }
  } else if (p <= 2) {
    // Test pressings are handed up from below the camera, in front of the console.
    record(nodes, id, [x, mix(0.18, y, ease(p, 0, 1.85)), z, mix(UPRIGHT, pitch, ease(p, 1, 2))])
  }
  if (p > 2) {
    const u = p - 2
    record(nodes, id, [
      mix(x, SPINDLE[0], ease(u, 0.21, 0.78)),
      mix(y, 0.887, ease(u, 0.17, 0.82)) - 0.0407 * ease(u, 0.78, 1),
      mix(z, SPINDLE[2], ease(u, 0, 0.59)),
      pitch * (1 - ease(u, 0.34, 0.77)),
    ])
  }
}

// Two intervals: lift and file. The old jacket meets the disc in a second
// plane behind the incoming pair. Only the last 33.2 cm slide inside it.
export function outgoing(nodes: Nodes, id: string, p: number, yaw: number) {
  const [x, y, z, pitch] = extracted(back)
  if (sleeved(id)) {
    const pose = draw(id, Math.min(p * 1.38, (2 - p) / 0.54), back)
    sleeve(nodes, id, pose, p >= 1 ? reach * (1 - ease(p, 1, 1.46)) : undefined)
  } else if (p >= 1) {
    record(nodes, id, [
      mix(x, -0.84, ease(p, 1, 1.48)), mix(y, 0.18, ease(p, 1.29, 2)),
      mix(z, -1.32, ease(p, 1, 1.48)), mix(pitch, UPRIGHT, ease(p, 1, 1.5)),
    ])
  }
  if (p < 1) {
    record(nodes, id, [
      mix(SPINDLE[0], x, ease(p, 0.3, 1)),
      mix(SPINDLE[1], y, ease(p)), mix(SPINDLE[2], z, ease(p, 0.3, 1)),
      pitch * ease(p, 0.29, 0.93),
    ], yaw * (1 - ease(p, 0.17, 1)))
  }
}

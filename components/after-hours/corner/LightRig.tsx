'use client'
import { useEffect, useMemo } from 'react'
import * as THREE from 'three'
import type { LightDef } from '@/lib/after-hours/scene-manifest'
import data from '@/lib/after-hours/zones/corner.json'
import beyond from '@/lib/after-hours/zones/beyond.json'
import { POOL_TABLE } from '@/lib/after-hours/scene-manifest'

const LIGHTS = data.lights as unknown as LightDef[]

/**
 * The only real light in the back room: the balls and cue move, so they cannot be baked. One light stands for the lamp's three bulbs. It hangs
 * higher and is stronger in proportion, so that the ends of the table get nearly as much as the middle, as under the real row. Its cone ends
 * at the table, so it adds nothing to the corner. It is there from the start: a light that came later would rebuild every shader in the room.
 */
const RAISED = 2.6
const BULBS = (beyond.lights as unknown as LightDef[]).filter((l) => l.name.startsWith('L_pool_'))
const BALLS = 0.79 // height that the strength is matched at
const POOL = {
  position: [POOL_TABLE[0], RAISED, POOL_TABLE[2]] as const, color: BULBS[0].color, angle: 0.72, penumbra: 0.25,
  // the middle of the bed gets most from the middle bulb and a little from the outer two, 0.56 m along
  intensity: BULBS.reduce((sum, l) => { const h = l.position[1] - BALLS, d = l.position[2] - POOL_TABLE[2]; return sum + (l.intensity * h) / (h * h + d * d) ** 1.5 }, 0) * (RAISED - BALLS) ** 2 / Math.PI, // Cycles' lamps give 1/pi of what these numbers say: measured on the baked cloth, so that balls and cloth match
}

/**
 * Lamps are spots here because their shades block sideways light; the bake uses the true bulbs and shades.
 * These light every zone, and the baked materials compare their lights with the bake, so adding one changes the whole room.
 */
export default function LightRig({ high }: { high: boolean }) {
  const lights = useMemo(() => {
    const g = new THREE.Group()
    for (const d of LIGHTS) {
      const lamp = d.type === 'point'
      const s = new THREE.SpotLight(new THREE.Color().setRGB(...d.color), d.intensity, 0, lamp ? 0.95 : d.angle, lamp ? 0.35 : d.penumbra, 2)
      s.position.fromArray(d.position)
      if (d.target) s.target.position.fromArray(d.target); else s.target.position.set(d.position[0], 0, d.position[2])
      if (d.name === 'L_spot_deck' && high) {
        s.castShadow = true; s.shadow.mapSize.set(1024, 1024); s.shadow.bias = -0.0004; s.shadow.normalBias = 0.0015; s.shadow.radius = 3
        s.shadow.camera.near = 0.8; s.shadow.camera.far = 3
      }
      g.add(s, s.target)
    }
    const s = new THREE.SpotLight(new THREE.Color().setRGB(...POOL.color), POOL.intensity, 0, POOL.angle, POOL.penumbra, 2)
    s.position.set(...POOL.position); s.target.position.set(POOL_TABLE[0], 0, POOL_TABLE[2])
    g.add(s, s.target)
    return g
  }, [high])
  useEffect(() => () => lights.traverse((o) => (o as THREE.SpotLight).isSpotLight && (o as THREE.SpotLight).dispose()), [lights])
  return <primitive object={lights} />
}

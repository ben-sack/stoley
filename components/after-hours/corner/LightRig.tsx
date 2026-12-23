'use client'
import { useEffect, useMemo } from 'react'
import * as THREE from 'three'
import type { LightDef } from '@/lib/after-hours/scene-manifest'
import data from '@/lib/after-hours/zones/corner.json'

const LIGHTS = data.lights as unknown as LightDef[]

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
    return g
  }, [high])
  useEffect(() => () => lights.traverse((o) => (o as THREE.SpotLight).isSpotLight && (o as THREE.SpotLight).dispose()), [lights])
  return <primitive object={lights} />
}

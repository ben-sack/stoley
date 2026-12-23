'use client'
import { useLayoutEffect, useMemo } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'

/** A slight flicker of the candle on the low table. No light: what falls on the table is baked and still, so the swing stays small. */
export default function Candle({ zone, view, reduced }: ZoneViewProps) {
  const { flame, glow, rest } = useMemo(() => {
    const glow = zone.material('candle') as THREE.MeshStandardMaterial
    return { flame: zone.node('candle_flame'), glow, rest: glow.emissiveIntensity }
  }, [zone])
  const on = view === 'overview' && !reduced
  useLayoutEffect(() => { if (!on) { glow.emissiveIntensity = rest; flame.scale.y = 1; flame.rotation.set(0, 0, 0) } }, [on, flame, glow, rest])
  useFrame(({ clock }) => {
    if (!on) return
    const t = clock.elapsedTime * Math.PI * 2, a = Math.sin(t * 0.7), b = Math.sin(t * 1.9 + 1.3), c = Math.sin(t * 4.3 + 0.4)
    const k = a * 0.5 + b * 0.3 + c * 0.2 // -1..1
    glow.emissiveIntensity = rest * (1 + 0.04 * k)
    flame.scale.y = 1 + 0.07 * k
    flame.rotation.set(0.03 * b, 0, 0.04 * a)
  })
  return null
}

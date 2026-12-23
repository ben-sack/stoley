'use client'
import { useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'

/** The bar's end comes into sight for somebody who has walked this far (runtime z). art/after-hours reviews/bar measured it. */
const IN_SIGHT = 1.8
const FADE = 0.7 // s

/**
 * The bar loads right after the first view. Normally nobody can see it yet and it is just there. On a slow line it may arrive in front of somebody's
 * eyes: then it fades in. Its materials stay blended after that, because switching back would rebuild their shaders and stall the picture.
 */
export default function Bar({ zone, view, reduced }: ZoneViewProps) {
  const camera = useThree((s) => s.camera), k = useRef(0)
  const late = useMemo(() => {
    const seen = camera.position.z < IN_SIGHT || view === 'pool' || view === 'lounge'
    if (!seen || reduced) return null
    const all = new Set<THREE.Material>()
    zone.root.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) all.add(m.material as THREE.Material) })
    return Array.from(all, (m) => { const full = m.opacity; m.transparent = true; m.opacity = 0; return { m, full } })
  }, [zone]) // eslint-disable-line react-hooks/exhaustive-deps -- decided once, when it arrives
  useFrame((_, dt) => {
    if (!late || k.current >= 1) return
    k.current = Math.min(1, k.current + Math.min(dt, 0.05) / FADE)
    const s = k.current * k.current * (3 - 2 * k.current)
    for (const { m, full } of late) m.opacity = full * s
  })
  return <primitive object={zone.root} />
}

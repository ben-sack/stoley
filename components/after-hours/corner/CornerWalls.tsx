'use client'
import { useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'

const FADE = 0.9 // s

/**
 * What stands along the walls behind the arrival camera. It is fetched after the first view, behind the bar, and is normally there before anybody has
 * turned round. If any of it would arrive in the picture, it fades in instead. Its materials stay blended after that, because switching back would
 * rebuild their shaders and stall the picture.
 */
export default function CornerWalls({ zone, reduced }: ZoneViewProps) {
  const camera = useThree((s) => s.camera), k = useRef(0)
  const late = useMemo(() => {
    camera.updateMatrixWorld()
    const seen = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse))
    // Two boxes, one along each wall: a single one would reach across the room, into the arrival view. Runtime axes
    const boxes = [new THREE.Box3(new THREE.Vector3(1.1, 0, 2.85), new THREE.Vector3(4.5, 2.6, 4)), new THREE.Box3(new THREE.Vector3(-2.4, 0, 1.3), new THREE.Vector3(-1.5, 2, 4))]
    if (reduced || !boxes.some((b) => seen.intersectsBox(b))) return null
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

'use client'
import { useLayoutEffect } from 'react'
import type * as THREE from 'three'
import { POOL_TABLE } from '@/lib/after-hours/scene-manifest'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'
import { Target } from '../corner/Target'

/** The back room with the table and its lamp. Coarse balls show from the corner until the zone with the real ones is there. */
export default function BackRoom({ zone, view, free, loaded, onView }: ZoneViewProps) {
  const real = loaded.has('pool')
  useLayoutEffect(() => {
    const far = zone.node('pool_balls_far')
    far.visible = !real
    // Give back what they hold on the graphics card. It is sent again if they are ever needed.
    if (real) far.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.geometry.dispose(); (m.material as THREE.MeshStandardMaterial).map?.dispose() } })
  }, [zone, real])
  return (
    <>
      <primitive object={zone.root} />
      {view === 'overview' && !free && <Target name="to-pool" position={[POOL_TABLE[0], 1.45, POOL_TABLE[2]]} size={[1.4, 1.3, 2.4]} onPick={() => onView('pool')} />}
    </>
  )
}

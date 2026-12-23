'use client'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { TV_STAND } from '@/lib/after-hours/scene-manifest'
import type { Television } from '@/lib/after-hours/tv/player'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'
import { useTimelineSlot } from '../debug'
import { TvSet } from '../tv/TvSet'

/** The television corner. The set goes on playing when somebody walks away from it, like the record does. */
export default function Lounge({ zone, view, free, reduced, tv }: ZoneViewProps) {
  const { screen, knobs } = useMemo(() => ({
    screen: zone.node('tv_screen') as THREE.Mesh,
    knobs: { power: zone.node(tv.names.power), channel: zone.node(tv.names.channel), volume: zone.node(tv.names.volume) },
  }), [zone, tv])
  useTimelineSlot(tv, view === 'lounge')
  // walking about, the set is in sight from anywhere behind the brick wall
  const [inside, setInside] = useState(false)
  useFrame(({ camera }) => { if (free && camera.position.z < -1.6 !== inside) setInside(!inside) })
  return (
    <>
      <primitive object={zone.root} />
      <TvSet tv={tv} position={[0, 0, 0]} screen={screen} knobs={knobs} reduced={reduced} seen={view === 'lounge' || (free && inside)} usable={view === 'lounge'} />
      <Spill tv={tv} />
    </>
  )
}

/** The picture's light on the stand top: one small additive patch instead of a real light. Covers SPILL in scene/modules/tv.py. */
function Spill({ tv }: { tv: Television }) {
  const mesh = useRef<THREE.Mesh<THREE.PlaneGeometry, THREE.MeshBasicMaterial>>(null)
  const mask = useMemo(() => {
    const w = 64, h = 32, d = new Uint8Array(w * h * 4)
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const u = ((x + 0.5) / w) * 2 - 1, v = (y + 0.5) / h // v 1 is at the set
      const edge = Math.max(0, 1 - Math.hypot(u, (1 - v) * 1.02)), a = edge * edge * (3 - 2 * edge) * Math.min(1, (1 - v) * 9)
      d.set([a * 255, a * 255, a * 255, 255], (y * w + x) * 4)
    }
    const t = new THREE.DataTexture(d, w, h)
    t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true
    return t
  }, [])
  useEffect(() => () => mask.dispose(), [mask])
  useFrame(() => {
    if (!mesh.current) return
    const { heat, picture } = tv.get().frame
    mesh.current.visible = heat > 0
    mesh.current.material.opacity = heat * (tv.stations[picture].kind === 'static' ? 0.1 : 0.07)
  })
  return (
    <group position={TV_STAND.position} rotation-y={TV_STAND.turn}>
      <mesh ref={mesh} position={[-0.08, 0.4206, 0.2]} rotation-x={-Math.PI / 2} visible={false}>
        <planeGeometry args={[0.5, 0.16]} />
        <meshBasicMaterial map={mask} color="#a9d4e6" transparent blending={THREE.AdditiveBlending} depthWrite={false} />
      </mesh>
    </group>
  )
}

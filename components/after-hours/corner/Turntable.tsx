'use client'
import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { PLATTER_RPM, TONEARM } from '@/lib/after-hours/scene-manifest'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'
import { Target } from './Target'

const damp = THREE.MathUtils.damp

/** Platter and tonearm, following the real state of the music. Owns tt_platter and tt_tonearm. */
export default function Turntable({ zone, state, playback, view, reduced, onView }: ZoneViewProps) {
  const { platter, arm } = useMemo(() => {
    const arm = zone.node('tt_tonearm')
    arm.rotation.order = 'YXZ'
    return { platter: zone.node('tt_platter'), arm }
  }, [zone])
  const anim = useRef({ speed: 0 }).current

  useFrame((_, dtRaw) => {
    const dt = Math.min(dtRaw, 0.05)
    const playing = state.status === 'playing'
    // The platter only turns while the audio element reports that it is playing.
    anim.speed = damp(anim.speed, playing ? 1 : 0, playing ? 3.2 : 2.2, dt)
    if (!reduced || playing) platter.rotation.y -= anim.speed * ((PLATTER_RPM * Math.PI * 2) / 60) * dt
    const engaged = playing || state.status === 'paused'
    const yaw = engaged ? TONEARM.outer + (TONEARM.inner - TONEARM.outer) * playback.progress() : TONEARM.rest
    const far = Math.abs(arm.rotation.y - yaw) > 0.02
    arm.rotation.x = damp(arm.rotation.x, far || state.status === 'paused' ? TONEARM.lift : 0, 9, dt)
    arm.rotation.y = reduced ? yaw : damp(arm.rotation.y, yaw, 2.6, dt)
  })

  return view === 'cabinet' ? <Target position={[-0.6, 0.82, -1.7]} size={[0.5, 0.2, 0.4]} onPick={() => onView('deck')} /> : null
}

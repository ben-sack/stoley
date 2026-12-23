'use client'
import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'

/** The amplifier's two needles follow the real signal level. Owns vu_needle_0 and vu_needle_1. */
export default function Meters({ zone, playback }: ZoneViewProps) {
  const { needles, rest } = useMemo(() => {
    const needles = [zone.node('vu_needle_0'), zone.node('vu_needle_1')]
    return { needles, rest: needles[0].rotation.z }
  }, [zone])
  const anim = useRef({ level: 0 }).current
  useFrame((_, dtRaw) => {
    anim.level = THREE.MathUtils.damp(anim.level, playback.level(), 9, Math.min(dtRaw, 0.05))
    needles.forEach((n, i) => { n.rotation.z = rest * (1 - anim.level * (i ? 1.55 : 1.7)) })
  })
  return null
}

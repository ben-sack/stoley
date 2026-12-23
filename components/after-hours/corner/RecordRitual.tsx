'use client'
import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { SLEEVE_IDS } from '@/lib/after-hours/content'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'
import { Target } from './Target'

const damp = THREE.MathUtils.damp

/** Choosing a record. Owns sleeve_*, tt_record (relative to the platter) and the record's label. Wave 1 task C replaces this. */
export default function RecordRitual({ zone, state, view, reduced, onSelect }: ZoneViewProps) {
  const { record, sleeves, base, label, blank } = useMemo(() => {
    const record = zone.node('tt_record'), sleeves = SLEEVE_IDS.map((id) => zone.node(`sleeve_${id}`))
    SLEEVE_IDS.forEach((id) => { zone.node(`cover_${id}`).castShadow = false })
    const label = zone.material('record_label') as THREE.MeshStandardMaterial | undefined
    return { record, sleeves, label, blank: label?.color.clone(), base: { recordY: record.position.y, sleeves: sleeves.map((s) => s.position.clone()) } }
  }, [zone])

  const anim = useRef({ shown: state.id, swap: 1 }).current
  const showLabel = (id: string) => {
    if (!label || !blank) return
    const cover = zone.textures[id] ?? null
    label.map = cover
    if (cover) label.color.set(0xffffff); else label.color.copy(blank)
    label.needsUpdate = true
  }

  useFrame((_, dtRaw) => {
    const dt = Math.min(dtRaw, 0.05)
    if (anim.shown !== state.id && anim.swap >= 1) anim.swap = 0
    if (anim.swap < 1) {
      const before = anim.swap
      anim.swap = reduced ? 1 : Math.min(1, anim.swap + dt / 0.9)
      if (before < 0.5 && anim.swap >= 0.5) { anim.shown = state.id; showLabel(state.id) }
      record.position.y = base.recordY + Math.sin(Math.PI * anim.swap) * 0.09
    }
    sleeves.forEach((s, i) => {
      const on = SLEEVE_IDS[i] === state.id ? 1 : 0
      s.position.y = damp(s.position.y, base.sleeves[i].y + on * 0.022, 7, dt)
      s.position.z = damp(s.position.z, base.sleeves[i].z + on * 0.022, 7, dt)
    })
  })

  return view === 'overview' ? null : <>{SLEEVE_IDS.map((id, i) => <Target key={id} name={`sleeve_${id}`} position={[-0.5 + (i - 2) * 0.345, 1.37, -1.93]} size={[0.33, 0.36, 0.08]} onPick={() => onSelect(id)} />)}</>
}

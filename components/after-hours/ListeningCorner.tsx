'use client'
import { useEffect } from 'react'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'
import RecordRitual from './corner/RecordRitual'
import Turntable from './corner/Turntable'
import Candle from './corner/Candle'
import Meters from './corner/Meters'
import LightRig from './corner/LightRig'
import { Target } from './corner/Target'

/** Puts the corner zone together. Each part below owns the nodes it moves; none reaches into another's. */
export default function ListeningCorner(p: ZoneViewProps) {
  useEffect(() => () => { document.body.style.cursor = '' }, [])
  return (
    <>
      <primitive object={p.zone.root} />
      <LightRig high={p.high} />
      <RecordRitual {...p} />
      <Turntable {...p} />
      <Meters {...p} />
      <Candle {...p} />
      {p.view === 'overview' && !p.free && <Target position={[-0.5, 0.95, -1.75]} size={[2.9, 1.5, 0.5]} onPick={() => p.onView('cabinet')} />}
    </>
  )
}

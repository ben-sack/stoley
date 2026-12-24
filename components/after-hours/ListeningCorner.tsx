'use client'
import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'
import { ChangePlayer } from '@/lib/after-hours/ritual/pov/player'
import Hands from './corner/Hands'
import RecordRitual from './corner/RecordRitual'
import Turntable from './corner/Turntable'
import Candle from './corner/Candle'
import Meters from './corner/Meters'
import LightRig from './corner/LightRig'
import { Target } from './corner/Target'

/** Puts the corner zone together. Each part below owns the nodes it moves; none reaches into another's. */
export default function ListeningCorner(p: ZoneViewProps) {
  useEffect(() => () => { document.body.style.cursor = '' }, [])
  // Walking about, a record chosen at the turntable is changed by one's own hands.
  const change = useMemo(() => (p.free ? new ChangePlayer() : null), [p.free])
  return (
    <>
      <primitive object={p.zone.root} />
      <LightRig high={p.high} />
      {change && <FirstPerson {...p} change={change} />}
      <RecordRitual {...p} change={change} />
      <Turntable {...p} change={change} />
      <Meters {...p} />
      <Candle {...p} />
      {p.view === 'overview' && !p.free && <Target position={[-0.5, 0.95, -1.75]} size={[2.9, 1.5, 0.5]} onPick={() => p.onView('cabinet')} />}
    </>
  )
}

/** The clock of the first-person change, and what of it is not a record, a sleeve or the arm: the eyes and the hands. */
function FirstPerson({ zone, playback, view, reduced, eyes, onChanging, change }: ZoneViewProps & { change: ChangePlayer }) {
  const platter = useMemo(() => zone.node('tt_platter'), [zone]), aspect = useThree((s) => s.size.width / s.size.height), last = useRef(platter.rotation.y)
  useEffect(() => { change.setAspect(aspect) }, [change, aspect])
  useEffect(() => () => { eyes.current = null }, [eyes])
  useEffect(() => {
    let was = false
    const tell = () => { const now = change.active && change.kind !== 'lower'; if (now !== was) { was = now; onChanging(now ? { skip: change.skip } : null) } }
    const off = change.subscribe(tell)
    return () => { off(); if (was) onChanging(null) }
  }, [change, onChanging])
  // before the turntable, the ritual and the camera, so that arm, record, hands and eyes always show the same moment
  useFrame((_, dt) => {
    const turned = platter.rotation.y - last.current
    last.current = platter.rotation.y
    change.advance(Math.min(dt, 0.1), turned); change.settle(playback.get().status, dt); eyes.current = change.eyes
  }, -3)
  return <Hands change={change} near={(view === 'deck' || view === 'cabinet') && !reduced} />
}

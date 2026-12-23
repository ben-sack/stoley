'use client'
import { useMemo } from 'react'
import { POOL_TABLE } from '@/lib/after-hours/scene-manifest'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'
import { useTimelineSlot } from '../debug'
import { PoolScene } from '../pool/PoolScene'

/** The balls and cue of the table in the back room. */
export default function PoolTable({ zone, view, reduced, pool }: ZoneViewProps) {
  const active = view === 'pool'
  const { balls, cue } = useMemo(() => ({ balls: pool.balls.map((b) => zone.node(`pool_ball_${b.id}`)), cue: zone.node('pool_cue') }), [zone, pool])
  useTimelineSlot(pool.player, active)
  return (
    <>
      <primitive object={zone.root} />
      <PoolScene game={pool} active={active} reduced={reduced} origin={POOL_TABLE} balls={balls} stick={cue} />
    </>
  )
}

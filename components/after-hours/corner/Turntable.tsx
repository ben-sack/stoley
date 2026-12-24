'use client'
import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { PLATTER_RPM, TONEARM } from '@/lib/after-hours/scene-manifest'
import type { ChangePlayer } from '@/lib/after-hours/ritual/pov/player'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'
import { Target } from './Target'

const damp = THREE.MathUtils.damp

/** Platter and tonearm, following the real state of the music. Owns tt_platter and tt_tonearm. While a hand is on the arm, `change` says where it is. */
export default function Turntable({ zone, state, playback, sound, view, reduced, onView, change }: ZoneViewProps & { change: ChangePlayer | null }) {
  const { platter, arm } = useMemo(() => {
    const arm = zone.node('tt_tonearm')
    arm.rotation.order = 'YXZ'
    return { platter: zone.node('tt_platter'), arm }
  }, [zone])
  const anim = useRef({ speed: 0, cued: '', down: false }).current

  useFrame((_, dtRaw) => {
    const dt = Math.min(dtRaw, 0.05)
    const playing = state.status === 'playing'
    if (playing) anim.cued = state.id
    else if (state.id !== anim.cued || state.status !== 'paused') anim.cued = ''
    // The platter only turns while the audio element reports that it is playing.
    anim.speed = damp(anim.speed, playing ? 1 : 0, playing ? 3.2 : 2.2, dt)
    if (!reduced || playing) platter.rotation.y -= anim.speed * ((PLATTER_RPM * Math.PI * 2) / 60) * dt
    const led = change?.arm
    if (led) {
      arm.rotation.x = led.x; arm.rotation.y = led.y
      if (change!.needleDown) { anim.cued = state.id; anim.down = true } // and its sound has been heard
      return
    }
    const engaged = anim.cued === state.id
    const yaw = engaged ? TONEARM.outer + (TONEARM.inner - TONEARM.outer) * playback.progress() : TONEARM.rest
    const far = Math.abs(arm.rotation.y - yaw) > 0.02
    const lift = (far && !reduced) || (engaged && !playing) ? TONEARM.lift : 0
    arm.rotation.x = reduced ? lift : damp(arm.rotation.x, lift, 18, dt)
    if (reduced || !far || arm.rotation.x < TONEARM.lift * 0.8) {
      arm.rotation.y = reduced ? yaw : damp(arm.rotation.y, yaw, engaged ? 4 : 9, dt)
    }
    // The needle is heard once, when it reaches the groove of a record that is playing.
    const down = engaged && playing && Math.abs(arm.rotation.y - yaw) < 0.02 && arm.rotation.x > TONEARM.lift * 0.1
    if (down && !anim.down && !reduced) sound.effects.play('needle-drop', { gain: 0.85 })
    if (down) anim.down = true
    else if (!engaged || arm.rotation.x < TONEARM.lift * 0.5) anim.down = false
  }, -2)

  return view === 'cabinet' ? <Target position={[-0.6, 0.82, -1.7]} size={[0.5, 0.2, 0.4]} onPick={() => onView('deck')} /> : null
}

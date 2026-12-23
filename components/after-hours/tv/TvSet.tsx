'use client'

import { useLayoutEffect, type ReactNode } from 'react'
import { createPortal, useFrame, type ThreeEvent } from '@react-three/fiber'
import { Quaternion, type Mesh, type Object3D } from 'three'
import type { V3 } from '../../../lib/after-hours/scene-manifest'
import type { Television } from '../../../lib/after-hours/tv/player'
import type { Control } from '../../../lib/after-hours/tv/timeline'
import { picture } from './picture'

type Props = {
  tv: Television
  position: V3
  screen: Mesh
  knobs: Record<Control, Object3D>
  children?: ReactNode
  reduced: boolean
  stats?: boolean
}
const controls: Control[] = ['power', 'channel', 'volume']

/** Mount the set under this group, or pass already mounted zone nodes with position [0,0,0].
 * Front is +Z. The screen owns the full UV square and sits just above the dark glass.
 * The knob origins are at the face centres. Their local +Z is the rotation axis.
 */
export function TvSet({ tv, position, screen, knobs, children, reduced, stats }: Props) {
  const { power, channel, volume } = knobs
  useLayoutEffect(() => tv.mount(false), [tv])
  useLayoutEffect(() => {
    tv.setReduced(reduced)
  }, [reduced, tv])
  useLayoutEffect(() => {
    const debug = window as Window & { __afterHoursTimeline?: unknown }
    if (stats) debug.__afterHoursTimeline = tv
    return () => {
      if (debug.__afterHoursTimeline === tv) delete debug.__afterHoursTimeline
    }
  }, [tv, stats])

  useLayoutEffect(() => {
    const tube = picture(tv)
    const original = screen.material
    const visible = screen.visible
    screen.material = tube.material
    const parts = { power, channel, volume }
    const rest = { power: power.quaternion.clone(), channel: channel.quaternion.clone(), volume: volume.quaternion.clone() }
    const delta = new Quaternion()
    const apply = () => {
      const { frame } = tv.get()
      screen.visible = frame.heat > 0
      for (const key of controls) {
        const rotation = frame.nodes[tv.names[key]].rotation!
        parts[key].quaternion.copy(rest[key]).multiply(delta.fromArray(rotation))
      }
    }
    apply()
    const off = tv.subscribe(apply)
    return () => {
      off()
      screen.material = original
      screen.visible = visible
      for (const key of controls) parts[key].quaternion.copy(rest[key])
      tube.dispose()
    }
  }, [screen, power, channel, volume, tv])
  useFrame((_, dt) => tv.advance(dt))

  const pick = (key: Control, e: ThreeEvent<MouseEvent>) => {
    if (e.delta > 8) return
    e.stopPropagation()
    // Use the parent's X axis so the sides don't swap as the dial rotates.
    const node = knobs[key]
    const x = node.parent!.worldToLocal(e.point.clone()).x - node.position.x
    const direction = x < 0 ? -1 : 1
    if (key === 'power') tv.toggle()
    if (key === 'channel') tv.step(direction)
    if (key === 'volume') tv.volume(Math.round(tv.settings().volume * 10 + direction) / 10)
  }
  return (
    <group position={position}>
      {children}
      {controls.map(key => createPortal(
        <mesh name={`tv-hit-${key}`} visible={false} onClick={e => pick(key, e)}>
          <sphereGeometry args={[0.035, 12, 8]} />
          <meshBasicMaterial />
        </mesh>, knobs[key],
      ))}
    </group>
  )
}

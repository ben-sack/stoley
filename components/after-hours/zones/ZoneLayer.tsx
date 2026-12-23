'use client'
import { Component, Suspense, useEffect, useState, useSyncExternalStore, type ReactNode } from 'react'
import { useLoader, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js'
import { REFLECTION } from '@/lib/after-hours/scene-manifest'
import type { ZoneId, ZoneViewProps } from '@/lib/after-hours/zones/types'
import { ZoneManager } from './loader'
import { ZONES } from './registry'

const IDS = Object.keys(ZONES) as ZoneId[]
const FIRST = IDS.filter((id) => ZONES[id].loadOn === 'first-view')
/** Once the required zones are in, how long the room waits for an optional first-view zone whose download has stalled. */
const STALL_MS = 20000

class ZoneBoundary extends Component<{ onError: (e: Error) => void; children: ReactNode }, { bad: boolean }> {
  state = { bad: false }
  static getDerivedStateFromError() { return { bad: true } }
  componentDidCatch(e: Error) { this.props.onError(e) }
  render() { return this.state.bad ? null : this.props.children }
}

type Props = Omit<ZoneViewProps, 'zone'> & { debug: boolean; onReady: () => void }

/** Owns zone loading: asks for zones, draws the ones that are ready, and reports when the first view is complete. */
export default function ZoneLayer({ debug, onReady, ...view }: Props) {
  const gl = useThree((s) => s.gl)
  const [zones] = useState(() => new ZoneManager(gl, ZONES))
  const states = useSyncExternalStore(zones.subscribe, zones.get, zones.get)
  const [lit, setLit] = useState(false)

  // First-view zones are asked for once: a failed one that came back later would pop into sight.
  useEffect(() => { FIRST.forEach((id) => void zones.load(id)); return () => zones.disposeAll() }, [zones])
  useEffect(() => { for (const id of IDS) if (ZONES[id].loadOn !== 'first-view' && ZONES[id].loadOn.includes(view.view)) void zones.load(id) }, [zones, view.view])
  useEffect(() => {
    if (!debug) return
    const w = window as unknown as Record<string, unknown>
    w.__afterHoursZones = { load: zones.load, dispose: zones.dispose, states: () => Object.fromEntries(Object.entries(zones.get()).map(([k, s]) => [k, s!.status])), memory: () => ({ ...gl.info.memory }) }
    return () => { delete w.__afterHoursZones }
  }, [debug, zones, gl])

  const broken = IDS.map((id) => ({ id, s: states[id] })).find(({ id, s }) => ZONES[id].required && s?.status === 'error')
  if (broken?.s?.status === 'error') throw broken.s.error // Experience falls back to the simple view

  const settled = (id: ZoneId) => states[id]?.status === 'ready' || states[id]?.status === 'error'
  const usable = lit && FIRST.filter((id) => ZONES[id].required).every(settled)
  const complete = usable && FIRST.every(settled)
  useEffect(() => { if (complete) onReady() }, [complete, onReady])
  useEffect(() => {
    if (!usable || complete) return
    const t = setTimeout(() => FIRST.forEach((id) => { if (zones.get()[id]?.status === 'loading') zones.fail(id, new Error('timed out')) }), STALL_MS)
    return () => clearTimeout(t)
  }, [usable, complete, zones])

  return (
    <>
      <Suspense fallback={null}><Reflection onLit={setLit} /></Suspense>
      {lit && IDS.map((id) => {
        const s = states[id]
        if (s?.status !== 'ready') return null
        const View = ZONES[id].View
        const el = View ? <View zone={s.zone} {...view} /> : <primitive object={s.zone.root} />
        return ZONES[id].required ? <group key={id}>{el}</group> : <ZoneBoundary key={id} onError={(e) => zones.fail(id, e)}>{el}</ZoneBoundary>
      })}
    </>
  )
}

/** The room's own reflections, shared by every zone. In its own Suspense so it downloads alongside the zones. */
function Reflection({ onLit }: { onLit: (lit: boolean) => void }) {
  const { gl, scene } = useThree()
  const hdr = useLoader(RGBELoader, REFLECTION)
  useEffect(() => {
    const pm = new THREE.PMREMGenerator(gl)
    const env = pm.fromEquirectangular(hdr)
    scene.environment = env.texture
    pm.dispose(); onLit(true)
    return () => { scene.environment = null; env.dispose(); onLit(false) }
  }, [hdr, gl, scene, onLit])
  return null
}

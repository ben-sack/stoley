'use client'
import { Component, Suspense, useEffect, useMemo, useState, useSyncExternalStore, type ReactNode } from 'react'
import { useLoader, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js'
import { REFLECTION } from '@/lib/after-hours/scene-manifest'
import type { ZoneId, ZoneState, ZoneViewProps } from '@/lib/after-hours/zones/types'
import { ZoneManager } from './loader'
import { ZONES } from './registry'

const IDS = Object.keys(ZONES) as ZoneId[]
const LATER = IDS.filter((id) => ZONES[id].loadOn !== 'first-view'), NEXT = LATER.filter((id) => ZONES[id].next)
const HEAD_START = 2500 // ms
const FIRST = IDS.filter((id) => ZONES[id].loadOn === 'first-view')
const wanted = (view: ZoneViewProps['view']) => IDS.filter((id) => ZONES[id].loadOn !== 'first-view' && ZONES[id].loadOn.includes(view))
/** How long to wait for an optional zone whose download has stalled: in the first view, once the required zones are in; later, from asking. */
const STALL_MS = 20000
/** Without its required zones and reflections there is no room. A slow line gets all the time it needs, but nothing arriving for STALL_MS ends it. */
const CHECK_MS = 1000

class ZoneBoundary extends Component<{ onError: (e: Error) => void; children: ReactNode }, { bad: boolean }> {
  state = { bad: false }
  static getDerivedStateFromError() { return { bad: true } }
  componentDidCatch(e: Error) { this.props.onError(e) }
  render() { return this.state.bad ? null : this.props.children }
}

export type ZoneStatus = Partial<Record<ZoneId, ZoneState['status']>>
type Props = Omit<ZoneViewProps, 'zone' | 'loaded'> & { debug: boolean; /** Fetch the on-demand zones as well, once the first view is there. */ everything: boolean; onReady: () => void; onZones: (s: ZoneStatus) => void }

/** Owns zone loading: asks for zones, draws the ones that are ready, and reports when the first view is complete. */
export default function ZoneLayer({ debug, everything, onReady, onZones, ...view }: Props) {
  const gl = useThree((s) => s.gl)
  const [zones] = useState(() => new ZoneManager(gl, ZONES))
  const states = useSyncExternalStore(zones.subscribe, zones.get, zones.get)
  const [lit, setLit] = useState(false), [stalled, setStalled] = useState(false)

  // First-view zones are asked for once: a failed one that came back later would pop into sight.
  useEffect(() => { FIRST.forEach((id) => void zones.load(id)); return () => zones.disposeAll() }, [zones])
  useEffect(() => {
    const ids = everything ? LATER : wanted(view.view)
    let on = true
    // what comes next goes ahead of the rest, but holds nobody up for long on a slow line
    if (everything) void Promise.race([Promise.all(NEXT.map(zones.load)), new Promise((f) => setTimeout(f, HEAD_START))]).then(() => { if (on) ids.forEach((id) => void zones.load(id)) })
    else ids.forEach((id) => void zones.load(id))
    const t = setTimeout(() => ids.forEach((id) => { if (zones.get()[id]?.status === 'loading') zones.fail(id, new Error('timed out')) }), STALL_MS)
    return () => { on = false; clearTimeout(t) }
  }, [zones, view.view, everything])
  useEffect(() => onZones(Object.fromEntries(Object.entries(states).map(([k, s]) => [k, s!.status]))), [states, onZones])
  const loaded = useMemo(() => new Set(IDS.filter((id) => states[id]?.status === 'ready')), [states])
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
  // Counted in checks, not on the clock, so that a frozen tab or a busy machine is not taken for a dead line.
  useEffect(() => {
    if (usable) return
    let quiet = 0, last = zones.arrived
    const t = setInterval(() => { if (zones.arrived !== last) { last = zones.arrived; quiet = 0 } else if (++quiet * CHECK_MS >= STALL_MS) setStalled(true) }, CHECK_MS)
    return () => clearInterval(t)
  }, [usable, zones])
  if (stalled && !usable) throw new Error('The room stopped loading') // same way out as above
  // a link straight to the table or the television opens with it in place
  const complete = usable && FIRST.every(settled) && wanted(view.view).every(settled)
  useEffect(() => { if (complete) { onReady(); NEXT.forEach((id) => void zones.load(id)) } }, [complete, onReady, zones])
  useEffect(() => {
    if (!usable || complete) return
    const t = setTimeout(() => FIRST.forEach((id) => { if (zones.get()[id]?.status === 'loading') zones.fail(id, new Error('timed out')) }), STALL_MS)
    return () => clearTimeout(t)
  }, [usable, complete, zones])

  return (
    <>
      <Suspense fallback={null}><Reflection onLit={setLit} alive={zones.alive} /></Suspense>
      {lit && IDS.map((id) => {
        const s = states[id]
        if (s?.status !== 'ready') return null
        const View = ZONES[id].View
        const el = View ? <View zone={s.zone} loaded={loaded} {...view} /> : <primitive object={s.zone.root} />
        return ZONES[id].required ? <group key={id}>{el}</group> : <ZoneBoundary key={id} onError={(e) => zones.fail(id, e)}>{el}</ZoneBoundary>
      })}
    </>
  )
}

/** The room's own reflections, shared by every zone. In its own Suspense so it downloads alongside the zones. */
function Reflection({ onLit, alive }: { onLit: (lit: boolean) => void; alive: () => void }) {
  const { gl, scene } = useThree()
  const hdr = useLoader(RGBELoader, REFLECTION, undefined, alive)
  useEffect(() => {
    const pm = new THREE.PMREMGenerator(gl)
    const env = pm.fromEquirectangular(hdr)
    scene.environment = env.texture
    pm.dispose(); onLit(true)
    return () => { scene.environment = null; env.dispose(); onLit(false) }
  }, [hdr, gl, scene, onLit])
  return null
}

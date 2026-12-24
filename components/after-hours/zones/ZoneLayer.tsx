'use client'
import { Component, Suspense, useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore, type ReactNode } from 'react'
import { useLoader, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js'
import { REFLECTION } from '@/lib/after-hours/scene-manifest'
import type { ZoneId, ZoneState, ZoneViewProps } from '@/lib/after-hours/zones/types'
import { CHECK_MS, Stalls } from '@/lib/after-hours/zones/stalls'
import { ZoneManager } from './loader'
import { QUEUE, ZONES } from './registry'

const IDS = Object.keys(ZONES) as ZoneId[]
const LATER = IDS.filter((id) => ZONES[id].loadOn !== 'first-view'), NEXT = LATER.filter((id) => ZONES[id].next)
const HEAD_START = 2500 // ms
const FIRST = IDS.filter((id) => ZONES[id].loadOn === 'first-view')
const wanted = (view: ZoneViewProps['view']) => IDS.filter((id) => ZONES[id].loadOn !== 'first-view' && ZONES[id].loadOn.includes(view))
/** Looks after the downloads among `ids` and hands over the dead ones. A slow line gets all the time it needs. Returns its own end. */
function watch(zones: ZoneManager, ids: ZoneId[], dead: (ids: ZoneId[]) => void) {
  const stalls = new Stalls<ZoneId>()
  const t = setInterval(() => { const d = stalls.look(ids.filter((id) => zones.get()[id]?.status === 'loading'), zones.arrived, zones.total); if (d.length) dead(d) }, CHECK_MS)
  return () => clearInterval(t)
}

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
    // the queue goes ahead of the rest, but the rest opens the back room, so it holds nobody up for long on a slow line
    const queue = async () => { for (const id of QUEUE) if (on) await zones.load(id) }
    if (everything) void Promise.race([queue(), new Promise((f) => setTimeout(f, HEAD_START))]).then(() => { if (on) ids.forEach((id) => { if (zones.get()[id]?.status !== 'error') void zones.load(id) }) }) // once in a pass is enough for what is not there
    else ids.forEach((id) => void zones.load(id))
    const end = watch(zones, ids, (dead) => dead.forEach((id) => zones.fail(id, new Error('timed out'))))
    return () => { on = false; end() }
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
  const light = useRef(0) // what has arrived of the reflections, which the room needs as much as its required zones
  useEffect(() => {
    if (usable) return
    const stalls = new Stalls<ZoneId | 'light'>(), need = FIRST.filter((id) => ZONES[id].required)
    const t = setInterval(() => {
      const open: (ZoneId | 'light')[] = need.filter((id) => zones.get()[id]?.status === 'loading'); if (!lit) open.push('light')
      if (stalls.look(open, (id) => (id === 'light' ? light.current : zones.arrived(id)), zones.total + light.current).length) setStalled(true)
    }, CHECK_MS)
    return () => clearInterval(t)
  }, [usable, lit, zones])
  if (stalled && !usable) throw new Error('The room stopped loading') // same way out as above
  // a link straight to the table or the television opens with it in place
  const complete = usable && FIRST.every(settled) && wanted(view.view).every(settled)
  useEffect(() => { if (complete) { onReady(); NEXT.forEach((id) => void zones.load(id)) } }, [complete, onReady, zones])
  useEffect(() => {
    if (!usable || complete) return
    return watch(zones, FIRST, (dead) => dead.forEach((id) => zones.fail(id, new Error('timed out'))))
  }, [usable, complete, zones])

  const arrived = useCallback(() => { light.current++ }, [])

  return (
    <>
      <Suspense fallback={null}><Reflection onLit={setLit} alive={arrived} /></Suspense>
      {lit && IDS.map((id) => {
        const s = states[id]
        const room = ZONES[id].within
        if (s?.status !== 'ready' || (room && states[room]?.status !== 'ready')) return null // nothing without what it stands in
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

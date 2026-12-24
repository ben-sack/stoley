'use client'
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { ITEMS, SLEEVE_IDS } from '@/lib/after-hours/content'
import { RitualPlayer } from '@/lib/after-hours/ritual/player'
import type { ChangePlayer } from '@/lib/after-hours/ritual/pov/player'
import { POV_SOUNDS } from '@/lib/after-hours/ritual/pov/sounds'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'
import { btn, NARROW } from '../Controls'
import { Target } from './Target'

function testLabel(side: string) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = 512
  const ctx = canvas.getContext('2d')!
  ctx.fillStyle = side === 'A' ? '#efdbb4' : '#c8d2bc'
  ctx.fillRect(0, 0, 512, 512)
  ctx.fillStyle = ctx.strokeStyle = '#241e19'
  ctx.lineWidth = 4
  ctx.beginPath()
  ctx.arc(256, 256, 230, 0, 2 * Math.PI)
  ctx.stroke()
  ctx.textAlign = 'center'
  ctx.font = 'bold 38px monospace'
  ctx.fillText('TEST PRESS', 256, 123)
  ctx.font = 'bold 132px sans-serif'
  ctx.fillText(side, 366, 302)
  ctx.font = 'bold 30px monospace'
  ctx.fillText('33 ⅓', 145, 265)
  ctx.fillText('SYNTHETIC LOOP', 256, 374)
  ctx.fillText('NOT STOLEY’S', 256, 411)
  const map = new THREE.CanvasTexture(canvas)
  map.colorSpace = THREE.SRGBColorSpace
  map.flipY = false
  return map
}

function bindLabels(zone: ZoneViewProps['zone']) {
  const cleanups = ITEMS.map(({ id, fixture }) => {
    const mesh = zone.node('label_' + id) as THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>
    const original = mesh.material
    const label = original.clone()
    const paper = fixture ? testLabel(id.slice(-1).toUpperCase()) : null
    label.map = paper ?? zone.textures[id]
    label.color.set(0xffffff)
    mesh.material = label
    mesh.castShadow = false
    return () => { mesh.material = original; label.dispose(); paper?.dispose() }
  })
  return () => cleanups.forEach((fn) => fn())
}

// A real button outside the aria-hidden canvas, in the same tab order as
// the other cabinet controls. Escape still belongs to camera navigation.
function skipControl(root: HTMLElement, players: { idle: () => boolean; skip: () => void; subscribe: (fn: () => void) => () => void }[], shortcut: boolean) {
  const all = () => players.forEach((p) => p.skip())
  const skip = document.createElement('button')
  skip.type = 'button'
  skip.className = btn + ' absolute left-4 top-20 bg-black/70 font-mono sm:left-6'
  skip.textContent = 'Skip change'
  if (shortcut) skip.setAttribute('aria-keyshortcuts', 'S')
  skip.onclick = all
  const key = (e: KeyboardEvent) => {
    if (shortcut && !e.metaKey && !e.ctrlKey && !e.altKey && e.key.toLowerCase() === 's') all()
  }
  const small = window.matchMedia(NARROW)
  const update = () => {
    const hidden = players.every((p) => p.idle()) || (small.matches && players.slice(1).some((p) => !p.idle())) // a narrow screen has it in the controls' own line
    if (hidden !== skip.hidden) skip.hidden = hidden
  }
  update()
  const offs = players.map((p) => p.subscribe(update))
  small.addEventListener('change', update)
  root.appendChild(skip)
  window.addEventListener('keydown', key)
  return () => { offs.forEach((off) => off()); small.removeEventListener('change', update); skip.remove(); window.removeEventListener('keydown', key) }
}

/** Loading change.mjs takes a moment on a slow line. Nobody waits longer than this for it: then the record changes as it does elsewhere. */
const PATIENCE = 4000 // ms

export default function RecordRitual({ zone, state, playback, sound, view, free, reduced, onSelect, change }: ZoneViewProps & { change: ChangePlayer | null }) {
  const canvas = useThree((s) => s.gl.domElement)
  const { player, platter, spindle, arm, targets } = useMemo(() => {
    const platter = zone.node('tt_platter')
    const player = new RitualPlayer(playback.get().id, platter.rotation.y)
    const targets = Object.keys(player.get().frame.nodes).map((name) => ({ name, node: zone.node(name) }))
    return { player, platter, spindle: zone.node('tt_record'), arm: zone.node('tt_tonearm'), targets }
  }, [zone, playback])
  const draw = useRef(() => {}), last = useRef(state)
  const [moves, setMoves] = useState<'none' | 'ready' | 'failed'>('none')

  useLayoutEffect(() => {
    const query = new URLSearchParams(window.location.search)
    const debug = window as Window & { __afterHoursTimeline?: RitualPlayer; __afterHoursChange?: ChangePlayer; __afterHoursNodes?: (names: string[]) => Record<string, unknown> }
    if (query.has('stats')) { debug.__afterHoursTimeline = player; if (change) debug.__afterHoursChange = change; debug.__afterHoursNodes = (names) => Object.fromEntries(names.map((n) => { const o = zone.node(n); return [n, { at: o.position.toArray(), yaw: o.rotation.y, visible: o.visible }] })) }
    const root = canvas.closest<HTMLElement>('[data-ready]')
    const remove = root && !query.has('bare') ? skipControl(root, [{ idle: () => player.get().status === 'idle', skip: player.skip, subscribe: player.subscribe }, ...(change ? [{ idle: () => !change.active, skip: change.skip, subscribe: change.subscribe }] : [])], !free) : null // walking about, S is a step back
    const unbind = bindLabels(zone)
    SLEEVE_IDS.forEach((id) => { zone.node('cover_' + id).castShadow = false })
    let previous: ReturnType<typeof player.get>['frame']['nodes'] = {}
    const write = () => {
      const { nodes: rest, motion } = player.get().frame, led = change?.nodes(motion.yaw), nodes = led ? { ...rest, ...led } : rest
      for (const { node, name } of targets) {
        const pose = nodes[name]
        if (previous[name] === pose) continue
        if (pose.position) node.position.fromArray(pose.position)
        if (pose.rotation) node.quaternion.fromArray(pose.rotation)
        node.visible = pose.visible ?? true
      }
      previous = nodes
    }
    write()
    draw.current = write
    const off = player.subscribe(write), offChange = change?.subscribe(write)
    const cue = ({ id, gain }: { id: string; gain: number }) => sound.effects.play(id, { gain })
    player.onCue = cue; if (change) change.onCue = cue
    return () => {
      player.onCue = null
      player.skip()
      if (change) { change.onCue = null; change.skip(); change.giveUp() }
      off(); offChange?.()
      remove?.()
      unbind()
      if (debug.__afterHoursTimeline === player) delete debug.__afterHoursTimeline
      if (debug.__afterHoursChange === change) delete debug.__afterHoursChange
      delete debug.__afterHoursNodes
    }
  }, [canvas, player, zone, targets, sound, free, change])

  // Walking about, a record chosen at the records or at the turntable is changed in first person. Outside ?move=free the ritual below does it, as it always has.
  const own = !!change && (view === 'deck' || view === 'cabinet')
  useEffect(() => {
    if (!change || !own || change.ready) return
    let on = true
    const late = setTimeout(() => { if (on && !change.ready) setMoves('failed') }, PATIENCE)
    import('@/art/after-hours/hands/pov/change.mjs').then((m) => { if (on) { change.setBuilders(m); setMoves('ready') } }, () => { if (on) setMoves('failed') })
    return () => { on = false; clearTimeout(late) }
  }, [change, own])
  useEffect(() => { if (own) sound.effects.prepare(POV_SOUNDS) }, [own, sound])
  // The music waits for the needle. Set before anybody can press Play here, and taken away with the visitor.
  useLayoutEffect(() => {
    if (!change || !own) return
    const wait = () => change.needle({ x: arm.rotation.x, y: arm.rotation.y }, reduced)
    playback.beforeSound = wait
    return () => { if (playback.beforeSound === wait) playback.beforeSound = null; change.skip(); change.giveUp() }
  }, [change, own, reduced, arm, playback])

  useLayoutEffect(() => {
    player.setReduced(reduced)
    const before = last.current
    last.current = state
    if (change && (before.id !== state.id || (before.status === 'loading' && state.status === 'paused'))) change.forget()
    if (change && own && !reduced && moves !== 'failed' && state.id !== player.get().goal) {
      if (!change.ready) { change.blocked = true; return }
      player.skip()
      const { goal, frame } = player.get()
      player.interrupt(state.id); player.skip() // the ritual already stands at the end; the change is shown over it
      return change.start(state.id, { from: goal, yaw: frame.motion.yaw, arm: { x: arm.rotation.x, y: arm.rotation.y } })
    }
    if (change?.blocked) change.giveUp()
    player.interrupt(state.id)
    if (state.status === 'loading' || state.status === 'playing' || state.status === 'paused') player.skip()
  }, [player, reduced, state, change, own, moves, arm])

  // Turntable updates first. Counter-rotate the common pivot on every
  // frame, even during coast-down and when holding a seek for a capture.
  useFrame((_, dt) => {
    spindle.quaternion.copy(platter.quaternion).invert()
    player.advance(dt, platter.rotation.y)
    if (change?.kind === 'change') draw.current()
  }, -1)

  return view !== 'cabinet' && view !== 'deck' ? null : <>{SLEEVE_IDS.map((id, i) => <Target key={id} name={`sleeve_${id}`} position={[-0.5 + (i - 2) * 0.345, 1.37, -1.93]} size={[0.33, 0.36, 0.08]} onPick={() => onSelect(id)} />)}</>
}

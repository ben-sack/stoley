'use client'
import { useLayoutEffect, useMemo } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { ITEMS, SLEEVE_IDS } from '@/lib/after-hours/content'
import { RitualPlayer } from '@/lib/after-hours/ritual/player'
import type { ZoneViewProps } from '@/lib/after-hours/zones/types'
import { btn } from '../Controls'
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
function skipControl(root: HTMLElement, player: RitualPlayer, shortcut: boolean) {
  const skip = document.createElement('button')
  skip.type = 'button'
  skip.className = btn + ' absolute left-4 top-20 bg-black/70 font-mono sm:left-6'
  skip.textContent = 'Skip change'
  if (shortcut) skip.setAttribute('aria-keyshortcuts', 'S')
  skip.onclick = player.skip
  const key = (e: KeyboardEvent) => {
    if (shortcut && !e.metaKey && !e.ctrlKey && !e.altKey && e.key.toLowerCase() === 's') player.skip()
  }
  const update = () => {
    const hidden = player.get().status === 'idle'
    if (hidden !== skip.hidden) skip.hidden = hidden
  }
  update()
  const off = player.subscribe(update)
  root.appendChild(skip)
  window.addEventListener('keydown', key)
  return () => { off(); skip.remove(); window.removeEventListener('keydown', key) }
}

export default function RecordRitual({ zone, state, playback, sound, view, free, reduced, onSelect }: ZoneViewProps) {
  const canvas = useThree((s) => s.gl.domElement)
  const { player, platter, spindle, targets } = useMemo(() => {
    const platter = zone.node('tt_platter')
    const player = new RitualPlayer(playback.get().id, platter.rotation.y)
    const targets = Object.keys(player.get().frame.nodes).map((name) => ({ name, node: zone.node(name) }))
    return { player, platter, spindle: zone.node('tt_record'), targets }
  }, [zone, playback])

  useLayoutEffect(() => {
    const query = new URLSearchParams(window.location.search)
    const debug = window as Window & { __afterHoursTimeline?: RitualPlayer }
    if (query.has('stats')) debug.__afterHoursTimeline = player
    const root = canvas.closest<HTMLElement>('[data-ready]')
    const remove = root && !query.has('bare') ? skipControl(root, player, !free) : null // walking about, S is a step back
    const unbind = bindLabels(zone)
    SLEEVE_IDS.forEach((id) => { zone.node('cover_' + id).castShadow = false })
    let previous: ReturnType<typeof player.get>['frame']['nodes'] = {}
    const write = () => {
      const { nodes } = player.get().frame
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
    const off = player.subscribe(write)
    player.onCue = ({ id, gain }) => sound.effects.play(id, { gain })
    return () => {
      player.onCue = null
      player.skip()
      off()
      remove?.()
      unbind()
      if (debug.__afterHoursTimeline === player) delete debug.__afterHoursTimeline
    }
  }, [canvas, player, zone, targets, sound, free])

  useLayoutEffect(() => {
    player.setReduced(reduced)
    player.interrupt(state.id)
    if (state.status === 'loading' || state.status === 'playing' || state.status === 'paused') player.skip()
  }, [player, reduced, state.id, state.status])

  // Turntable updates first. Counter-rotate the common pivot on every
  // frame, even during coast-down and when holding a seek for a capture.
  useFrame((_, dt) => {
    spindle.quaternion.copy(platter.quaternion).invert()
    player.advance(dt, platter.rotation.y)
  }, -1)

  return view !== 'cabinet' && view !== 'deck' ? null : <>{SLEEVE_IDS.map((id, i) => <Target key={id} name={`sleeve_${id}`} position={[-0.5 + (i - 2) * 0.345, 1.37, -1.93]} size={[0.33, 0.36, 0.08]} onPick={() => onSelect(id)} />)}</>
}

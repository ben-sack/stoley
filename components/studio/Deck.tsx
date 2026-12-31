import { useEffect, useLayoutEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as T from 'three'
import { buildChange, buildLift, LAID, buildNeedle, shelved } from '@/art/after-hours/hands/pov/change.mjs'
import { ChangePlayer } from '@/lib/after-hours/ritual/pov/player'
import { SLEEVE_IDS } from '@/lib/after-hours/content'
import { PLATTER_RPM, TONEARM } from '@/lib/after-hours/scene-manifest'
import { releases, type Release } from '../proto-a/content'
import type { StageProps } from '@/lib/studio/session'
import { frameHands, left, station, unit } from '@/lib/studio/views'
import { drawLabel } from './label'
import Arms, { type useSeat } from './Seat'

const speed = PLATTER_RPM * Math.PI / 30
const empty = ''
const createChange = () => new ChangePlayer({
  buildNeedle,
  buildLift,
  buildChange: (o, d) => {
    const place = (s: { id: string; slotX: number | null }) => ({ ...s, slotX: s.slotX === null ? null : s.slotX + station.shelf })
    const change = buildChange({ ...o, from: o.from?.id ? place(o.from) : null, to: place(o.to), carry: true }, d), { carry } = change
    const start = change.steps.find(s => s.name === 'sleeve-and-record-out')!.start
    return { ...change, at(time) {
      const frame = change.at(time)
      frame.eyes = frameHands(frame.eyes, frame.step, time - start, o.aspect ?? 1.6, carry ? carry.start - start : undefined, carry ? carry.takes * .95 : undefined)
      return frame
    } }
  },
})

const lerp = (a: number, b: number, t: number) => a + (b - a) * t
const lean = new T.Quaternion(), rest = new T.Quaternion(), aside = new T.Vector3(1, 0, 0)

const warm = new T.Color(1.06, .93, .74)
type Print = T.Mesh<T.BufferGeometry, T.MeshStandardMaterial>
function bind(root: T.Group, panel: HTMLElement, invalidate: () => void) {
  const node = (n: string) => root.getObjectByName(n)!
  const arm = node('tt_tonearm'), platter = node('tt_platter'), spindle = node('tt_record')
  arm.rotation.order = 'YXZ'
  spindle.children.forEach(o => { if (o.name.startsWith('record_')) o.visible = false })
  // The HTML catalogue already owns these images. Keep one GPU texture
  // per occupied sleeve and retire it when the artwork changes.
  const art = new Map<string, HTMLImageElement>()
  panel.querySelectorAll('ol img').forEach(img => {
    if (img instanceof HTMLImageElement) art.set(img.getAttribute('src')!, img)
  })
  const slots = SLEEVE_IDS.map((id, i) => {
    const sleeve = node('sleeve_' + id), cover = node('cover_' + id) as Print
    const disc = node('record_' + id), label = node('label_' + id) as Print
    // Packed labels sample one palette pixel. Project the printed label
    // across the face in local XZ, preserving the centre hole.
    const geo = label.geometry
    geo.computeBoundingBox()
    const { min, max } = geo.boundingBox!
    const pos = geo.attributes.position
    const uv = new T.BufferAttribute(new Float32Array(pos.count * 2), 2)
    for (let j = 0; j < pos.count; j++) {
      uv.setXY(j, (pos.getX(j) - min.x) / (max.x - min.x), (pos.getZ(j) - min.z) / (max.z - min.z))
    }
    geo.setAttribute('uv', uv)
    const home = shelved(-.5 + station.shelf + (i - 2) * .345)
    const paper = new T.MeshStandardMaterial({ roughness: 1, side: T.DoubleSide })
    const previous = [cover.material, label.material]
    const print = paper.clone()
    cover.material = paper
    label.material = print
    label.receiveShadow = false // the wide lamp's shadow map draws fine stripes on it
    const slot = {
      id, sleeve, cover, home, disc, release: releases.find(r => r.id === id)!,
      print(r: Release) {
        slot.release = r
        paper.map?.dispose()
        paper.map = null
        const stamp = (img: HTMLImageElement | null) => drawLabel(r, img, panel).then(canvas => {
          if (slot.release !== r || label.material !== print) return
          print.map?.dispose()
          const map = print.map = new T.CanvasTexture(canvas)
          map.colorSpace = T.SRGBColorSpace
          map.flipY = false
          map.anisotropy = 8
          print.needsUpdate = true
          invalidate()
        })
        if (!r.cover) void stamp(null)
        else {
          const img = art.get(r.cover) ?? new Image()
          img.loading = 'eager'
          if (!img.getAttribute('src')) img.src = r.cover
          const map = paper.map = new T.Texture(img)
          map.colorSpace = T.SRGBColorSpace
          map.flipY = false
          map.anisotropy = 8
          void img.decode().then(() => {
            if (paper.map === map) { map.needsUpdate = true; invalidate(); void stamp(img) }
          }).catch(() => {
            if (paper.map === map) {
              map.dispose()
              paper.map = null
              paper.needsUpdate = true
              invalidate()
            }
          })
        }
        // As warm and as dull as in the still: the live lamps are cooler
        // than the picture lamp that lights the wall round them.
        paper.color.set(r.cover ? 0xffffff : 0xe9dec7).multiply(warm)
        paper.needsUpdate = true
      },
      dispose() { [cover.material, label.material] = previous; paper.map?.dispose(); paper.map = null; paper.dispose(); print.map?.dispose(); print.dispose() },
    }
    slot.print(slot.release)
    return slot
  })
  // Rotate the rest of the catalogue through spare sleeves. Never replace
  // the artwork on the disc being lifted from the platter.
  let current: typeof slots[number] | undefined
  // How fast the platter goes: a motor and a brake, not a switch.
  let yaw = 0, pace = 0
  return {
    arm, slots,
    select(release: Release, change: ChangePlayer, animate: boolean) {
      if (current?.release === release) return
      const next = slots.find(s => s.release === release) ?? slots.find(s => s.id === release.id && s !== current)
        ?? (current === slots[2] ? slots[1] : slots[2])
      if (next.release !== release) next.print(release)
      change.forget()
      if (animate) change.start(next.id, { from: current?.id ?? empty, yaw, arm: { x: arm.rotation.x, y: arm.rotation.y } })
      else change.skip()
      current = next
      yaw = LAID
    },
    /** `cued`: the platter turns already, the music is about to start. `up`: how far each sleeve comes out towards one. `gone`: how far one has left the shelf. */
    draw(change: ChangePlayer, dt: number, playing: boolean, cued: boolean, progress: number, up: number[], gone: number) {
      const runs = Number(playing || cued)
      pace = Math.abs(runs - pace) < .01 ? runs : pace + (runs - pace) * (1 - Math.exp(-dt * 5))
      const turn = -speed * dt * pace
      change.advance(dt, turn)
      change.settle(playing ? 'playing' : cued ? 'loading' : 'paused', dt)
      // The hand owns the tonearm only during an actual change or cue.
      const lead = change.arm
      arm.rotation.x = lead?.x ?? 0
      arm.rotation.y = lead?.y ?? (playing ? TONEARM.outer + (TONEARM.inner - TONEARM.outer) * unit(progress) : 0)
      if (!change.active || change.needleDown) {
        platter.rotation.y += turn
        spindle.rotation.y = -platter.rotation.y
        yaw = (yaw + turn) % (2 * Math.PI)
      }
      const poses = change.nodes(yaw)
      for (const [i, slot] of Array.from(slots.entries())) {
        const { sleeve, cover, disc } = slot
        const pose_ = poses?.[sleeve.name], jacket = pose_ ?? slot.home
        sleeve.position.fromArray(jacket.position!)
        // On the shelf the wide lamp's shadow map only draws fine stripes.
        cover.receiveShadow = jacket.position![2] > slot.home.position![2] + .01
        sleeve.position.x += station.x
        sleeve.quaternion.fromArray(jacket.rotation!)
        if (pose_ && gone) {
          // Left in the middle of a change: it goes back while the hands go.
          for (const k of ['x', 'y', 'z'] as const) sleeve.position[k] = lerp(sleeve.position[k], slot.home.position!['xyz'.indexOf(k)] + (k === 'x' ? station.x : 0), unit(gone * 1.4))
          sleeve.quaternion.slerp(rest.fromArray(slot.home.rotation!), unit(gone * 1.4))
        } else if (!pose_ && up[i]) {
          // Lifted off the ledge by its top edge, and tipped a little back.
          sleeve.position.y += .018 * up[i]
          sleeve.position.z += .03 * up[i]
          sleeve.quaternion.premultiply(lean.setFromAxisAngle(aside, .05 * up[i]))
        }
        const pose = poses?.[disc.name]
        disc.visible = pose ? pose.visible !== false && gone < .5 : slot === current
        if (!disc.visible) continue
        if (pose) {
          disc.position.fromArray(pose.position!)
          disc.quaternion.fromArray(pose.rotation!)
        } else {
          disc.position.set(0, 0, 0)
          disc.rotation.set(0, yaw, 0)
        }
      }
      return pace > 0
    },
    dispose() { slots.forEach(s => s.dispose()) },
  }
}

export default function Deck({ root, session, release, wanted, playing, calm, active, keys, hands }: StageProps & { root: T.Group; hands: ReturnType<typeof useSeat> }) {
  const change = useMemo(createChange, [])
  const size = useThree(s => s.size)
  const gl = useThree(s => s.gl)
  const invalidate = useThree(s => s.invalidate)
  const binding = useRef<ReturnType<typeof bind>>()
  const started = useRef(false)
  // Play sends his hand to the needle, and the music starts once it is down.
  // Seconds since then; a player that never starts gives the arm back.
  const asked = useRef(false), waits = useRef(-1)
  const turning = useRef(false)
  useLayoutEffect(() => {
    const deck = binding.current = bind(root, session.panel, invalidate)
    const auto = gl.shadowMap.autoUpdate
    gl.shadowMap.autoUpdate = false
    session.change = change
    session.lift = () => {
      const { path, transport } = session
      if (change.active || !transport.playing && !transport.cued || path.listen < .9 || path.keys > .1) return false
      const { x, y } = deck.arm.rotation
      if (y > TONEARM.outer * .5) return false
      void change.lift({ x, y }).then(session.halt)
      return true
    }
    const off = change.subscribe(() => {
      session.setBusy(change.active)
      gl.shadowMap.needsUpdate = true
      invalidate()
    })
    const debug = window as Window & { __studioChange?: ChangePlayer }
    if (new URLSearchParams(location.search).has('stats')) debug.__studioChange = change
    return () => {
      gl.shadowMap.autoUpdate = auto
      off(); change.forget(); change.skip(); deck.dispose()
      delete debug.__studioChange
      delete session.change
      delete session.lift
    }
  }, [root, change, session, gl, invalidate])

  useLayoutEffect(() => change.setAspect(size.width / size.height), [change, size])
  useLayoutEffect(() => {
    const deck = binding.current!
    const animate = active && !calm && session.path.listen > .9 && session.path.keys < .1
    if (!animate) change.skip()
    if (release) deck.select(release, change, animate)
    if (wanted && !asked.current) {
      if (animate) {
        waits.current = 0
        void change.needle(deck.arm.rotation).then(() => session.lowered())
      } else session.lowered()
    }
    asked.current = wanted
    if (!wanted && waits.current >= 0 && !playing) {
      change.forget()
      if (change.kind === 'needle') change.skip()
      change.settle('ready', 0)
    }
    if (playing || !wanted) waits.current = -1
    if (playing && !started.current && animate) void change.needle(deck.arm.rotation)
    if (!playing && started.current) {
      change.forget()
      if (change.kind === 'needle') change.skip()
      change.settle('ready', 0)
    }
    started.current = playing
    gl.shadowMap.needsUpdate = true
    invalidate()
  }, [active, release, wanted, playing, calm, session, change, gl, invalidate])
  // The sleeve under the pointer comes out a little.
  const up = useMemo(() => SLEEVE_IDS.map(() => 0), [])
  const over = useRef(-1)
  useFrame((_, delta) => {
    const { playing, progress } = session.transport
    if (!active || document.hidden) return
    const { path } = session, dt = Math.min(delta, .05)
    let stirs = false
    up.forEach((was, i) => {
      const to = Number(over.current === i && !change.active && path.keys < .3)
      const next = calm ? to : was + (to - was) * (1 - Math.exp(-dt * 9))
      up[i] = Math.abs(to - next) < .002 ? to : next
      if (up[i] !== was) stirs = true
    })
    if (stirs) { invalidate(); gl.shadowMap.needsUpdate = true }
    const moving = playing && started.current
    if (waits.current >= 0 && change.needleDown && (waits.current += dt) > 8) waits.current = -1
    const cued = session.transport.cued = waits.current >= 0 && change.kind !== 'change'
    if (change.status === 'playing' || moving || cued || turning.current) {
      gl.shadowMap.needsUpdate = true
      invalidate()
    } else if (!change.active && change.needleDown) {
      // A paused provider can leave the needle down briefly before settling.
      invalidate()
    } else if (!gl.shadowMap.needsUpdate) return
    // A cached provider may report playback one frame before the canvas
    // commits it. Let needle() read the parked arm before following progress.
    // Go up to the shelf first, then the hands come into the picture.
    const later = change.active && change.kind !== 'lower' && session.eyes !== 'hands'
    turning.current = binding.current!.draw(change, later ? 0 : dt, moving, cued, progress, up, left.deck(path))
  }, -2)
  const here = () => !change.active && session.path.listen > .9 && session.path.keys < .1
  const canvas = gl.domElement
  const point = (i: number, name = '') => {
    over.current = i
    canvas.parentElement!.closest<HTMLElement>('.world')!.dataset.name = name
    invalidate()
  }
  const deck = useMemo(() => root.getObjectByName('tt_platter')!.getWorldPosition(new T.Vector3()), [root])
  return <>
    {!calm && <Arms {...{ hands, root, session, keys, active, calm, change }} />}
    <mesh position={[deck.x, deck.y + .03, deck.z]}
      onPointerOver={e => { if (e.pointerType === 'mouse' && here()) point(-1, session.transport.playing || session.transport.cued ? 'Stop' : 'Play') }}
      onPointerOut={() => { if (over.current < 0) point(-1) }}
      onClick={e => { if (e.delta < 6 && here()) { point(-1); session.toggle() } }}>
      <boxGeometry args={[.4, .1, .34]} />
      <meshBasicMaterial visible={false} />
    </mesh>
    {SLEEVE_IDS.map((id, i) => <mesh key={id} position={[-.5 + station.x + station.shelf + (i - 2) * .345, 1.37, -1.93]}
      onPointerOver={e => { if (e.pointerType === 'mouse' && here()) point(i, binding.current!.slots[i].release.title) }}
      onPointerOut={() => { if (over.current === i) point(-1) }}
      onClick={e => {
        if (e.delta < 6 && here()) {
          point(-1)
          session.select(binding.current!.slots[i].release)
        }
      }}>
      <boxGeometry args={[.32, .33, .06]} />
      <meshBasicMaterial visible={false} />
    </mesh>)}
  </>
}

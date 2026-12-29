'use client'
import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { VIEWS, type V3, type ViewName } from '@/lib/after-hours/scene-manifest'
import type { Playback } from '@/lib/after-hours/playback'
import { FEEL } from '@/lib/after-hours/free/config'
import { beside, middle, thingOf, type Thing } from '@/lib/after-hours/free/things'
import { Walker, wheelPx, type FreeHooks, type Keys } from '@/lib/after-hours/free/walker'
import type { EyesRef } from '@/lib/after-hours/zones/types'

/** Moving to the eyes of an interaction and back to one's own, seconds. */
const GLIDE = 0.6

interface Props {
  reduced: boolean
  /** Every zone that can be seen from inside the room has loaded or failed. */
  open: boolean
  /** The back room failed: nobody may walk into the emptiness. */
  lost: boolean
  /** How many zones are there: each new one is drawn once out of sight, so that turning towards it does not stall. */
  zones: number
  /** Opens the room at one of its views, from the address. */
  start: ViewName
  playback: Playback
  hooks: FreeHooks
  eyes: EyesRef
  stats: boolean
  onWalker: (w: Walker | null) => void
  /** The visitor has found out how to move. */
  onMoved: () => void
  /** Everything is there, and has been drawn once. */
  onWarm: () => void
}

const CODES: Record<string, Partial<Keys>> = {
  KeyW: { ahead: 1 }, ArrowUp: { ahead: 1 }, KeyS: { ahead: -1 }, ArrowDown: { ahead: -1 }, KeyA: { side: -1 }, KeyD: { side: 1 }, ArrowLeft: { turn: 1 }, ArrowRight: { turn: -1 },
}
const typing = (t: EventTarget | null) => t instanceof HTMLElement && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.getAttribute('role') === 'slider')
const pressable = (t: Element | null) => !!t?.closest('button, a[href], input, select, textarea, summary, [role=button]')
const RECORD = middle(thingOf('deck')!)

/**
 * ?move=free: the room through somebody's eyes. Only inputs, camera and label live here; lib/after-hours/free/walker.ts does the walking.
 * While a thing is in use, clicks belong to the thing, as with the fixed views.
 */
export default function FreeRig({ reduced, open, lost, zones, start, playback, hooks, eyes, stats, onWalker, onMoved, onWarm }: Props) {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera
  const el = useThree((s) => s.gl.domElement), scene = useThree((s) => s.scene)
  const width = useThree((s) => s.size.width), height = useThree((s) => s.size.height), aspect = width / height
  const walker = useMemo(() => { const w = new Walker(aspect, hooks); w.setGate(true); return w }, []) // eslint-disable-line react-hooks/exhaustive-deps -- one person per visit
  const coarse = useMemo(() => matchMedia('(pointer: coarse)').matches, [])
  const r = useRef({ pointer: { x: 0, y: 0, over: false }, dragging: false, warm: -1, shown: null as Thing | null, tick: 0, sound: 0, ray: new THREE.Vector3(),
    run: null as number | null, k: 1, from: { p: new THREE.Vector3(), q: new THREE.Quaternion(), fov: 40 }, own: new THREE.Vector3() }).current

  useEffect(() => { walker.setAspect(aspect, beside(width, height)) }, [walker, aspect, width, height])
  useEffect(() => { onWalker(walker); return () => onWalker(null) }, [walker, onWalker])
  useEffect(() => { const t = start === 'overview' ? null : thingOf(start); if (t) walker.startAt(t) }, [walker, start])
  useEffect(() => { walker.setReduced(reduced) }, [walker, reduced])
  useEffect(() => { if (lost) walker.shutGate() }, [walker, lost])
  useEffect(() => { const far = camera.far; camera.far = 20; camera.updateProjectionMatrix(); return () => { camera.far = far; camera.updateProjectionMatrix() } }, [camera])
  // The first sight of the back room must not stall: draw everything once, seen or not, before anybody can get there.
  useEffect(() => { r.warm = 3 }, [open, zones, r])
  useEffect(() => {
    if (!stats) return
    const w = window as unknown as Record<string, unknown>
    w.__afterHoursFree = walker
    // where a spot in the room is on the page, for tests that click on it: a thing's id, or x and z on the floor
    w.__afterHoursSpot = (at: string | [number, number]) => {
      const m = typeof at === 'string' ? middle(walker.things.find((t) => t.id === at)!) : [at[0], 0, at[1]], v = new THREE.Vector3(m[0], m[1], m[2]).project(camera), b = el.getBoundingClientRect()
      return [b.left + ((v.x + 1) / 2) * b.width, b.top + ((1 - v.y) / 2) * b.height]
    }
    w.__afterHoursOpacity = (name: string) => { let m: THREE.Material | null = null; scene.getObjectByName(name)?.traverse((o) => { m ??= ((o as THREE.Mesh).material as THREE.Material) ?? null }); return m && (m as THREE.Material).opacity }
    return () => { delete w.__afterHoursFree; delete w.__afterHoursSpot; delete w.__afterHoursOpacity }
  }, [walker, stats, camera, el, scene])

  // the label at whatever can be used. Outside the canvas, so that it is read out too
  const label = useMemo(() => {
    const d = document.createElement('div')
    d.setAttribute('role', 'status'); d.dataset.cue = ''
    d.style.cssText = 'position:absolute;left:0;top:0;pointer-events:none;padding:5px 11px;border-radius:999px;font-size:13px;white-space:nowrap;color:#F6ECDA;background:#14100dd9;border:1px solid #C0A17A66;opacity:0;transition:opacity .18s'
    return d
  }, [])
  useEffect(() => { const root = el.closest<HTMLElement>('[data-ready]'); root?.appendChild(label); return () => { label.remove(); document.body.style.cursor = '' } }, [el, label])

  const ray = useMemo(() => (x: number, y: number): V3 => {
    const b = el.getBoundingClientRect()
    r.ray.set(((x - b.left) / b.width) * 2 - 1, 1 - ((y - b.top) / b.height) * 2, 0.5).unproject(camera).sub(camera.position).normalize()
    return r.ray.toArray() as V3
  }, [camera, el, r])

  useEffect(() => {
    const fingers = new Map<number, { x: number; y: number }>()
    let from = { x: 0, y: 0 }, moved = 0, wide = 0, slop = FEEL.click.slop
    const apart = () => { const [a, b] = Array.from(fingers.values()); return Math.hypot(a.x - b.x, a.y - b.y) }
    const using = () => walker.get().mode === 'focus'
    const down = (e: PointerEvent) => {
      if (e.button) return
      fingers.set(e.pointerId, { x: e.clientX, y: e.clientY })
      if (fingers.size === 2) { r.dragging = false; wide = apart(); walker.pinchStart(); return }
      if (using()) return
      slop = e.pointerType === 'mouse' ? FEEL.click.slop : FEEL.click.slopTouch
      r.dragging = true; moved = 0; from = { x: e.clientX, y: e.clientY }
      el.setPointerCapture(e.pointerId)
    }
    const move = (e: PointerEvent) => {
      r.pointer = { x: e.clientX, y: e.clientY, over: e.pointerType === 'mouse' }
      const f = fingers.get(e.pointerId)
      if (!f) return // the mouse alone never moves the view
      const dx = e.clientX - f.x, dy = e.clientY - f.y
      f.x = e.clientX; f.y = e.clientY
      if (fingers.size === 2) { const d = apart(); walker.pinch(d - wide); wide = d; return }
      if (!r.dragging) return
      const before = moved
      moved = Math.max(moved, Math.hypot(e.clientX - from.x, e.clientY - from.y))
      if (moved < slop) return
      // dragging right turns right, dragging up looks up. The first steps up to the slop count too
      const k = ((camera.fov * Math.PI) / 180 / el.clientHeight) * FEEL.look.gain, first = before < slop
      walker.turn(-(first ? e.clientX - from.x : dx) * k, -(first ? e.clientY - from.y : dy) * k); onMoved()
    }
    const up = (e: PointerEvent) => {
      const pinching = fingers.size === 2
      fingers.delete(e.pointerId)
      if (pinching) { walker.pinchEnd(); r.dragging = false; return }
      if (!r.dragging) return
      r.dragging = false
      if (e.type !== 'pointerup' || moved >= slop) return
      const seen = walker.see(ray(e.clientX, e.clientY))
      if (seen && (seen.kind === 'thing' || e.pointerType === 'mouse')) onMoved()
      // Steering a walk with a finger is a struggle: on glass, only things take you somewhere
      if (seen?.kind === 'thing') walker.use(seen.thing); else if (seen && e.pointerType === 'mouse') walker.walkTo([seen.at[0], seen.at[2]])
    }
    const leave = () => { r.pointer.over = false }

    let last = -Infinity
    const wheel = (e: WheelEvent) => {
      if (e.target !== el && !(e.target instanceof Element && e.target.closest('[data-book]'))) { if (e.ctrlKey) e.preventDefault(); return } // panels, lists and sliders scroll themselves; only the browser's zoom is off
      e.preventDefault()
      walker.wheel(wheelPx(e), (e.timeStamp - last) / 1000); last = e.timeStamp; onMoved()
    }
    const zoom = (e: Event) => e.preventDefault() // Safari's own pinch events

    const held = new Set<string>()
    const send = () => { const k: Keys = { ahead: 0, side: 0, turn: 0 }; held.forEach((c) => { const p = CODES[c]; k.ahead += p.ahead ?? 0; k.side += p.side ?? 0; k.turn += p.turn ?? 0 }); walker.setKeys(k) }
    const keydown = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || typing(e.target)) return
      if (using() && walker.get().thing?.opens.kind === 'book' && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) return
      if (CODES[e.code]) { e.preventDefault(); if (!held.has(e.code)) { held.add(e.code); send(); onMoved() } return }
      if (e.key === 'Enter' && !e.repeat && !pressable(document.activeElement)) { const t = walker.near(); if (t) { e.preventDefault(); walker.use(t); onMoved() } }
    }
    const keyup = (e: KeyboardEvent) => { if (held.delete(e.code)) send() }
    const blur = () => { if (held.size) { held.clear(); send() } }

    const touch = el.style.touchAction, scroll = document.documentElement.style.overscrollBehavior
    el.style.touchAction = 'none'; document.documentElement.style.overscrollBehavior = 'none'
    const off = new AbortController(), o = { signal: off.signal }
    el.addEventListener('pointerdown', down, o); el.addEventListener('pointermove', move, o); el.addEventListener('pointerup', up, o); el.addEventListener('pointercancel', up, o); el.addEventListener('pointerleave', leave, o)
    window.addEventListener('wheel', wheel, { ...o, passive: false }); window.addEventListener('gesturestart', zoom, { ...o, passive: false }); window.addEventListener('gesturechange', zoom, { ...o, passive: false })
    window.addEventListener('keydown', keydown, o); window.addEventListener('keyup', keyup, o); window.addEventListener('blur', blur, o)
    return () => { off.abort(); el.style.touchAction = touch; document.documentElement.style.overscrollBehavior = scroll; el.style.cursor = '' }
  }, [camera, el, onMoved, r, ray, walker])

  useFrame((_, dt) => {
    walker.step(Math.min(dt, 0.1))
    const { mode } = walker.get(), b = el.getBoundingClientRect(), { x, y, over } = r.pointer
    const p = walker.pose()
    const lent = eyes.current
    if ((lent?.run ?? null) !== r.run) { r.run = lent?.run ?? null; r.k = reduced ? 1 : 0; r.from.p.copy(camera.position); r.from.q.copy(camera.quaternion); r.from.fov = camera.fov }
    camera.position.set(p.x, p.eye, p.z); camera.rotation.set(p.pitch, p.yaw, 0, 'YXZ')
    if (lent || r.k < 1) {
      // somebody else's eyes, or the way there or back. The lens is not shifted at any of these places
      r.k = Math.min(1, r.k + dt / GLIDE); const k = r.k * r.k * r.k * (10 - 15 * r.k + 6 * r.k * r.k)
      if (lent) { camera.position.set(...lent.position); camera.lookAt(...lent.target) }
      p.fov = r.from.fov + ((lent ? lent.fov : p.fov) - r.from.fov) * k
      camera.position.lerpVectors(r.from.p, r.own.copy(camera.position), k); camera.quaternion.slerpQuaternions(r.from.q, camera.quaternion.clone(), k)
    }
    // asked of the camera itself: a new window size or picture quality makes the canvas work it out afresh, without the shift
    const lens = camera.projectionMatrix.elements
    if (Math.abs(camera.fov - p.fov) > 1e-3 || Math.abs(lens[8] + p.shift[0]) > 1e-6 || Math.abs(lens[9] + p.shift[1]) > 1e-6) {
      camera.fov = p.fov; camera.updateProjectionMatrix()
      // a shifted lens: the picture moves aside for a panel without anything in it leaning
      camera.projectionMatrix.elements[8] = -p.shift[0]; camera.projectionMatrix.elements[9] = -p.shift[1]
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert()
    }

    if (r.warm > 0) {
      if (r.warm === 3) scene.traverse((o) => { if ((o as THREE.Mesh).isMesh && o.frustumCulled) { o.frustumCulled = false; o.userData.warm = true } })
      if (--r.warm === 0) { scene.traverse((o) => { if (o.userData.warm) { o.frustumCulled = true; delete o.userData.warm } }); if (open) { walker.setGate(false); onWarm() } }
    }

    // a tenth of a second is quick enough for the label and the level
    if ((r.tick += dt) > 0.08) {
      r.tick = 0
      const { near, far, low } = FEEL.sound, d = Math.hypot(p.x - RECORD[0], p.z - RECORD[2]), level = VIEWS.cabinet.room + (low - VIEWS.cabinet.room) * Math.min(1, Math.max(0, (d - near) / (far - near)))
      if (Math.abs(level - r.sound) > 0.01) { r.sound = level; playback.setRoom(level) }
      const seen = mode === 'free' && over && !r.dragging ? walker.see(ray(x, y)) : null, hovered = seen?.kind === 'thing' ? seen.thing : null
      const close = mode === 'free' && !r.dragging ? walker.near() : null, thing = hovered ?? close
      if (mode !== 'focus') el.style.cursor = r.dragging ? 'grabbing' : hovered ? 'pointer' : 'grab'; else el.style.cursor = ''
      if (thing !== r.shown) { r.shown = thing; label.style.opacity = thing ? '1' : '0'; if (thing) label.textContent = thing.label + (thing === close && !coarse ? '  ↵' : ''); if (thing === close && thing) label.setAttribute('aria-label', `${thing.label}. Press Enter to use it.`); else label.removeAttribute('aria-label') }
    }
    if (r.shown) {
      // under a poster, so that it does not cover what it names; just above everything else
      const m = middle(r.shown), { z0, z1 } = r.shown.boxes[0]
      m[1] = r.shown.opens.kind === 'poster' ? z0 - 0.07 : z1 + 0.07
      const v = r.ray.set(m[0], m[1], m[2]).project(camera), w = label.offsetWidth, h = label.offsetHeight
      if (v.z < 1) {
        const lx = ((v.x + 1) / 2) * b.width - w / 2, ly = ((1 - v.y) / 2) * b.height - h / 2
        label.style.transform = `translate(${Math.round(Math.min(b.width - w - 12, Math.max(12, lx)))}px,${Math.round(Math.min(b.height - h - 104, Math.max(130, ly)))}px)`
      }
    }
  })
  return null
}

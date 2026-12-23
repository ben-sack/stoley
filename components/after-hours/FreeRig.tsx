'use client'
import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { VIEWS, type V3, type ViewName } from '@/lib/after-hours/scene-manifest'
import type { Playback } from '@/lib/after-hours/playback'
import { FEEL } from '@/lib/after-hours/free/config'
import { beside, middle, thingOf, type Thing } from '@/lib/after-hours/free/things'
import { Walker, wheelPx, type FreeHooks, type Keys } from '@/lib/after-hours/free/walker'

interface Props {
  reduced: boolean
  /** `follow`: the view goes with the mouse without pressing. Dragging always works. */
  look: 'follow' | 'drag'
  /** Every zone that can be seen from inside the room has loaded or failed. */
  open: boolean
  /** Opens the room at one of its views, from the address. */
  start: ViewName
  playback: Playback
  hooks: FreeHooks
  stats: boolean
  onWalker: (w: Walker | null) => void
  /** The visitor has found out how to move. */
  onMoved: () => void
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
export default function FreeRig({ reduced, look, open, start, playback, hooks, stats, onWalker, onMoved }: Props) {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera
  const el = useThree((s) => s.gl.domElement), scene = useThree((s) => s.scene)
  const width = useThree((s) => s.size.width), height = useThree((s) => s.size.height), aspect = width / height
  const walker = useMemo(() => { const w = new Walker(aspect, hooks); w.setGate(true); return w }, []) // eslint-disable-line react-hooks/exhaustive-deps -- one person per visit
  const coarse = useMemo(() => matchMedia('(pointer: coarse)').matches, [])
  const r = useRef({ pointer: { x: 0, y: 0, over: false }, dragging: false, wake: null as { x: number; y: number } | null, warm: -1, shift: [0, 0] as [number, number], shown: null as Thing | null, tick: 0, sound: 0, ray: new THREE.Vector3() }).current

  useEffect(() => { walker.setAspect(aspect, beside(width, height)) }, [walker, aspect, width, height])
  useEffect(() => { onWalker(walker); return () => onWalker(null) }, [walker, onWalker])
  useEffect(() => { const t = start === 'overview' ? null : thingOf(start); if (t) walker.startAt(t) }, [walker, start])
  useEffect(() => { walker.setReduced(reduced) }, [walker, reduced])
  useEffect(() => { const far = camera.far; camera.far = 20; camera.updateProjectionMatrix(); return () => { camera.far = far; camera.updateProjectionMatrix() } }, [camera])
  // The first sight of the back room must not stall: draw everything once, seen or not, before anybody can get there.
  useEffect(() => { if (open && r.warm < 0) r.warm = 3 }, [open, r])
  useEffect(() => {
    if (!stats) return
    const w = window as unknown as Record<string, unknown>
    w.__afterHoursFree = walker
    // where a spot in the room is on the page, for tests that click on it: a thing's id, or x and z on the floor
    w.__afterHoursSpot = (at: string | [number, number]) => {
      const m = typeof at === 'string' ? middle(walker.things.find((t) => t.id === at)!) : [at[0], 0, at[1]], v = new THREE.Vector3(m[0], m[1], m[2]).project(camera), b = el.getBoundingClientRect()
      return [b.left + ((v.x + 1) / 2) * b.width, b.top + ((1 - v.y) / 2) * b.height]
    }
    return () => { delete w.__afterHoursFree; delete w.__afterHoursSpot }
  }, [walker, stats, camera, el])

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
    let from = { x: 0, y: 0 }, moved = 0, wide = 0
    const apart = () => { const [a, b] = Array.from(fingers.values()); return Math.hypot(a.x - b.x, a.y - b.y) }
    const using = () => walker.get().mode === 'focus'
    // Looking with the mouse stops, and starts again only when it has really moved.
    const rest = () => { walker.rest(); r.wake = null }
    const down = (e: PointerEvent) => {
      if (e.button) return
      rest()
      fingers.set(e.pointerId, { x: e.clientX, y: e.clientY })
      if (fingers.size === 2) { r.dragging = false; wide = apart(); walker.pinchStart(); return }
      if (using()) return
      r.dragging = true; moved = 0; from = { x: e.clientX, y: e.clientY }
      el.setPointerCapture(e.pointerId)
    }
    const move = (e: PointerEvent) => {
      r.pointer = { x: e.clientX, y: e.clientY, over: e.pointerType === 'mouse' }
      const f = fingers.get(e.pointerId)
      if (!f) {
        if (look !== 'follow' || e.pointerType !== 'mouse' || using()) return
        r.wake ??= { x: e.clientX, y: e.clientY }
        if (r.wake.x !== -1 && Math.hypot(e.clientX - r.wake.x, e.clientY - r.wake.y) < FEEL.pointer.wake) return
        r.wake = { x: -1, y: -1 }
        const b = el.getBoundingClientRect()
        walker.point(((e.clientX - b.left) / b.width) * 2 - 1, ((e.clientY - b.top) / b.height) * 2 - 1)
        return
      }
      const dx = e.clientX - f.x, dy = e.clientY - f.y
      f.x = e.clientX; f.y = e.clientY
      if (fingers.size === 2) { const d = apart(); walker.pinch(d - wide); wide = d; return }
      if (!r.dragging) return
      const before = moved
      moved = Math.max(moved, Math.hypot(e.clientX - from.x, e.clientY - from.y))
      if (moved < FEEL.click.slop) return
      // dragging right turns right, dragging up looks up. The first steps up to the slop count too
      const k = ((camera.fov * Math.PI) / 180 / el.clientHeight) * FEEL.look.gain, first = before < FEEL.click.slop
      walker.turn(-(first ? e.clientX - from.x : dx) * k, -(first ? e.clientY - from.y : dy) * k); onMoved()
    }
    const up = (e: PointerEvent) => {
      const pinching = fingers.size === 2
      fingers.delete(e.pointerId)
      if (pinching) { walker.pinchEnd(); r.dragging = false; return }
      if (!r.dragging) return
      r.dragging = false
      if (e.type !== 'pointerup' || moved >= FEEL.click.slop) return
      const seen = walker.see(ray(e.clientX, e.clientY))
      if (seen) onMoved()
      if (seen?.kind === 'thing') walker.use(seen.thing); else if (seen) walker.walkTo([seen.at[0], seen.at[2]])
    }
    const leave = () => { r.pointer.over = false; rest() } // onto a button or a panel, or out of the window

    let last = -Infinity
    const wheel = (e: WheelEvent) => {
      if (e.target !== el) { if (e.ctrlKey) e.preventDefault(); return } // panels, lists and sliders scroll themselves; only the browser's zoom is off
      e.preventDefault()
      walker.wheel(wheelPx(e), (e.timeStamp - last) / 1000); last = e.timeStamp; onMoved()
    }
    const zoom = (e: Event) => e.preventDefault() // Safari's own pinch events

    const held = new Set<string>()
    const send = () => { const k: Keys = { ahead: 0, side: 0, turn: 0 }; held.forEach((c) => { const p = CODES[c]; k.ahead += p.ahead ?? 0; k.side += p.side ?? 0; k.turn += p.turn ?? 0 }); walker.setKeys(k) }
    const keydown = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || typing(e.target)) return
      if (e.code.startsWith('Arrow') || e.key === 'Tab') rest() // somebody steers with the keyboard: a mouse lying about must not turn them
      if (CODES[e.code]) { e.preventDefault(); if (!held.has(e.code)) { held.add(e.code); send(); onMoved() } return }
      if (e.key === 'Enter' && !e.repeat && !pressable(document.activeElement)) { const t = walker.near(); if (t) { e.preventDefault(); walker.use(t); onMoved() } }
    }
    const keyup = (e: KeyboardEvent) => { if (held.delete(e.code)) send() }
    const blur = () => { rest(); if (held.size) { held.clear(); send() } }

    const touch = el.style.touchAction, scroll = document.documentElement.style.overscrollBehavior
    el.style.touchAction = 'none'; document.documentElement.style.overscrollBehavior = 'none'
    const off = new AbortController(), o = { signal: off.signal }
    el.addEventListener('pointerdown', down, o); el.addEventListener('pointermove', move, o); el.addEventListener('pointerup', up, o); el.addEventListener('pointercancel', up, o); el.addEventListener('pointerleave', leave, o)
    window.addEventListener('wheel', wheel, { ...o, passive: false }); window.addEventListener('gesturestart', zoom, { ...o, passive: false }); window.addEventListener('gesturechange', zoom, { ...o, passive: false })
    window.addEventListener('keydown', keydown, o); window.addEventListener('keyup', keyup, o); window.addEventListener('blur', blur, o)
    return () => { off.abort(); el.style.touchAction = touch; document.documentElement.style.overscrollBehavior = scroll; el.style.cursor = '' }
  }, [camera, el, look, onMoved, r, ray, walker])

  useFrame((_, dt) => {
    walker.step(Math.min(dt, 0.1))
    const { mode } = walker.get(), b = el.getBoundingClientRect(), { x, y, over } = r.pointer
    const p = walker.pose(false, over ? [((x - b.left) / b.width) * 2 - 1, ((y - b.top) / b.height) * 2 - 1] : [0, 0])
    camera.position.set(p.x, p.eye, p.z); camera.rotation.set(p.pitch, p.yaw, 0, 'YXZ')
    if (Math.abs(camera.fov - p.fov) > 1e-3 || r.shift[0] !== p.shift[0] || r.shift[1] !== p.shift[1]) {
      camera.fov = p.fov; camera.updateProjectionMatrix(); r.shift = p.shift
      // a shifted lens: the picture moves aside for a panel without anything in it leaning
      camera.projectionMatrix.elements[8] = -p.shift[0]; camera.projectionMatrix.elements[9] = -p.shift[1]
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert()
    }

    if (r.warm > 0) {
      if (r.warm === 3) scene.traverse((o) => { if ((o as THREE.Mesh).isMesh && o.frustumCulled) { o.frustumCulled = false; o.userData.warm = true } })
      if (--r.warm === 0) { scene.traverse((o) => { if (o.userData.warm) { o.frustumCulled = true; delete o.userData.warm } }); walker.setGate(false) }
    }

    // every frame: the turn has to stop the moment the mouse is on something
    const seen = mode === 'free' && over && !r.dragging ? walker.see(ray(x, y)) : null, hovered = seen?.kind === 'thing' ? seen.thing : null
    const l = r.shown && over ? label.getBoundingClientRect() : null, onLabel = !!l && x >= l.left && x <= l.right && y >= l.top && y <= l.bottom
    walker.hold(onLabel ? 0 : hovered ? walker.shareOver(hovered) : 1)
    // a tenth of a second is quick enough for the label and the level
    if ((r.tick += dt) > 0.08) {
      r.tick = 0
      const { near, far, low } = FEEL.sound, d = Math.hypot(p.x - RECORD[0], p.z - RECORD[2]), level = VIEWS.cabinet.room + (low - VIEWS.cabinet.room) * Math.min(1, Math.max(0, (d - near) / (far - near)))
      if (Math.abs(level - r.sound) > 0.01) { r.sound = level; playback.setRoom(level) }
      const close = mode === 'free' && !r.dragging ? walker.near() : null, thing = hovered ?? close
      if (mode !== 'focus') el.style.cursor = r.dragging ? 'grabbing' : hovered ? 'pointer' : look === 'follow' ? 'default' : 'grab'; else el.style.cursor = ''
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

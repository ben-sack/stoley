'use client'
import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { VIEWS, viewFor, type ViewName } from '@/lib/after-hours/scene-manifest'
import { plan, poseOf, straight, type EndViews, type Stop, type Walk } from '@/lib/after-hours/walk'

const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2)
const NAMES = Object.keys(VIEWS) as ViewName[]
const GLIDE = 1.7 // s, between the views of the corner

interface Props {
  view: ViewName; reduced: boolean
  /** The view's zone is still loading: wait where it cannot be seen yet. */
  wait: boolean
  /** Goes up by one each time the visitor asks to skip the way there. */
  skips: number
  onWalking: (walking: boolean) => void
}

/** Authored moves between clear viewpoints, plus a few degrees of look-around. No free roaming. lib/after-hours/walk.ts has the routes. */
export default function CameraRig({ view, reduced, wait, skips, onWalking }: Props) {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera
  const el = useThree((s) => s.gl.domElement)
  const aspect = useThree((s) => s.size.width / s.size.height)
  const views = useMemo(() => Object.fromEntries(NAMES.map((n) => [n, viewFor(n, aspect)])) as EndViews, [aspect])
  const r = useRef({
    t: 1, first: true, view: null as ViewName | null, walk: null as Walk | null, speed: 1, cut: false, skips, stops: [] as Stop[],
    look: new THREE.Vector2(), want: new THREE.Vector2(), p: new THREE.Vector3(), g: new THREE.Vector3(), fov: 40,
    p0: new THREE.Vector3(), g0: new THREE.Vector3(), f0: 40, p1: new THREE.Vector3(), g1: new THREE.Vector3(), f1: 40,
    eye: new THREE.Vector3(), dir: new THREE.Vector3(), right: new THREE.Vector3(),
  }).current

  useEffect(() => {
    const v = views[view]
    const from: Stop[] = r.t < 1 ? (r.walk ? r.walk.between(r.t) : r.stops) : [r.view ?? view]
    const moved = r.view !== view
    r.view = view
    r.p1.fromArray(v.position); r.g1.fromArray(v.target); r.f1 = v.fov
    r.p0.copy(r.p); r.g0.copy(r.g); r.f0 = r.fov
    r.stops = Array.from(new Set([...from, view])); r.speed = 1; r.cut = reduced
    if (r.first) { r.first = false; r.t = 1; r.walk = null }
    else if (!moved && r.t >= 1 && !r.walk) r.t = r.p.distanceTo(r.p1) < 0.01 ? 1 : 0 // the window changed shape
    else {
      r.t = 0
      const start = { ...poseOf({ position: r.p.toArray(), target: r.g.toArray(), fov: r.fov }), position: r.p.toArray() }
      r.walk = straight(from, view) || from.every((s) => s === view) ? null : plan(start, from, view, views)
    }
    if (r.t >= 1) { r.p.copy(r.p1); r.g.copy(r.g1); r.fov = r.f1; r.walk = null; onWalking(false) } else onWalking(true)
  }, [view, views, reduced, r, onWalking])

  useEffect(() => {
    const move = (e: PointerEvent) => {
      const b = el.getBoundingClientRect()
      r.want.set(((e.clientX - b.left) / b.width) * 2 - 1, ((e.clientY - b.top) / b.height) * 2 - 1)
    }
    const leave = () => r.want.set(0, 0)
    el.addEventListener('pointermove', move); el.addEventListener('pointerleave', leave)
    return () => { el.removeEventListener('pointermove', move); el.removeEventListener('pointerleave', leave) }
  }, [el, r])

  useFrame((_, dtRaw) => {
    const dt = Math.min(dtRaw, 0.05)
    if (r.skips !== skips) { r.skips = skips; r.cut = true }
    if (r.t < 1) {
      if (r.cut && !wait) r.t = 1
      else if (r.cut && reduced) { /* a cut waits at the old view */ }
      else if (r.walk) {
        // slow down before the gate rather than stop dead, and pick up again when the zone is there
        const go = wait ? THREE.MathUtils.clamp(((r.walk.gate ?? 0) - r.t) * 8, 0, 1) : 1
        r.speed = wait ? Math.min(r.speed, go) : THREE.MathUtils.damp(r.speed, 1, 5, dt)
        r.t = Math.min(1, r.t + (dt / r.walk.duration) * r.speed)
        const { position, yaw, pitch, fov } = r.walk.at(r.t)
        r.p.fromArray(position); r.fov = fov
        r.g.set(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch)).multiplyScalar(3).add(r.p)
      } else {
        r.t = Math.min(1, r.t + dt / GLIDE)
        const k = ease(r.t)
        r.p.lerpVectors(r.p0, r.p1, k); r.g.lerpVectors(r.g0, r.g1, k); r.fov = THREE.MathUtils.lerp(r.f0, r.f1, k)
      }
      if (r.t >= 1) { r.p.copy(r.p1); r.g.copy(r.g1); r.fov = r.f1; r.walk = null; onWalking(false) }
    }
    const k = 1 - Math.exp(-dt * 3.5)
    if (reduced) r.look.set(0, 0)
    else r.look.lerp(r.want, k)
    r.dir.subVectors(r.g, r.p)
    const d = r.dir.length()
    r.right.crossVectors(r.dir, camera.up).normalize()
    r.eye.copy(r.g).addScaledVector(r.right, r.look.x * d * 0.075)
    r.eye.y -= r.look.y * d * 0.04
    camera.position.copy(r.p)
    camera.lookAt(r.eye)
    if (camera.fov !== r.fov) { camera.fov = r.fov; camera.updateProjectionMatrix() }
  })
  return null
}

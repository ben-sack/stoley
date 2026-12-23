'use client'
import { useEffect, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { VIEWS, type ViewName } from '@/lib/after-hours/scene-manifest'

const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2)

/** Straight authored moves between clear viewpoints, plus a few degrees of look-around. No free roaming. */
export default function CameraRig({ view, reduced }: { view: ViewName; reduced: boolean }) {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera
  const el = useThree((s) => s.gl.domElement)
  const tall = useThree((s) => s.size.width / s.size.height < 0.9)
  const r = useRef({
    t: 1, first: true, look: new THREE.Vector2(), want: new THREE.Vector2(),
    p: new THREE.Vector3(), g: new THREE.Vector3(), fov: 40,
    p0: new THREE.Vector3(), g0: new THREE.Vector3(), f0: 40, p1: new THREE.Vector3(), g1: new THREE.Vector3(), f1: 40,
    eye: new THREE.Vector3(), dir: new THREE.Vector3(), right: new THREE.Vector3(),
  }).current

  useEffect(() => {
    const v = VIEWS[view][tall ? 'tall' : 'wide']
    r.p1.fromArray(v.position); r.g1.fromArray(v.target); r.f1 = v.fov
    if (r.first || reduced) { r.p.copy(r.p1); r.g.copy(r.g1); r.fov = r.f1; r.t = 1; r.first = false } else { r.t = 0 }
    r.p0.copy(r.p); r.g0.copy(r.g); r.f0 = r.fov
  }, [view, tall, reduced, r])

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
    if (r.t < 1) {
      r.t = Math.min(1, r.t + dt / 1.7)
      const k = ease(r.t)
      r.p.lerpVectors(r.p0, r.p1, k); r.g.lerpVectors(r.g0, r.g1, k); r.fov = THREE.MathUtils.lerp(r.f0, r.f1, k)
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

import { useEffect } from 'react'
import { useThree } from '@react-three/fiber'
import * as T from 'three'
import type { Session } from '@/lib/studio/session'

// Drag to look round, click something to walk up to it, or the floor to
// stand somewhere else. A mouse that only passes over never moves the view.
export default function Explore({ session, on }: { session: Session; on: boolean }) {
  const get = useThree(s => s.get)
  const { look } = session
  useEffect(() => {
    if (!on) return
    const { invalidate } = get()
    const canvas = get().gl.domElement
    const events = new AbortController(), options = { signal: events.signal }
    const ray = new T.Raycaster(), point = new T.Vector2(), at = new T.Vector3(), floor = new T.Plane(new T.Vector3(0, 1, 0))
    let held: { id: number; x: number; y: number; far: number; turns: boolean } | undefined
    const aim = (e: PointerEvent) => {
      const b = canvas.getBoundingClientRect()
      ray.setFromCamera(point.set(2 * (e.clientX - b.left) / b.width - 1, 1 - 2 * (e.clientY - b.top) / b.height), get().camera)
      return look.hit(ray.ray.origin.toArray(), ray.ray.direction.toArray())
    }
    const over = (id: string | null) => {
      canvas.style.cursor = held?.turns ? 'var(--cur-turning)' : id && id !== look.spot ? 'var(--cur-press)' : 'var(--cur-turn)'
      session.marks?.forEach((el, name) => el.toggleAttribute('data-over', name === id))
    }
    canvas.addEventListener('pointerdown', e => {
      if (e.button || !e.isPrimary) return
      held = { id: e.pointerId, x: e.clientX, y: e.clientY, far: 0, turns: false }
    }, options)
    canvas.addEventListener('pointermove', e => {
      if (!held || held.id !== e.pointerId) { if (e.pointerType === 'mouse') over(aim(e)); return }
      const dx = e.clientX - held.x, dy = e.clientY - held.y, touch = e.pointerType !== 'mouse'
      if (!held.turns) {
        if (Math.hypot(dx, dy) < (touch ? 10 : 5)) return
        // Up and down belongs to the page.
        if (touch && Math.abs(dy) > Math.abs(dx)) { held = undefined; return }
        held.turns = true
        canvas.setPointerCapture(e.pointerId)
        over(null)
      }
      held.x = e.clientX
      held.y = e.clientY
      const k = (get().camera as T.PerspectiveCamera).fov * Math.PI / 180 / canvas.clientHeight * 1.6
      look.drag(dx * k, touch ? 0 : -dy * k)
      invalidate()
    }, options)
    canvas.addEventListener('pointerup', e => {
      const was = held
      held = undefined
      if (!was || was.id !== e.pointerId) return
      const id = aim(e)
      if (was.turns) return over(id)
      if (id && id !== look.spot) look.visit(id)
      else if (look.spot) { if (!id) look.visit(null) }
      else if (e.pointerType === 'mouse' && ray.ray.intersectPlane(floor, at) && at.z > -2 && at.x < 2.7) look.walk(at.x, at.z)
      invalidate()
    }, options)
    canvas.addEventListener('pointercancel', () => { held = undefined }, options)
    addEventListener('keydown', e => {
      if ((e.target as Element).closest?.('input, textarea, dialog') || e.altKey || e.metaKey || e.ctrlKey) return
      const way = e.key === 'ArrowLeft' ? -1 : e.key === 'ArrowRight' ? 1 : 0
      if (!way) return
      e.preventDefault()
      look.drag(way * .3, 0)
      invalidate()
    }, options)
    const off = look.subscribe(() => invalidate())
    return () => { off(); events.abort(); canvas.style.cursor = '' }
  }, [on, session, look, get])
  return null
}

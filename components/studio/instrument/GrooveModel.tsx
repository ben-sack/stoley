import { useLayoutEffect, useRef } from 'react'
import { useThree } from '@react-three/fiber'
import type { Object3D } from 'three'
import type { Groove } from '@/lib/studio/groove/player'
import { knobs, type Knob } from '@/lib/studio/groove/state'
import { bindModel } from './model'
import type { Finger } from '../Seat'

type Props = {
  groove: Groove
  root: Object3D
  interactive?: boolean
  finger?: Finger
  onDraggingChange?: (active: boolean) => void
}

// Accept the loader's already-placed root or a standalone GLTF scene.
// Capture at the canvas before camera controls. The page can also check
// groove.dragging.current synchronously, including outside the canvas.
export function GrooveModel({ groove, root, interactive = true, finger, onDraggingChange }: Props) {
  const get = useThree(s => s.get)
  // Keep the instanced batches and display texture across trips to Make.
  const binding = useRef<ReturnType<typeof bindModel>>()
  useLayoutEffect(() => {
    const { scene, invalidate } = get()
    const box = root.getObjectByName('stoley01')
    if (!box) return
    const standalone = !root.parent
    if (standalone) scene.add(root)
    const model = binding.current = bindModel(box, groove, invalidate, finger)
    return () => {
      binding.current = undefined
      model.dispose()
      if (standalone) scene.remove(root)
    }
  }, [root, groove, get, finger])

  useLayoutEffect(() => groove.onAim(name => finger?.hover(name ? binding.current?.control(name) : undefined)), [groove, finger])

  useLayoutEffect(() => {
    const model = binding.current!
    if (!interactive || !model) return
    const canvas = get().gl.domElement
    const events = new AbortController()
    const options = { signal: events.signal, capture: true, passive: false }
    let focus: Knob | undefined
    let drag: { id: number; knob: Knob; y: number; value: number } | undefined
    function hit(e: { clientX: number; clientY: number }) {
      const bounds = canvas.getBoundingClientRect()
      return model.hit(get().camera, 2 * (e.clientX - bounds.left) / bounds.width - 1,
        1 - 2 * (e.clientY - bounds.top) / bounds.height)
    }
    function end() {
      if (!drag) return
      const id = drag.id
      drag = undefined
      if (canvas.hasPointerCapture(id)) canvas.releasePointerCapture(id)
      groove.dragging.current = false
      onDraggingChange?.(false)
    }
    function down(e: PointerEvent) {
      if (drag || !e.isPrimary || e.button !== 0) return
      const name = hit(e)
      focus = undefined
      if (!name) return
      e.stopImmediatePropagation()
      e.preventDefault()
      const [kind, row, step] = name.split('_')
      if (kind === 'knob') {
        const knob = focus = name.slice(5) as Knob
        drag = { id: e.pointerId, knob, y: e.clientY, value: groove.get().settings.values[knob] }
        canvas.setPointerCapture(e.pointerId)
        groove.dragging.current = true
        onDraggingChange?.(true)
      } else if (kind === 'mute') groove.change({ mute: +row })
      else if (kind === 'pad') groove.change({ pad: +row, step: +step })
      else if (name === 'transport_play') groove.play()
      else if (name === 'transport_stop') groove.stop()
    }
    let over: string | undefined
    function move(e: PointerEvent) {
      if (!drag && e.pointerType === 'mouse') {
        const name = hit(e)
        if (name !== over) {
          over = name
          canvas.style.cursor = !name ? '' : name.startsWith('knob') ? 'var(--cur-knob, ns-resize)' : 'var(--cur-press, pointer)'
          finger?.hover(name ? model!.control(name) : undefined)
        }
      }
      if (!drag || drag.id !== e.pointerId) return
      e.stopImmediatePropagation()
      const { knob, value, y } = drag
      const [min, max] = knobs[knob]
      groove.change({ knob, value: value + (y - e.clientY) * (max - min) / 150 })
    }
    function up(e: PointerEvent) {
      if (drag?.id === e.pointerId) {
        e.stopImmediatePropagation()
        end()
      }
    }
    function wheel(e: WheelEvent) {
      if (!focus || drag || e.ctrlKey || hit(e) !== 'knob_' + focus) return
      e.stopImmediatePropagation()
      e.preventDefault()
      groove.change({ knob: focus, value: groove.get().settings.values[focus] - Math.sign(e.deltaY) })
    }
    function blur() { focus = undefined; end() }
    canvas.addEventListener('pointerdown', down, options)
    canvas.addEventListener('pointermove', move, options)
    canvas.addEventListener('pointerup', up, options)
    canvas.addEventListener('pointercancel', up, options)
    canvas.addEventListener('lostpointercapture', up, options)
    canvas.addEventListener('touchstart', e => {
      if (drag || hit(e.changedTouches[0])?.startsWith('knob_')) e.preventDefault()
    }, options)
    canvas.addEventListener('wheel', wheel, options)
    window.addEventListener('blur', blur, options)
    window.addEventListener('pointerdown', e => { if (e.target !== canvas) blur() }, options)
    window.addEventListener('focusin', e => { if (e.target !== canvas) blur() }, options)
    return () => {
      events.abort()
      canvas.style.cursor = ''
      end()
    }
  }, [root, groove, get, interactive, finger, onDraggingChange])
  return null
}

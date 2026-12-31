import { useEffect, useLayoutEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as T from 'three'
import type { Keys } from '@/lib/studio/keys'
import type { SceneData } from '@/lib/studio/session'
import type { Finger } from './Seat'

const LOW = 36, COUNT = 49

// All the keys are one mesh. Each vertex knows its note, and the key turns
// about the hinge at its back end in the vertex shader.
function bind(mesh: T.Mesh, data: NonNullable<SceneData['keys']>) {
  const down = { value: new Float32Array(COUNT) }
  const original = mesh.material as T.MeshStandardMaterial
  const material = original.clone()
  // The hinge is given in the room; the vertices are in the mesh's frame.
  const back = new T.Matrix4().copy(mesh.matrixWorld).invert()
  const hinge = { value: new T.Vector3().fromArray(data.hinge[0]).applyMatrix4(back) }
  const axis = { value: new T.Vector3().fromArray(data.axis).transformDirection(back) }
  material.onBeforeCompile = shader => {
    Object.assign(shader.uniforms, { keyDown: down, keyHinge: hinge, keyAxis: axis })
    shader.vertexShader = 'attribute float _key;\nuniform float keyDown[' + COUNT + '];\nuniform vec3 keyHinge, keyAxis;\nvec3 keyTurn(vec3 v) {\n  float a = keyDown[int(_key + .5) - ' + LOW + '];\n  return v * cos(a) + cross(keyAxis, v) * sin(a) + keyAxis * dot(keyAxis, v) * (1. - cos(a));\n}\n' + shader.vertexShader
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nobjectNormal = keyTurn(objectNormal);')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed = keyHinge + keyTurn(transformed - keyHinge);')
  }
  material.customProgramCacheKey = () => 'piano'
  mesh.material = material
  const goal = new Float32Array(COUNT)
  const notes = mesh.geometry.getAttribute('_key')
  const ray = new T.Raycaster(), point = new T.Vector2()
  return {
    set(note: number, on: boolean) { goal[note - LOW] = on ? 1 : 0 },
    // 10 mm in about 50 ms; up again a little slower. True while moving.
    step(dt: number, finger: Finger) {
      let moving = false
      for (let i = 0; i < COUNT; i++) {
        const under = finger.depth('key_' + (LOW + i)) / .01, now = down.value[i]
        // Under his finger it is where the finger is.
        if (under && !goal[i]) { down.value[i] = under * data.angle; moving = true; continue }
        const to = goal[i] * data.angle
        if (now === to) continue
        const next = now + (to - now) * (1 - Math.exp(-dt * (goal[i] ? 60 : 32)))
        down.value[i] = Math.abs(to - next) < data.angle * .01 ? to : next
        moving = true
      }
      return moving
    },
    hit(camera: T.Camera, x: number, y: number) {
      const hit = (ray.setFromCamera(point.set(x, y), camera), ray.intersectObject(mesh, false)[0])
      return hit?.face ? Math.round(notes.getX(hit.face.a)) : undefined
    },
    dispose() { mesh.material = original; material.dispose() },
  }
}

export default function Piano({ keys, root, data, finger, interactive }: { keys: Keys; finger: Finger; root: T.Object3D; data?: SceneData['keys']; interactive: boolean }) {
  const get = useThree(s => s.get)
  const invalidate = useThree(s => s.invalidate)
  const mesh = useMemo(() => root.getObjectByName('keys') as T.Mesh | undefined, [root])
  const model = useRef<ReturnType<typeof bind>>()
  useLayoutEffect(() => {
    if (!mesh || !data) return
    const m = model.current = bind(mesh, data)
    const off = keys.subscribe((note, down) => { m.set(note, down); invalidate() })
    return () => { off(); m.dispose(); model.current = undefined }
  }, [mesh, data, keys, invalidate])
  useFrame((_, dt) => { if (model.current?.step(Math.min(dt, .05), finger)) invalidate() }, -2)
  useEffect(() => {
    if (!interactive || !mesh || !data) return
    const canvas = get().gl.domElement
    const events = new AbortController()
    const options = { signal: events.signal, capture: true, passive: false }
    // Every finger holds its own key and may slide on to the next.
    const fingers = new Map<number, number | undefined>()
    const find = (e: { clientX: number; clientY: number }) => {
      const b = canvas.getBoundingClientRect()
      return model.current?.hit(get().camera, 2 * (e.clientX - b.left) / b.width - 1, 1 - 2 * (e.clientY - b.top) / b.height)
    }
    let over: number | undefined
    const by = (id: number) => 'finger' + id
    canvas.addEventListener('pointerdown', e => {
      if (e.button !== 0) return
      const note = find(e)
      if (note === undefined) return
      e.stopImmediatePropagation()
      e.preventDefault()
      canvas.setPointerCapture(e.pointerId)
      fingers.set(e.pointerId, note)
      keys.press(note, by(e.pointerId))
    }, options)
    canvas.addEventListener('pointermove', e => {
      if (!fingers.has(e.pointerId)) {
        if (e.pointerType !== 'mouse') return
        const note = find(e)
        if (note === over) return
        over = note
        canvas.style.cursor = note === undefined ? '' : 'var(--cur-press)'
        return
      }
      e.stopImmediatePropagation()
      const was = fingers.get(e.pointerId), note = find(e)
      if (was === note) return
      if (was !== undefined) keys.lift(was, by(e.pointerId))
      if (note !== undefined) keys.press(note, by(e.pointerId))
      fingers.set(e.pointerId, note)
    }, options)
    const up = (e: PointerEvent) => {
      const note = fingers.get(e.pointerId)
      fingers.delete(e.pointerId)
      if (note !== undefined) keys.lift(note, by(e.pointerId))
    }
    canvas.addEventListener('pointerup', up, options)
    canvas.addEventListener('pointercancel', up, options)
    canvas.addEventListener('lostpointercapture', up, options)
    // A finger that starts on a key plays. It doesn't turn the page.
    canvas.addEventListener('touchstart', e => { if (find(e.changedTouches[0]) !== undefined) e.preventDefault() }, options)
    return () => {
      events.abort()
      canvas.style.cursor = ''
      fingers.forEach((note, id) => { if (note !== undefined) keys.lift(note, by(id)) })
    }
  }, [interactive, mesh, data, keys, get])
  return null
}

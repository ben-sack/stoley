import * as T from 'three'
import { channel, knobs, type Knob } from '@/lib/studio/groove/state'
import type { Groove } from '@/lib/studio/groove/player'
import type { Finger } from '../Seat'

type Shape = T.Mesh<T.BufferGeometry, T.MeshStandardMaterial>
type Look = 'off' | 'on' | 'playing' | 'muted'
type Batch = { mesh: T.InstancedMesh; names: string[] }

// See art/studio/stoley01/NODES.md. Geometry, textures and the original
// materials remain owned by the page loader.
export function bindModel(box: T.Object3D, groove: Groove, invalidate: () => void, finger?: Finger) {
  const { looks, travel, tiltDegrees, sweepDegrees } = box.userData
  const child = (name: string) => box.getObjectByName(name) as Shape
  const screen = child('display')
  const original = screen.material
  const canvas = document.createElement('canvas')
  canvas.width = 1536
  canvas.height = 512
  const ctx = canvas.getContext('2d')!
  const texture = new T.CanvasTexture(canvas)
  texture.flipY = false
  texture.colorSpace = T.SRGBColorSpace
  screen.material = original.clone()
  screen.material.emissiveMap = texture
  finger?.shade(screen.material)
  let readout = ''
  function draw(tempo: number, swing: number, step: number) {
    const key = [tempo, swing, step].join('/')
    if (readout === key) return
    readout = key
    ctx.fillStyle = '#000'
    ctx.fillRect(0, 0, canvas.width, canvas.height)
    ctx.fillStyle = '#fff'
    ctx.textAlign = 'left'
    ctx.font = 'bold 72px sans-serif'
    ctx.fillText('BPM', 54, 86)
    ctx.textAlign = 'right'
    ctx.fillText('SWING', 1482, 86)
    ctx.font = 'bold 164px sans-serif'
    ctx.fillText(String(swing), 1482, 358)
    ctx.textAlign = 'left'
    ctx.font = 'bold 268px sans-serif'
    ctx.fillText(tempo.toFixed(1), 48, 358)
    for (let i = 0; i < 16; i++) {
      ctx.fillStyle = i === step ? '#fff' : '#5d5d5d'
      const h = i % 4 ? 20 : 29
      ctx.fillRect(55 + i * 91, 452 - h, 58, 2 * h)
    }
    texture.needsUpdate = true
  }

  const materials = new Map<Look, T.MeshStandardMaterial>()
  for (const look of ['off', 'on', 'playing', 'muted'] as const) {
    const m = child('pad_0_00').material.clone()
    m.color.fromArray(looks[look].color)
    m.emissive.fromArray(looks[look].emissive)
    m.emissiveIntensity = looks[look].intensity
    finger?.shade(m)
    materials.set(look, m)
  }
  const batches = new Map<string, Batch>()
  const picking = new Map<T.Object3D, string[]>()
  const controls = (box.children as Shape[]).filter(o => /^(knob|mute|pad|transport)_/.test(o.name))
  const parts = controls.map(o => {
    finger?.shade(o.material)
    const [kind, row, step] = o.name.split('_')
    const knob = o.name.slice(5) as Knob
    const rest = o.matrix.clone()
    const visible = o.visible
    o.visible = false
    function batch(look?: Look) {
      const key = o.geometry.uuid + '/' + (look ?? o.material.uuid)
      let b = batches.get(key)
      if (!b) {
        const material = look ? materials.get(look)! : o.material
        const mesh = new T.InstancedMesh(o.geometry, material, controls.filter(c => c.geometry === o.geometry).length)
        mesh.receiveShadow = o.receiveShadow
        mesh.castShadow = o.castShadow
        mesh.count = 0
        b = { mesh, names: [] }
        batches.set(key, b)
        box.add(mesh)
        picking.set(mesh, b.names)
      }
      return b
    }
    return { o, rest, visible, kind, row: +row, step: +step, knob, batch }
  })

  const motion = window.matchMedia('(prefers-reduced-motion: reduce)')
  const presses = new Map<string, { at: number; led: boolean }>()
  const matrix = new T.Matrix4(), delta = new T.Matrix4()
  const rotation = new T.Euler()
  let frame = 0, last = 0
  // Where each knob stands in the picture. The sound changes at once; the
  // knob waits for his fingers and turns between them.
  const stands = new Map<Knob, { angle: number; since: number }>()
  const turnTo = (knob: Knob, value: number) => {
    const [min, max] = knobs[knob]
    return sweepDegrees * (1 - 2 * (value - min) / (max - min))
  }
  function stand(o: Shape, knob: Knob, value: number, now: number, dt: number) {
    const to = turnTo(knob, value)
    let k = stands.get(knob)
    if (!k) stands.set(knob, k = { angle: to, since: 0 })
    if (k.angle === to) { k.since = 0; return to }
    k.since ||= now
    if (!finger?.turn(o, k.angle)) k.angle = to
    else if (finger.holds(o.name) || now - k.since > 1200) {
      const step = (to - k.angle) * (1 - Math.exp(-dt * 16)), most = 480 * dt
      k.angle += Math.max(-most, Math.min(most, step))
      if (Math.abs(to - k.angle) < .4) k.angle = to
      finger.turn(o, k.angle)
    }
    return k.angle
  }
  function update() {
    const { settings } = groove.get()
    const { values, patterns, pattern, muted } = settings
    const tick = groove.currentTick()
    draw(values.tempo, values.swing, tick?.step ?? -1)
    const now = performance.now(), dt = Math.min(.05, (now - last) / 1000)
    last = now
    let turning = false
    batches.forEach(b => { b.mesh.count = 0 })
    for (const p of parts) {
      const { o, kind, knob, row, step } = p
      let look: Look | undefined
      if (kind === 'pad') {
        const hit = tick?.step === step && tick.hits[row] && !muted[row] && values.level && values[channel(row)]
        look = !patterns[pattern][row][step] ? 'off' : hit ? 'playing' : 'on'
      }
      if (kind === 'mute') look = muted[row] ? 'muted' : 'off'
      matrix.copy(p.rest)
      if (kind === 'knob') {
        const angle = stand(o, knob, values[knob], now, dt)
        turning ||= angle !== turnTo(knob, values[knob])
        rotation.set(T.MathUtils.degToRad(tiltDegrees), T.MathUtils.degToRad(angle), 0)
        matrix.makeRotationFromEuler(rotation).setPosition(o.position)
      }
      const pressed = presses.get(o.name)
      if (pressed !== undefined) {
        // Under his finger it goes down when the finger does.
        const since = now - pressed.at
        // The hand may first have to come over; the light doesn't wait for it.
        const fraction = pressed.led ? Number(since > 1200) : Math.min(1, Math.max(0, (since - 45) / 90))
        const down = pressed.led ? finger!.depth(o.name) : travel[kind] * (1 - fraction) ** 2
        matrix.multiply(delta.makeTranslation(0, -down, 0))
        if (fraction === 1) presses.delete(o.name)
      }
      const { mesh, names } = p.batch(look)
      names[mesh.count] = o.name
      mesh.setMatrixAt(mesh.count++, matrix)
    }
    batches.forEach(({ mesh }) => {
      mesh.instanceMatrix.needsUpdate = true
      // A step switching between looks also switches instance batches.
      mesh.boundingSphere = null
      mesh.visible = mesh.count > 0
    })
    invalidate()
    if ((presses.size || turning) && !frame) frame = requestAnimationFrame(() => { frame = 0; update() })
  }
  const offPress = groove.onPress(name => {
    if (motion.matches) return
    const control = finger && box.getObjectByName(name)
    presses.set(name, { at: performance.now(), led: !!control && finger.press(control) })
    update()
  })
  function reset() { presses.clear(); stands.clear(); update() }
  motion.addEventListener('change', reset)
  const offChange = groove.subscribe(update), offStep = groove.onStep(update)
  update()

  const ray = new T.Raycaster()
  const point = new T.Vector2()
  return {
    control: child,
    hit(camera: T.Camera, x: number, y: number) {
      for (let parent: T.Object3D | null = box; parent; parent = parent.parent) if (!parent.visible) return
      ray.setFromCamera(point.set(x, y), camera)
      const hit = ray.intersectObjects(box.children.filter(o => o.visible), false)[0]
      if (hit && hit.instanceId !== undefined) return picking.get(hit.object)?.[hit.instanceId]
    },
    dispose() {
      cancelAnimationFrame(frame)
      motion.removeEventListener('change', reset)
      offPress()
      offChange()
      offStep()
      parts.forEach(({ o, visible }) => { o.visible = visible })
      batches.forEach(({ mesh }) => { box.remove(mesh); mesh.dispose() })
      materials.forEach(m => m.dispose())
      screen.material.dispose()
      screen.material = original
      texture.dispose()
      invalidate()
    },
  }
}

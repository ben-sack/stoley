import { Component, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import * as T from 'three'
import type { Session, StageProps } from '@/lib/studio/session'
import { atStation, opening, playing, turn, unit, frameHands, above, resolution, type Quad } from '@/lib/studio/views'
import type { View } from '@/lib/after-hours/scene-manifest'
import { studioTone } from '@/lib/studio/tone'
import Deck from './Deck'
import Explore from './Explore'
import Lamps from './Lamps'
import Meters from './Meters'
import Piano from './Piano'
// Keep the model and its Three dependencies in this deferred chunk.
import { GrooveModel } from './instrument/GrooveModel'
import { loadStudio } from './models'
import { fixedBounds, prepare } from './render'
import { useSeat } from './Seat'

class Fallback extends Component<{ children: ReactNode; fail: () => void }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  componentDidCatch() { this.props.fail() }
  render() { return this.state.failed ? null : this.props.children }
}

// Where the corners of the television's glass are in the opening picture.
function glassOf(root: T.Object3D, { start }: Session['scene']['cameras']) {
  const screen = root.getObjectByName('tv_screen') as T.Mesh
  screen.updateWorldMatrix(true, false)
  const pos = screen.geometry.attributes.position, box = new T.Box3().setFromBufferAttribute(pos as T.BufferAttribute)
  // The glass is domed; its corners lie as deep as its edge does.
  const edge = box.min.z, at = new T.Vector3()
  const on = (shape: 'wide' | 'tall'): Quad => {
    const c = new T.PerspectiveCamera(start[shape].fov, shape === 'tall' ? 390 / 844 : 1.6, .018, 80)
    c.position.fromArray(start[shape].position)
    c.lookAt(...start[shape].target)
    c.updateMatrixWorld()
    const seen = [[0, 1], [1, 1], [1, 0], [0, 0]].map(([x, y]): [number, number] => {
      at.set(x ? box.max.x : box.min.x, y ? box.max.y : box.min.y, edge).applyMatrix4(screen.matrixWorld).project(c)
      return [(at.x + 1) / 2, (1 - at.y) / 2]
    })
    return seen
  }
  return { wide: on('wide'), tall: on('tall') }
}

type Loaded = Awaited<ReturnType<typeof loadStudio>['loaded']>

// The pixels the screen really has, within reason.
const sharp = () => Math.min(devicePixelRatio || 1, innerWidth < 900 ? 3 : 2)

const blank = (): View => ({ position: [0, 0, 0], target: [0, 0, 0], fov: 0 })
function copy(a: View, b: View) {
  for (let i = 0; i < 3; i++) { b.position[i] = a.position[i]; b.target[i] = a.target[i] }
  b.fov = a.fov
}

// The names hang where the things are. They are plain buttons of the page.
const spot = new T.Vector3()
function label({ marks, look }: Session, camera: T.Camera, w: number, h: number) {
  if (!marks) return
  camera.updateMatrixWorld()
  let row = 0
  for (const { id, mark } of look.all) {
    const ahead = spot.fromArray(mark).applyMatrix4(camera.matrixWorldInverse), side = Math.sign(ahead.x)
    const { x, y, z } = spot.fromArray(mark).project(camera)
    const el = marks.get(id)!
    const seen = z < 1 && Math.abs(x) < .97 && Math.abs(y) < .93
    el.toggleAttribute('data-seen', seen)
    // The three that matter wait at the edge when one looks elsewhere.
    const waits = !seen && el.dataset.main === 'true'
    el.dataset.aside = waits ? side < 0 ? 'left' : 'right' : ''
    if (waits) el.style.transform = `translate(${side < 0 ? 12 : w - 12}px, ${(h * .3 + 52 * row++).toFixed()}px) translate(${side < 0 ? 0 : -100}%, -50%)`
    if (seen) el.style.transform = `translate(${((x + 1) * w / 2).toFixed(1)}px, ${((1 - y) * h / 2).toFixed(1)}px) translate(-50%, -50%)`
  }
}

function Rig({ session, groove, keys, active, loaded, calm }: StageProps & { loaded: Loaded }) {
  const canvas = useThree(s => s.gl.domElement)
  const invalidate = useThree(s => s.invalidate)
  const get = useThree(s => s.get)
  const shown = useRef(false)
  const prepared = useRef(false)
  const quality = useMemo(resolution, [])
  const flow = useRef(0), calmed = useRef(false), rest = useRef<ReturnType<typeof setTimeout>>()
  useEffect(() => () => clearTimeout(rest.current), [])
  const cull = useMemo(() => fixedBounds(loaded.root), [loaded])
  useMemo(() => { session.glass = glassOf(loaded.root, session.scene.cameras) }, [session, loaded])
  const lastPath = useRef(session.path)
  const scratch = useMemo(blank, [])
  const was = useRef(0)
  const lean = useRef(0)
  const slide = useRef(0)
  const over = useRef(0)
  // Where the eyes were when they last had to go somewhere else than the
  // scroll takes them: to the hands, to the running deck and back.
  const glide = useRef({ to: '' as NonNullable<Session['eyes']>, from: blank(), share: 0, last: blank(), lastShare: 0, t: 1 })
  useEffect(() => {
    const { scene, camera, gl } = get()
    const controller = new AbortController()
    const { signal } = controller
    prepare(gl, scene, camera, loaded.root, loaded.glowMaps, signal).then(async () => {
      // The first draw of a material can take the driver a while. Look round
      // once behind the picture, so turning the head never has to wait.
      const eye = new T.PerspectiveCamera(75, camera instanceof T.PerspectiveCamera ? camera.aspect : 1, .018, 80)
      const { room, records, keys, instrument } = session.scene.cameras
      // The arms' stand-ins hide after a few frames, drawn or not.
      const arms = scene.getObjectsByProperty('name', 'arm_primer')
      const around = session.look.step(0, 'wide', 1.6, true).view
      for (const wide of [room.wide, records.wide, keys.wide, instrument.wide, around]) {
        await new Promise(resolve => requestAnimationFrame(resolve))
        if (signal.aborted) return
        eye.position.fromArray(wide.position)
        eye.lookAt(...wide.target)
        cull(eye)
        // With the shadow pass, which has a program of its own for the arms.
        gl.shadowMap.needsUpdate = true
        const shown = arms.map(o => o.visible)
        arms.forEach(o => { o.visible = true })
        gl.render(scene, eye)
        arms.forEach((o, i) => { o.visible = shown[i] })
      }
      if (!signal.aborted) {
        prepared.current = true
        gl.shadowMap.needsUpdate = true
        invalidate()
      }
    }).catch(error => {
      if (!signal.aborted) { console.warn('Studio unavailable', error); session.fail() }
    })
    return () => { controller.abort(); prepared.current = false }
  }, [session, loaded, get, invalidate, cull])

  useLayoutEffect(() => { if (active) invalidate() })
  useEffect(() => {
    if (!active) return
    const { video, panel, tool, card } = session
    // Until it is scrolled the clip covers the room.
    const draw = () => { if (session.path.pull || !shown.current) invalidate() }
    const observer = new ResizeObserver(draw)
    observer.observe(panel)
    observer.observe(tool)
    observer.observe(card)
    // The scroll controller updates session.path in its own RAF. A second
    // invalidation covers the last scroll event during an animation.
    const scroll = () => invalidate(2)
    addEventListener('scroll', scroll, { passive: true })
    const events = ['play', 'pause', 'loadeddata', 'seeked']
    for (const event of events) video.addEventListener(event, draw)
    let frame: number | undefined
    const sync = () => {
      frame = video.requestVideoFrameCallback(() => { draw(); sync() })
    }
    if ('requestVideoFrameCallback' in video) sync()
    return () => {
      observer.disconnect()
      removeEventListener('scroll', scroll)
      for (const event of events) video.removeEventListener(event, draw)
      if (frame !== undefined) video.cancelVideoFrameCallback(frame)
    }
  }, [active, session, invalidate])
  useEffect(() => active ? loaded.weather.run(() => { if (session.path.pull) invalidate() }, calm) : undefined, [active, calm, loaded, session, invalidate])
  useEffect(() => {
    canvas.addEventListener('webglcontextlost', session.fail)
    return () => canvas.removeEventListener('webglcontextlost', session.fail)
  }, [canvas, session])
  useFrame(({ camera, size: { width: w, height: h } }, delta) => {
    // Pointer capture is synchronous, even before React commits the drag.
    if (!active || document.hidden || groove.dragging.current) return
    const c = camera as T.PerspectiveCamera
    const aspect = w / h, shape = aspect <= .9 ? 'tall' : 'wide'
    const { path, scene: { cameras }, change } = session
    const eyes = change?.kind && change.kind !== 'lower' ? change.now?.eyes : null
    const start = cameras.start[shape]
    const crop = Math.min(1, (shape === 'tall' ? 390 / 844 : 1.6) / aspect)
    const initial = scratch
    for (let i = 0; i < 3; i++) {
      initial.position[i] = start.position[i]
      initial.target[i] = start.target[i]
    }
    initial.fov = 360 / Math.PI * Math.atan(Math.tan(start.fov * Math.PI / 360) * crop)
    turn(initial, cameras.room[shape], path.room, scratch)
    const runs = session.transport.playing || session.transport.cued
    const deck = runs ? cameras.deck[shape] : cameras.records[shape]
    turn(scratch, deck, path.listen, scratch)
    // Back to the chair: the head turns first, the body follows.
    // On a phone he sits back a little, or his resting hands don't fit.
    const plays = Number(keys.performing()), back = plays || (shape === 'tall' && !calm ? .7 : 0)
    if (lean.current !== back && path.keys) {
      lean.current += (back - lean.current) * (1 - Math.exp(-Math.min(delta, .05) * 3.5))
      if (Math.abs(back - lean.current) < .002) lean.current = back
      invalidate()
    }
    // The hands went an octave along, and he looks after them.
    if (slide.current !== session.octave && path.keys) {
      slide.current += (session.octave - slide.current) * (1 - Math.exp(-Math.min(delta, .05) * 6))
      if (Math.abs(session.octave - slide.current) < .002) slide.current = session.octave
      invalidate()
    }
    const types = Number(!!session.typing && !plays)
    if (over.current !== types && path.keys) {
      over.current += (types - over.current) * (1 - Math.exp(-Math.min(delta, .05) * 3.5))
      if (Math.abs(types - over.current) < .002) over.current = types
      invalidate()
    }
    const seated = playing(cameras.keys[shape], shape, lean.current), z = slide.current * (slide.current < 0 ? .04 : .13)
    if (shape === 'tall') seated.target = [seated.target[0], seated.target[1], seated.target[2] + .06 * unit(1 - Math.abs(lean.current - .7) / .3)]
    if (over.current) {
      const k = over.current, [x, y, side] = seated.position, [tx, ty, tz] = seated.target
      seated.position = [x + .17 * k, y + .07 * k, side - .06 * k]
      seated.target = [tx - .04 * k, ty, tz - .02 * k]
    }
    if (z) { seated.position = [seated.position[0], seated.position[1], seated.position[2] + z * .4]; seated.target = [seated.target[0], seated.target[1], seated.target[2] + z] }
    turn(scratch, seated, unit(path.keys / .85), scratch, unit((path.keys - .12) / .88))
    turn(scratch, cameras.instrument[shape], path.make, scratch)
    let around = false
    if (path.look) {
      const step = session.look.step(Math.min(delta, .05), shape, Math.max(aspect, shape === 'wide' ? 1.6 : 0), calm)
      turn(scratch, step.view, path.look, scratch, unit(path.look / .9))
      around = step.moving
    }
    // Four steps each way, just enough to feel the floor.
    if (!calm) for (const walk of [path.listen, path.keys, path.look]) {
      scratch.position[1] += .011 * Math.sin(walk * Math.PI) * Math.sin(walk * Math.PI * 8)
    }
    const phone = w < 900
    const shot = eyes ? atStation(change?.kind === 'needle' || change?.kind === 'lift' ? frameHands(eyes, change.kind === 'lift' ? 'lift' : 'tonearm-on', change.time, aspect) : eyes)
      : scratch
    const g = glide.current
    const to = eyes ? 'hands' : runs ? 'deck' : 'seat'
    if (to !== g.to) {
      if (g.to && !calm && path.listen > .5) { copy(g.last, g.from); g.share = g.lastShare; g.t = 0 }
      g.to = to
    }
    // Straight from the room to a stop further up: go there, don't cut.
    if (was.current > .9 && path.look < .1 && !calm && path.listen > .5) { copy(g.last, g.from); g.share = 0; g.t = 0 }
    was.current = path.look
    let share = eyes ? 0 : path.listen * (1 - path.keys)
    if (g.t < 1) {
      g.t = Math.min(1, g.t + Math.min(delta, .034) / (g.to === 'hands' ? .5 : .7))
      const k = g.t * g.t * (3 - 2 * g.t)
      turn(g.from, shot, k, scratch)
      share = g.share + (share - g.share) * k
      if (g.t < 1) invalidate()
    }
    session.eyes = g.t < 1 ? '' : g.to
    const now = g.t < 1 ? scratch : shot
    copy(now, g.last)
    g.lastShare = share
    const panel = session.panel
    const covered = phone ? panel.offsetHeight : panel.offsetWidth
    const tool = phone ? session.tool.offsetHeight : session.tool.offsetWidth
    // No panel is up in the middle of the turn: the whole stage is his view.
    const free = (t: number) => 1 - 4 * t * (1 - t)
    share *= free(path.keys)
    const work = path.make * free(path.make) * (1 - unit(path.look * 2.5))
    const card = phone ? path.keys * (1 - path.make) * free(path.keys) * free(path.make) : 0
    const low = session.card.offsetHeight
    const sheet = phone ? session.look.card * path.look : 0, under = session.sheet?.offsetHeight ?? 0
    const shift = share * covered + work * tool + card * low + sheet * under
    c.position.fromArray(now.position)
    c.lookAt(...now.target)
    const wide = Math.max(1, 1.6 / (aspect - shift / h))
    const tall = shape === 'tall'
    const zoom = 1 + ((tall ? above(h, w, covered, 1) : wide) - 1) * share + ((tall ? above(h, w, tool, 1.15) : wide) - 1) * work + (above(h, w, low, 1) - 1) * card + (above(h, w, under, .9) - 1) * sheet
    c.fov = 360 / Math.PI * Math.atan(Math.tan(now.fov * Math.PI / 360) * zoom)
    if (path.pull < 1) {
      // One shot out of the television: the opening picture, magnified about
      // the glass just as the clip that lies on it.
      const g = session.scene.glass[shape], still = shape === 'tall' ? 390 / 844 : 1.6
      const o = opening(w, h, g, still, path.pull)
      c.aspect = still
      c.fov = start.fov
      c.setViewOffset(o.width, o.height, g.x * o.width - o.x, g.y * o.height - o.y, w, h)
    } else {
      c.aspect = aspect
      c.setViewOffset(w, h, phone ? 0 : shift / 2, phone ? shift / 2 : 0, w, h)
    }
    session.carry?.(c)
    cull(c)
    if (path.look > .5) label(session, c, w, h)
    if (around) invalidate()
  }, -1)
  useFrame(({ gl, scene, camera, setDpr }, delta) => {
    if (!prepared.current || !active || document.hidden) return
    const { video, change, transport } = session
    if (!session.path.pull && shown.current) return
    if (!video.paused && !('requestVideoFrameCallback' in video)) invalidate()
    const dpr = gl.getPixelRatio()
    const moving = change?.status === 'playing' || transport.playing || transport.cued || groove.dragging.current || glide.current.t < 1 || session.path.look > .5 || session.path !== lastPath.current
      || keys.performing() || !!session.typing || groove.get().playing
    lastPath.current = session.path
    // A slow device draws fewer pixels while things move, and all of them
    // again as soon as the picture rests.
    const f = flow.current ||= sharp()
    if (moving) {
      flow.current = quality(Math.min(f, dpr), delta, dpr <= f)
      clearTimeout(rest.current)
      if (flow.current < sharp()) rest.current = setTimeout(() => { calmed.current = true; invalidate() }, 350)
      calmed.current = false
      if (flow.current !== dpr) setDpr(flow.current)
    } else if (calmed.current && dpr !== sharp()) setDpr(sharp())
    gl.render(scene, camera)
    if (!shown.current) { shown.current = true; session.ready() }
  }, 1)
  return null
}

function World(props: StageProps) {
  const { session } = props
  const scene = useThree(s => s.scene)
  const [dragging, setDragging] = useState(false)
  const [lit, setLit] = useState<Loaded>()
  const hands = useSeat(props.calm, session.scene)
  useLayoutEffect(() => {
    const original = T.ShaderChunk.tonemapping_pars_fragment
    const custom = studioTone(original, session.scene.tone)
    T.ShaderChunk.tonemapping_pars_fragment = custom
    return () => {
      if (T.ShaderChunk.tonemapping_pars_fragment === custom)
        T.ShaderChunk.tonemapping_pars_fragment = original
    }
  }, [session])
  useEffect(() => {
    const load = loadStudio(session)
    let valid = true
    load.loaded.then(data => {
      if (valid) setLit(data)
    }).catch(error => {
      if (valid) { console.warn('Studio unavailable', error); session.fail() }
    })
    return () => { valid = false; load.dispose() }
  }, [session])
  useLayoutEffect(() => {
    scene.environment = lit?.env ?? null
    return () => { scene.environment = null }
  }, [scene, lit])
  if (!lit) return null
  const { root } = lit
  return <>
    <color attach="background" args={['#251c19']} />
    <Lamps data={session.scene} />
    <primitive object={root} />
    <GrooveModel groove={props.groove} root={root} finger={hands.finger} onDraggingChange={setDragging}
      interactive={props.active && (props.making || props.atKeys || dragging)} />
    <Piano keys={props.keys} root={root} data={session.scene.keys} finger={hands.finger} interactive={props.active && (props.making || props.atKeys)} />
    <Meters groove={props.groove} root={root} />
    <Deck {...props} root={root} hands={hands} />
    <Explore session={session} on={props.active && props.looking} />
    <Rig {...props} loaded={lit} />
  </>
}

export default function Studio(props: StageProps) {
  return <Fallback fail={props.session.fail}>
    <Canvas gl={{ toneMapping: T.CustomToneMapping }} shadows="percentage" dpr={sharp()}
      frameloop={props.active ? 'demand' : 'never'} camera={{ near: .018, far: 80 }}>
      <World {...props} />
    </Canvas>
  </Fallback>
}

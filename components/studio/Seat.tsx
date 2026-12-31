import { useEffect, useLayoutEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as T from 'three'
import Hands from '@/components/after-hours/corner/Hands'
import { createSeat, keyOf, targetOf, type Side, type Target } from '@/art/studio/seat/seat.mjs'
import { createShade } from '@/art/studio/seat/shade.mjs'
import type { ChangePlayer } from '@/lib/after-hours/ritual/pov/player'
import type { SceneData, StageProps } from '@/lib/studio/session'
import { padName } from '@/lib/studio/groove/state'
import { left, station, unit } from '@/lib/studio/views'
import type { View } from '@/lib/after-hours/scene-manifest'

// What the instruments need to know of his hands. `press` says whether one
// goes there; if none does, the control springs by itself.
export type Finger = {
  press: (control: T.Object3D) => boolean
  hover: (control?: T.Object3D) => void
  /** A knob is to be turned to `angle`. False: no hand comes, it turns by itself. */
  turn: (control: T.Object3D, angle: number) => boolean
  /** A hand has this knob between its fingers. */
  holds: (name: string) => boolean
  /** How far the control is down under his finger, in metres. */
  depth: (name: string) => number
  /** Lets his hands keep the desk lamp off this material. Last, on every clone. */
  shade: (material: T.MeshStandardMaterial) => void
}

// The visitor's fingers on the letters A to ; are his on the keys.
const own = ['l5', 'l4', 'l4', 'l3', 'l3', 'l2', 'l2', 'l1', 'l2', 'r1', 'r2', 'r2', 'r3', 'r3', 'r4', 'r4', 'r5']
const fingerOf = (i: number): [Side, string] | undefined => own[i] ? [own[i][0] === 'l' ? 'left' : 'right', 'f' + own[i][1]] : undefined

const soft = (x: number) => { x = unit(x); return x * x * (3 - 2 * x) }

// He gets up and takes his arms along: the more he has left, the more they
// move with his eyes instead of staying where they worked, down and out of
// the picture. So nobody passes them hanging in the room.
function carried(group: T.Group, camera: T.Camera, from: View | null, gone: number) {
  group.visible = gone < 1
  group.matrixWorldNeedsUpdate = true
  if (!gone) { group.matrix.identity(); return }
  camera.updateMatrixWorld()
  const now = new T.Matrix4().compose(camera.position, camera.quaternion, one)
  const back = from ? seen.position.fromArray(from.position) && (seen.lookAt(...from.target), new T.Matrix4().compose(seen.position, seen.quaternion, one)) : now.clone()
  const way = now.multiply(back.invert()).decompose(at, turned, size)
  way.compose(at.multiplyScalar(soft(gone * 2.5)), turned.slerpQuaternions(still, turned.clone(), soft(gone * 2.5)), one)
  const e = soft(gone) * .62
  down.set(0, -e, e * .25).applyQuaternion(camera.quaternion)
  group.matrix.copy(way).premultiply(shift.makeTranslation(down))
}
const seen = new T.PerspectiveCamera(), one = new T.Vector3(1, 1, 1), at = new T.Vector3(), size = new T.Vector3(), down = new T.Vector3()
const turned = new T.Quaternion(), still = new T.Quaternion(), shift = new T.Matrix4()

export function useSeat(calm: boolean, data: SceneData) {
  const invalidate = useThree(s => s.invalidate)
  const shade = useMemo(() => {
    const lamp = data.lamps.night.find(l => l.name === 'L_desk')
    return createShade(lamp as Parameters<typeof createShade>[0])
  }, [data])
  return useMemo(() => {
    const seat = createSeat({ calm })
    // Seconds since somebody last did something.
    const still = { current: 0 }
    const wake = () => { still.current = 0; invalidate() }
    const known = new Map<string, Target>()
    const target = (o: T.Object3D) => {
      let t = known.get(o.name)
      if (!t) known.set(o.name, t = targetOf(o))
      return t
    }
    const finger: Finger = {
      press(control) {
        if (calm || seat.place !== 'desk') return false
        const t = target(control)
        seat.down(t)
        seat.up(t) // It stays down for as long as a tap takes.
        wake()
        return true
      },
      hover(control) {
        if (!seat.place) return
        seat.hover(control ? target(control) : null)
        wake()
      },
      turn(control, angle) {
        if (calm || seat.place !== 'desk' || !seat.now || !seat.turn(target(control), angle)) return false
        wake()
        return true
      },
      holds: seat.holds,
      depth: name => seat.now?.press.find(p => p.name === name)?.depth ?? 0,
      shade: shade.patch,
    }
    return { seat, shade, finger, still, wake }
  }, [calm, shade, invalidate])
}

// The record change was fitted in the deck's own frame, what he does from
// the chair in the room's. At the desk his skin and sleeves follow every
// bend of the fingers, under another lamp: these arms are a pair of their own.
export default function Arms({ hands, root, session, keys, active, calm, change }: Pick<StageProps, 'session' | 'keys' | 'active' | 'calm'> & {
  hands: ReturnType<typeof useSeat>; root: T.Object3D; change: ChangePlayer
}) {
  const { seat, shade, finger, still, wake } = hands
  const gl = useThree(s => s.gl)
  const size = useThree(s => s.size)
  const invalidate = useThree(s => s.invalidate)
  const frame = useRef<T.Group>(null), own = useRef<T.Group>(null)
  const wanted = useRef<'desk' | 'keys' | null>(null)
  const sitting = useMemo(() => ({
    get now() { return change.now ? null : seat.now },
    setHands: seat.setHands,
  }) as unknown as ChangePlayer, [change, seat])

  // The pads see to their own materials.
  useLayoutEffect(() => {
    const under = (o: T.Object3D | undefined, name?: RegExp) => o?.traverse(m => {
      const { material } = m as T.Mesh<T.BufferGeometry, T.MeshStandardMaterial>
      if (material && (!name || name.test(material.name))) shade.patch(material)
    })
    under(root.getObjectByName('room_desk'))
    under(root, /^(gear_atlas|s01_metal|s01_parts)$/)
  }, [root, shade])

  useEffect(() => {
    // What the panel shows are the same pads, knobs and buttons.
    const over = (e: PointerEvent) => {
      if (e.pointerType !== 'mouse') return
      const pad = (e.target as Element).closest?.<HTMLElement>('[data-pad], [data-control]')
      if (!pad) return
      const n = Number(pad.dataset.pad)
      const control = root.getObjectByName(pad.dataset.control ?? padName(Math.floor(n / 16), n % 16))
      if (control && seat.place === 'desk') finger.hover(control)
    }
    session.tool.addEventListener('pointerover', over)
    return () => session.tool.removeEventListener('pointerover', over)
  }, [seat, finger, root, session])

  // For checks: ?stats=1 lets them stop the piece at a moment.
  const stopped = useRef<number>()
  useEffect(() => {
    if (!new URLSearchParams(location.search).has('stats')) return
    const w = window as Window & { __studioAt?: (t?: number) => void }
    w.__studioAt = t => { stopped.current = t; wake() }
    return () => { delete w.__studioAt }
  }, [wake])
  // What one types he plays, finger for finger. Whoever points at the keys
  // or touches them needs to see them: then he takes his hands away.
  const gone = useRef(false)
  useEffect(() => {
    const typed = new Set<number>()
    const off = [keys.subscribe((note, down, by) => {
      const his = by?.startsWith('type')
      if (down) { gone.current = !his; session.typing = !!his }
      if (down && his) { typed.add(note); seat.down(keyOf(note), fingerOf(note - 60 - 12 * session.octave)) }
      if (!down && typed.delete(note)) seat.up(keyOf(note))
      wake()
    }),
      keys.watch(() => { if (keys.performing()) { gone.current = false; session.typing = false } wake() })]
    return () => off.forEach(fn => fn())
  }, [keys, seat, session, wake])
  useEffect(() => {
    session.carry = camera => {
      const { path, scene: { cameras } } = session, shape = size.width / size.height <= .9 ? 'tall' : 'wide'
      const desk = seat.place === 'desk'
      carried(own.current!, camera, cameras[desk ? 'instrument' : 'keys'][shape], left[desk ? 'desk' : 'keys'](path))
      const seen = frame.current!.visible
      carried(frame.current!, camera, null, left.deck(path))
      frame.current!.visible &&= seen
    }
    return () => { delete session.carry }
  }, [session, seat, size])

  useFrame((_, delta) => {
    if (!active || document.hidden) return
    const { path } = session
    if (path.keys < .5) { gone.current = false; session.typing = false }
    const where = change.active ? null : path.make > .5 && path.look < .12 ? 'desk' : path.keys > .93 && path.make < .14 && !gone.current ? 'keys' : null
    const music = keys.playing
    // His hands rest apart and come together once somebody types.
    seat.octave(session.octave, !session.typing)
    if (where !== wanted.current) {
      wanted.current = where
      still.current = 0
      seat.show(where, calm || !where && !!seat.place && left[seat.place](path) >= 1)
    }
    frame.current!.visible = !change.now || session.eyes === 'hands'
    seat.perform(music?.piece ?? null, stopped.current ?? music?.at)
    if (music) still.current = 0
    const before = seat.now, dt = Math.min(delta, .05)
    const busy = seat.advance(dt)
    // Their shadow goes with them.
    shade.set(seat.place && left[seat.place](path) < .3 ? seat.now : null)
    if (seat.now?.press.length) still.current = 0
    still.current += dt
    // He breathes for a while, then the page may rest. Anything else that
    // draws a frame lets him go on.
    if (busy && still.current < 6) invalidate()
    if (seat.now !== before) gl.shadowMap.needsUpdate = true
  }, -2)
  return <>
    <group ref={frame} matrixAutoUpdate={false}><group position-x={station.x}><Hands change={change} near /></group></group>
    <group ref={own} matrixAutoUpdate={false}><Hands change={sitting} near desk /></group>
  </>
}

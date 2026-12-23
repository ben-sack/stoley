'use client'

import { useCallback, useLayoutEffect, useMemo, useRef, useSyncExternalStore } from 'react'
import { ThreeEvent, useFrame, useThree } from '@react-three/fiber'
import { Group, Mesh, MathUtils, MeshStandardMaterial, Object3D } from 'three'
import { sampleDrop } from '@/lib/after-hours/pool/drop'
import { step } from '@/lib/after-hours/pool/physics'
import { ballHeight, radius, table } from '@/lib/after-hours/pool/table'
import type { V3 } from '@/lib/after-hours/scene-manifest'
import { PoolProps, usePoolDriver } from './driver'

const flat = -Math.PI / 2
interface Meshes {
  /** The middle of the table on the floor, in the space the nodes live in. The table is not turned. */
  origin: V3
  /** In the order of game.balls. Both kinds of node rest unturned. */
  balls: Object3D[]
  stick: Object3D
}

/** Plays the game with the room's own meshes, which the caller has put in the scene. It adds what they lack: soft contact shadows, the aiming
 *  line and a surface to point at. A shot under way finishes when the visitor walks off; the cue goes as soon as they leave. */
export function PoolScene({ game, active, reduced, origin, balls, stick }: PoolProps & Meshes) {
  const gl = useThree(s => s.gl)
  const busy = useSyncExternalStore(game.subscribe, () => game.busy, () => game.busy)
  const element = useCallback(() => gl.domElement, [gl])
  const root = useRef<Group>(null)
  const shadows = useRef<Group>(null)
  const guide = useRef<Mesh>(null)
  const fade = useRef({ shown: 0, wanted: false }).current
  const wood = useMemo(() => {
    const found: MeshStandardMaterial[] = []
    stick.traverse(o => { if ((o as Mesh).isMesh) found.push((o as Mesh).material as MeshStandardMaterial) })
    for (const m of found) m.transparent = true // it fades in and out
    return found
  }, [stick])
  const paint = useCallback(() => {
    if (!shadows.current || !guide.current) return
    balls.forEach((node, i) => {
      const b = game.balls[i]
      const drop = b.drop && sampleDrop(b.drop, step)
      const x = drop?.x ?? b.x, z = drop?.z ?? b.z
      node.visible = !b.down || !!drop
      node.position.set(origin[0] + x, origin[1] + (drop?.y ?? ballHeight), origin[2] + z)
      node.quaternion.fromArray(b.rotation)
      const shadow = shadows.current!.children[i]
      shadow.visible = !b.down
      shadow.position.set(x, table.bedHeight, z)
    })
    const pose = game.frame.nodes.pool_cue
    fade.wanted = active && !!pose.visible
    if (pose.position) stick.position.set(origin[0] + pose.position[0], origin[1] + pose.position[1], origin[2] + pose.position[2])
    if (pose.rotation) stick.quaternion.fromArray(pose.rotation)
    const line = guide.current
    line.visible = active && !game.busy
    if (line.visible) {
      const length = game.guideLength(), { x, z } = game.balls[0]
      line.rotation.y = -game.aim.angle
      line.scale.z = length
      line.position.set(x, ballHeight, z)
      line.translateZ(-length / 2)
    }
  }, [game, active, origin, balls, stick, fade])
  useLayoutEffect(paint, [paint])
  usePoolDriver({ game, active: active || busy, reduced }, element, paint)

  // The cue comes and goes in a fifth of a second instead of popping in.
  useFrame((_, dt) => {
    fade.shown = reduced ? +fade.wanted : MathUtils.clamp(fade.shown + (fade.wanted ? dt : -dt) * 5, 0, 1)
    stick.visible = fade.shown > 0
    for (const m of wood) m.opacity = fade.shown
  })

  function aim(e: ThreeEvent<PointerEvent>) {
    if (!active || game.busy || !root.current) return
    e.stopPropagation()
    game.pointAt(root.current.worldToLocal(e.point.clone()))
  }

  return <group ref={root} position={origin}>
    <group ref={shadows}>
      {game.balls.map(({ id }) =>
        <mesh key={id} rotation-x={flat}>
          <circleGeometry args={[radius, 20]} />
          <meshBasicMaterial color="#081a14" transparent opacity={0.48} depthWrite={false} polygonOffset polygonOffsetFactor={-1} polygonOffsetUnits={-2} />
        </mesh>)}
    </group>
    <mesh ref={guide} visible={false}>
      <boxGeometry args={[radius / 9, radius / 20, 1]} />
      <meshBasicMaterial color="#fff3c4" transparent opacity={0.68} />
    </mesh>
    {active && <mesh position-y={ballHeight} rotation-x={flat}
      onPointerDown={e => { (e.target as Element).setPointerCapture(e.pointerId); aim(e) }}
      onPointerMove={e => { if (e.buttons === 1) aim(e) }}>
      <planeGeometry args={[table.outerWidth, table.outerLength]} />
      <meshBasicMaterial visible={false} />
    </mesh>}
  </group>
}

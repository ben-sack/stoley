'use client'

import { useCallback, useLayoutEffect, useMemo, useRef, useSyncExternalStore } from 'react'
import { ThreeEvent, useFrame, useThree } from '@react-three/fiber'
import { Group, InstancedMesh, Matrix4, Mesh, MathUtils, MeshStandardMaterial, Object3D, Plane, Vector3 } from 'three'
import { objectTip, trailSize } from '@/lib/after-hours/pool/guide'
import { sampleDrop } from '@/lib/after-hours/pool/drop'
import { step } from '@/lib/after-hours/pool/physics'
import { ballHeight, Point, radius, table } from '@/lib/after-hours/pool/table'
import type { V3 } from '@/lib/after-hours/scene-manifest'
import { PoolProps, usePoolDriver } from './driver'

const flat = -Math.PI / 2

function segment(line: Mesh, a: Point, b: Point) {
  line.rotation.y = Math.atan2(b.x - a.x, b.z - a.z)
  line.scale.z = Math.hypot(b.x - a.x, b.z - a.z)
  line.position.set((a.x + b.x) / 2, ballHeight, (a.z + b.z) / 2)
}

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
  const ghost = useRef<Mesh>(null)
  const path = useRef<Mesh>(null)
  const dots = useRef<InstancedMesh>(null)
  const matrix = useMemo(() => new Matrix4(), [])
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
    fade.wanted = active && !game.cleared && !!pose.visible
    if (pose.position) stick.position.set(origin[0] + pose.position[0], origin[1] + pose.position[1], origin[2] + pose.position[2])
    if (pose.rotation) stick.quaternion.fromArray(pose.rotation)
    const line = guide.current
    line.visible = active && !game.busy && !game.cleared
    ghost.current!.visible = path.current!.visible = dots.current!.visible = false
    if (line.visible) {
      const { end, object, trail } = game.guide()
      segment(line, game.balls[0], end)
      ghost.current!.visible = true
      ghost.current!.position.set(end.x, ballHeight, end.z)
      if (object) {
        segment(path.current!, object.start, objectTip(object))
        path.current!.visible = path.current!.scale.z > radius
      }
      const dotsMesh = dots.current!
      dotsMesh.count = trail.length
      dotsMesh.visible = trail.length > 0
      trail.forEach(({ x, z }, i) => dotsMesh.setMatrixAt(i, matrix.makeTranslation(x, ballHeight, z)))
      dotsMesh.instanceMatrix.needsUpdate = true
    }
  }, [game, active, origin, balls, stick, fade, matrix])
  useLayoutEffect(paint, [paint])
  usePoolDriver({ game, active: active || busy, reduced }, element, paint)

  // The cue comes and goes in a fifth of a second instead of popping in.
  useFrame((_, dt) => {
    fade.shown = reduced ? +fade.wanted : MathUtils.clamp(fade.shown + (fade.wanted ? dt : -dt) * 5, 0, 1)
    stick.visible = fade.shown > 0
    for (const m of wood) m.opacity = fade.shown
  })

  // The fixed camera leaves native touch panning enabled. Reserve the cloth
  // while playing and restore the previous policy (free walk owns its own).
  useLayoutEffect(() => {
    if (!active) return
    const canvas = gl.domElement, before = canvas.style.touchAction
    canvas.style.touchAction = 'none'
    return () => { canvas.style.touchAction = before }
  }, [active, gl])

  function aim(e: ThreeEvent<PointerEvent>) {
    if (!active || game.busy || !root.current || !e.isPrimary) return
    e.stopPropagation()
    // A captured pointer outside the mesh has a stale intersection point.
    const plane = new Plane(new Vector3(0, 1, 0), -origin[1] - ballHeight)
    const point = e.ray.intersectPlane(plane, new Vector3())
    if (point) game.pointAt(root.current.worldToLocal(point))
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
      <boxGeometry args={[0.004, 0.002, 1]} />
      <meshBasicMaterial color="#fff3d5" transparent opacity={0.78} depthWrite={false} />
    </mesh>
    <mesh ref={ghost} visible={false} rotation-x={flat}>
      <ringGeometry args={[radius - 0.005, radius, 40]} />
      <meshBasicMaterial color="#fff3d5" transparent opacity={0.88} depthWrite={false} />
    </mesh>
    <mesh ref={path} visible={false}>
      <boxGeometry args={[0.006, 0.003, 1]} />
      <meshBasicMaterial color="#ffb24a" transparent opacity={0.9} depthWrite={false} />
    </mesh>
    <instancedMesh ref={dots} args={[undefined, undefined, trailSize]} visible={false} frustumCulled={false}>
      <sphereGeometry args={[0.0055, 8, 6]} />
      <meshBasicMaterial color="#fff3d5" transparent opacity={0.8} depthWrite={false} />
    </instancedMesh>
    {active && <mesh position-y={ballHeight} rotation-x={flat}
      onPointerDown={e => {
        if (e.button || !e.isPrimary || game.busy) return
        ;(e.target as Element).setPointerCapture(e.pointerId)
        aim(e)
      }}
      onPointerMove={e => { if (e.buttons === 1 && (e.target as Element).hasPointerCapture(e.pointerId)) aim(e) }}>
      <planeGeometry args={[table.outerWidth, table.outerLength]} />
      <meshBasicMaterial visible={false} />
    </mesh>}
  </group>
}

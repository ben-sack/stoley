'use client'

import { useCallback, useRef } from 'react'
import { ThreeEvent, useThree } from '@react-three/fiber'
import { Group, Mesh } from 'three'
import { sampleDrop } from '@/lib/after-hours/pool/drop'
import { step } from '@/lib/after-hours/pool/physics'
import { ballHeight, corner, cue, cushion, halfLength as l, halfWidth as w,
  pocket, pockets, radius, side, table } from '@/lib/after-hours/pool/table'
import { colorOf, PoolProps, usePoolDriver } from './driver'

const flat = -Math.PI / 2
const bed = table.bedHeight
const depth = cushion.depth
const rail = table.railTop - bed

function Block({ x, y, z, width, height, length, color }: {
  x: number; y: number; z: number; width: number; height: number; length: number; color: string
}) {
  return <mesh position={[x, y, z]}>
    <boxGeometry args={[width, height, length]} />
    <meshStandardMaterial color={color} />
  </mesh>
}

// Preview only. The room supplies its own static geometry and lights.
function PlainTable() {
  const rimX = table.outerWidth / 2 - w - depth
  const rimZ = table.outerLength / 2 - l - depth
  const nose = cushion.noseHeightAboveBed
  return <group>
    <Block x={0} y={bed - rail} z={0} height={rail * 2}
      width={table.outerWidth} length={table.outerLength} color="#206454" />
    {[-1, 1].map(s => <group key={s}>
      <Block x={s * (w + depth + rimX / 2)} y={bed + rail / 2} z={0} height={rail}
        width={rimX} length={table.outerLength} color="#70412b" />
      <Block x={0} y={bed + rail / 2} z={s * (l + depth + rimZ / 2)} height={rail}
        width={2 * (w + depth)} length={rimZ} color="#70412b" />
      <Block x={0} y={bed + nose / 2} z={s * (l + depth / 2)} height={nose}
        width={2 * (w - corner)} length={depth} color="#287461" />
      {[-1, 1].map(t => <Block key={t} x={s * (w + depth / 2)} y={bed + nose / 2}
        z={t * (l - corner + side) / 2} height={nose} width={depth}
        length={l - corner - side} color="#287461" />)}
    </group>)}
    {pockets.map(({ x, z }, i) =>
      <mesh key={i} position={[x, bed, z]} rotation-x={flat}>
        <circleGeometry args={[pocket.dropRadius, 32]} />
        <meshBasicMaterial color="#100d0b" polygonOffset polygonOffsetFactor={-1} polygonOffsetUnits={-2} />
      </mesh>)}
  </group>
}

export function PoolScene(props: PoolProps & { plainTable?: boolean }) {
  const { game, active } = props
  const gl = useThree(s => s.gl)
  const invalidate = useThree(s => s.invalidate)
  const element = useCallback(() => gl.domElement, [gl])
  const root = useRef<Group>(null)
  const balls = useRef<Group>(null)
  const stick = useRef<Group>(null)
  const guide = useRef<Mesh>(null)
  const paint = useCallback(() => {
    if (!balls.current || !stick.current || !guide.current) return
    for (const group of balls.current.children) {
      const b = game.balls[group.userData.index]
      const drop = b.drop && sampleDrop(b.drop, step)
      group.visible = !b.down || !!drop
      group.position.set(drop?.x ?? b.x, drop?.y ?? ballHeight, drop?.z ?? b.z)
      group.children[0].quaternion.fromArray(b.rotation)
      group.children[1].visible = !drop
    }
    const pose = game.frame.nodes.pool_cue
    stick.current.visible = !!pose.visible
    if (pose.position) stick.current.position.fromArray(pose.position)
    if (pose.rotation) stick.current.quaternion.fromArray(pose.rotation)
    const line = guide.current
    line.visible = !game.busy
    if (line.visible) {
      const length = game.guideLength(), { x, z } = game.balls[0]
      line.rotation.y = -game.aim.angle
      line.scale.z = length
      line.position.set(x, ballHeight, z)
      line.translateZ(-length / 2)
    }
    invalidate()
  }, [game, invalidate])
  usePoolDriver(props, element, paint)

  function aim(e: ThreeEvent<PointerEvent>) {
    if (!active || game.busy || !root.current) return
    e.stopPropagation()
    game.pointAt(root.current.worldToLocal(e.point.clone()))
  }

  return <group ref={root}>
    {props.plainTable && <PlainTable />}
    <group ref={balls}>
      {game.balls.map(({ id, x, z, down }, index) =>
        <group key={id} name={'pool_ball_' + id} userData={{ index }} position={[x, ballHeight, z]} visible={!down}>
          <group>
            {id > 8 ? [0, 1, 2].map(band =>
              <mesh key={band} rotation-z={0.85}>
                <sphereGeometry args={[radius, 24, 6, 0, Math.PI * 2, band * Math.PI / 3, Math.PI / 3]} />
                <meshStandardMaterial color={colorOf(band === 1 ? id : 0)} roughness={0.24} />
              </mesh>) :
              <mesh>
                <sphereGeometry args={[radius, 24, 16]} />
                <meshStandardMaterial color={colorOf(id)} roughness={0.24} />
              </mesh>}
          </group>
          <mesh position-y={-radius} rotation-x={flat}>
            <circleGeometry args={[radius, 20]} />
            <meshBasicMaterial color="#081a14" transparent opacity={0.48} polygonOffset polygonOffsetFactor={-1} polygonOffsetUnits={-2} />
          </mesh>
        </group>)}
    </group>
    <group name="pool_cue" ref={stick} visible={active}>
      <mesh position-z={cue.length / 2} rotation-x={flat}>
        <cylinderGeometry args={[cue.tipDiameter / 2, cue.buttDiameter / 2, cue.length, 12]} />
        <meshStandardMaterial color="#eecc94" />
      </mesh>
    </group>
    <mesh ref={guide} visible={active}>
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

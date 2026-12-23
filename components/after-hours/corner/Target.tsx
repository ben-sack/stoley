'use client'
import type { ThreeEvent } from '@react-three/fiber'
import type { V3 } from '@/lib/after-hours/scene-manifest'

const cursor = (on: boolean) => () => { document.body.style.cursor = on ? 'pointer' : '' }

/** Invisible, generous click target: easier to tap than the object itself, and cheap to raycast. */
export function Target({ position, size, onPick, name }: { position: V3; size: V3; onPick: () => void; name?: string }) {
  const click = (e: ThreeEvent<MouseEvent>) => { if (e.delta > 8) return; e.stopPropagation(); onPick() }
  return (
    <mesh name={name} position={position} onClick={click} onPointerOver={cursor(true)} onPointerOut={cursor(false)}>
      <boxGeometry args={size} /><meshBasicMaterial transparent opacity={0} depthWrite={false} />
    </mesh>
  )
}

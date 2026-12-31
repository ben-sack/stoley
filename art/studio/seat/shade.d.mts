import type { IUniform, MeshStandardMaterial } from 'three'
import type { SeatFrame } from './seat.mjs'
export interface Shade {
  uniforms: Record<string, IUniform>
  /** After seat.advance(), with seat.now. */
  set(now: SeatFrame | null): void
  /** On top of whatever already changes the material's shader: call it last, and for every clone. */
  patch<M extends MeshStandardMaterial>(material: M): M
}
/** `lamp`: the entry L_desk of scene.json's lamps.night. */
export function createShade(lamp?: { position: number[]; target?: number[]; color: number[]; intensity: number; angle?: number; penumbra?: number }): Shade

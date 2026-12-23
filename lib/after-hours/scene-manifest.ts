import corner from './zones/corner.json'

// zones/<id>.json is written by art/after-hours (cameras, lights, lightmap scales). Edit it there, not here.
export type V3 = [number, number, number]
export interface View { position: V3; target: V3; fov: number }
export type ViewName = 'overview' | 'cabinet' | 'deck' | 'pool' | 'lounge'
export interface LightDef { name: string; type: string; position: V3; target?: V3; color: V3; intensity: number; angle?: number; penumbra?: number }

const cams = corner.cameras as unknown as Record<string, View>
/** `across`: the narrowest a phone may show, in degrees from side to side. The vertical `fov` opens up to keep it.
 *  `room` and `tvRoom`: how loud the record and the television are from here. */
export const VIEWS: Record<ViewName, { wide: View; tall: View; across?: number; room: number; tvRoom: number }> = {
  overview: { wide: cams.arrival, tall: { position: [0.1, 1.5, 2.85], target: [-0.42, 1.0, -1.7], fov: 50 }, room: 0.72, tvRoom: 0.4 },
  cabinet: { wide: cams.cabinet, tall: { position: [-0.5, 1.42, 0.55], target: [-0.5, 0.98, -1.86], fov: 50 }, across: 32, room: 1, tvRoom: 0.4 },
  deck: { wide: cams.turntable, tall: { position: [-0.5, 1.42, -0.72], target: [-0.6, 0.76, -1.7], fov: 42 }, room: 1, tvRoom: 0.4 },
  // The back room, from docs/after-hours/plans/layout.json. The controls cover the foot of the picture, so both look a little low.
  pool: { wide: { position: [2.375, 1.62, -3.55], target: [2.375, 0.6, -5.75], fov: 50 }, tall: { position: [2.375, 2.2, -2.95], target: [2.375, 0.45, -5.3], fov: 50 }, across: 37, room: 0.55, tvRoom: 0.6 },
  lounge: { wide: { position: [-2.08, 0.9, -4.45], target: [-2.085, 0.6, -2.64], fov: 32 }, tall: { position: [-2.08, 0.9, -4.45], target: [-2.085, 0.5, -2.64], fov: 42 }, across: 26, room: 0.45, tvRoom: 1 },
}

/** The view as this screen shows it. */
export function viewFor(name: ViewName, aspect: number): View {
  const v = VIEWS[name]
  if (aspect >= 0.9) return v.wide
  const need = v.across ? (2 * Math.atan(Math.tan((v.across * Math.PI) / 360) / aspect) * 180) / Math.PI : 0
  return { ...v.tall, fov: Math.max(v.tall.fov, need) }
}

/** Where scene/zones.py puts things that the runtime moves around or lights, runtime axes. */
export const POOL_TABLE: V3 = [2.375, 0, -5.785]
export const TV_STAND = { position: [-2.088, 0, -2.535] as V3, turn: Math.PI }

export const REFLECTION = '/after-hours/textures/room.hdr'
/** Scanned textures used by several zones: <set>_<diffuse|nor_gl|arm>.webp */
export const SHARED_TEXTURES = '/after-hours/textures/shared/'

/** Radians. Derived from pivot-to-spindle 231 mm and pivot-to-stylus 245 mm. */
export const TONEARM = { rest: 0, outer: -0.572, inner: -0.948, lift: -0.035 }
export const PLATTER_RPM = 100 / 3

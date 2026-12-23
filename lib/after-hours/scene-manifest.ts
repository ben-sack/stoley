import data from './scene-data.json'

// scene-data.json is written by art/after-hours (cameras, lights, lightmap scales). Edit it there, not here.
export type V3 = [number, number, number]
export interface View { position: V3; target: V3; fov: number }
export type ViewName = 'overview' | 'cabinet' | 'deck'
export interface LightDef { name: string; type: string; position: V3; target?: V3; color: V3; intensity: number; angle?: number; penumbra?: number }

const cams = data.cameras as unknown as Record<string, View>
export const VIEWS: Record<ViewName, { wide: View; tall: View; room: number }> = {
  overview: { wide: cams.arrival, tall: { position: [0.1, 1.5, 2.85], target: [-0.42, 1.0, -1.7], fov: 50 }, room: 0.72 },
  cabinet: { wide: cams.cabinet, tall: { position: [-0.5, 1.42, 0.55], target: [-0.5, 0.98, -1.86], fov: 50 }, room: 1 },
  deck: { wide: cams.turntable, tall: { position: [-0.5, 1.42, -0.72], target: [-0.6, 0.76, -1.7], fov: 42 }, room: 1 },
}

export const LIGHTS = data.lights as unknown as LightDef[]
export const LIGHTMAPS = data.lightmaps as Record<'shell' | 'hifi' | 'props', { path: string; scale: number }>
export const MODEL = '/after-hours/models/listening-corner.glb'
export const REFLECTION = '/after-hours/textures/room.hdr'

/** Radians. Derived from pivot-to-spindle 231 mm and pivot-to-stylus 245 mm. */
export const TONEARM = { rest: 0, outer: -0.572, inner: -0.948, lift: -0.035 }
export const PLATTER_RPM = 100 / 3

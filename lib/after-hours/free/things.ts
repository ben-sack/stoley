import { viewFor, type V3, type ViewName } from '../scene-manifest'
import { POSTERS, type PosterId } from '../posters/content'
import type { Book } from '../books/content'
import type { ZoneId } from '../zones/types'
import { poseOf } from '../walk'
import { FEEL } from './config'
import { fromPlan, hit, WalkMap, type P2, type Prism, type Solid } from './map'
import room from './room.json'

/** Where the eyes are and where they look. `yaw` 0 looks away from the arrival camera (-z) and grows to the left; `fov` is vertical, degrees. */
export interface Pose {
  x: number; z: number; eye: number; yaw: number; pitch: number; fov: number
  /** Where the middle of what is looked at sits in the picture, -1 to 1 right and up. A shifted lens, so that a poster beside a panel stays square. */
  shift: [number, number]
}
/** The part of the picture that nothing covers, 0 to 1 from the left and from the top. */
export interface Frame { x0: number; x1: number; y0: number; y1: number }
export const WHOLE: Frame = { x0: 0, x1: 1, y0: 0, y1: 1 }

/** What the poster panel leaves free in a window of this size. */
export function beside(w: number, h: number): Frame {
  const p = FEEL.panel
  if (w <= p.phone && h >= w) return { x0: 0, x1: 1, y0: p.phoneHeader / h, y1: 1 - p.sheet }
  if (h <= p.low || w <= p.phone) return { x0: 0, x1: 1 - p.lowWidth / w, y0: p.phoneHeader / h, y1: 1 }
  return { x0: 0, x1: 1 - (Math.min(p.most, Math.max(p.least, w * p.share)) + p.margin) / w, y0: p.header / h, y1: 1 }
}

/** What using a thing opens. `view` hands over to the controls the room already has. Add a kind here for a new sort of panel. */
export type Opens = { kind: 'view'; view: ViewName } | { kind: 'poster'; poster: string } | { kind: 'book'; book: Book }

/**
 * Anything that can be walked up to and used. Data only: adding an entry to THINGS (or passing one to the Walker) is all it takes. Approach,
 * label, focus, scrolling out and leaving work the same for all of them.
 */
export interface Thing {
  id: string
  /** If in the back room, which model draws the thing. The front sleeves
   * sit past the gate's z but still belong to the listening room. */
  backZone?: 'beyond' | 'lounge' | 'posters'
  /** Shown and read out when somebody comes near or points at it. Two or three words. */
  label: string
  /** What to point at. */
  boxes: Prism[]
  /** Solids that are part of it, or that it lies on: they do not hide it. */
  own: string[]
  /**
   * Where to stand and what to look at. `view`: an authored view. `face`: far enough from a flat thing to fill the picture, looking straight at its
   * middle from the direction `from`. Both are moved to the nearest place where somebody can really stand.
   */
  stand: { kind: 'view'; view: ViewName } | { kind: 'face'; centre: V3; from: V3; size: [number, number] }
  opens: Opens
}

export const SOLIDS: Solid[] = room.solids.map((s) => ({ ...s, poly: fromPlan(s.poly) }))
export const GATE: P2[] = fromPlan(room.gate)

// plan.py's furniture ids by exported zone. The room shells remain boundaries.
// The pool table and lamp are part of beyond. Only the balls and cue are in pool.
const furniture: Partial<Record<ZoneId, string[]>> = {
  entrance: ['entrance_door', 'coats'],
  cornerwalls: ['umbrellas', 'bench', 'guitar_case', 'leaning_shelf', 'paper_lamp', 'corner_plant', 'speaker_boxes', 'piano', 'piano_stool'],
  shelf: ['far_shelf'],
  bar: ['counter', 'back_bar', 'bar_bottles', 'stool_0', 'stool_1', 'stool_2'],
  wall: ['wall_shelf', 'wall_crate', 'wall_records'],
  games: ['cue_rack', 'ledge', 'crates', 'flight_case'],
  tvcorner: ['tv_shelf'],
  lounge: ['tv', 'tv_stand', 'sofa'],
}

export function solidsWithout(missing: ReadonlySet<ZoneId>) {
  const omitted = new Set(Array.from(missing).flatMap(id => furniture[id] ?? []))
  return SOLIDS.filter(s => !omitted.has(s.id))
}

/**
 * HOOK for hands: the eyes at the turntable while a record is changed. Give it its own pose here when the hands are ready; until then it is the
 * approved turntable view. FreeHooks.onTurntablePov says when somebody is there.
 */
export const TURNTABLE_POV: Thing['stand'] = { kind: 'view', view: 'deck' }

const part = (id: keyof typeof room.things) => ({ own: room.things[id].own, boxes: room.things[id].boxes.map((b) => ({ ...b, poly: fromPlan(b.poly) })) })

const PAPER = 0.03
const poster = ({ id, wall, along, z, size: [w, h] }: (typeof room.posters)[number]): Thing => {
  const far = wall === 'far', at = far ? room.walls.far : room.walls.right, a = along - w / 2, b = along + w / 2
  return {
    id: `poster-${id}`, backZone: 'posters', label: POSTERS[id as PosterId]?.title ?? 'Poster', own: [far ? 'far_wall' : 'far_right'],
    boxes: [{ poly: fromPlan(far ? [[a, at - PAPER], [b, at - PAPER], [b, at], [a, at]] : [[at - PAPER, a], [at, a], [at, b], [at - PAPER, b]]), z0: z - h / 2, z1: z + h / 2 }],
    stand: { kind: 'face', centre: far ? [along, z, -at] : [at, z, -along], from: far ? [0, 0, 1] : [-1, 0, 0], size: [w, h] },
    opens: { kind: 'poster', poster: id },
  }
}

// The two boards in foreground.py, in plan coordinates. Trace the full footprint so
// the lower book can be picked from any exposed edge, never through the upper one.
function board(x: number, y: number, w: number, d: number, angle: number, z0: number, z1: number): Prism {
  const c = Math.cos(angle), s = Math.sin(angle)
  const poly = fromPlan([[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) =>
    [x + (i * w * c - j * d * s) / 2, y + (i * w * s + j * d * c) / 2]))
  return { poly, z0, z1 }
}

export const BOOKS: (Thing & { shortcut: string })[] = [
  { id: 'book-green', shortcut: 'Green book', label: 'Green book · On the road', own: ['low_table'],
    boxes: [board(-0.266, -0.078, 0.2, 0.272, -0.16, 0.41, 0.431)],
    stand: { kind: 'face', centre: [-0.266, 0.431, 0.078], from: [0.25, 0.92, 0.67], size: [0.32, 0.73] },
    opens: { kind: 'book', book: 'green' } },
  { id: 'book-brown', shortcut: 'Brown book', label: 'Brown book · The records', own: ['low_table'],
    boxes: [board(-0.26, -0.075, 0.214, 0.29, 0.13, 0.38, 0.41)],
    stand: { kind: 'face', centre: [-0.26, 0.41, 0.075], from: [0.25, 0.92, 0.67], size: [0.32, 0.73] },
    opens: { kind: 'book', book: 'brown' } },
]

export const THINGS: Thing[] = [
  { id: 'turntable', label: 'Turntable', ...part('turntable'), stand: TURNTABLE_POV, opens: { kind: 'view', view: 'deck' } },
  { id: 'records', label: 'Records', ...part('records'), stand: { kind: 'view', view: 'cabinet' }, opens: { kind: 'view', view: 'cabinet' } },
  { id: 'pool', backZone: 'beyond', label: 'Pool table', ...part('pool'), stand: { kind: 'view', view: 'pool' }, opens: { kind: 'view', view: 'pool' } },
  { id: 'tv', backZone: 'lounge', label: 'Television', ...part('tv'), stand: { kind: 'view', view: 'lounge' }, opens: { kind: 'view', view: 'lounge' } },
  ...room.posters.map(poster),
  ...BOOKS,
]
/** The buttons and `?view=` speak of views. */
export const thingOf = (view: ViewName) => THINGS.find((t) => t.opens.kind === 'view' && t.opens.view === view)

export const standingFov = (aspect: number) => Math.max(FEEL.lens.fov, (Math.atan(Math.tan((FEEL.lens.across * Math.PI) / 360) / aspect) * 360) / Math.PI)

/** The first picture is the approved arrival view. */
export function arrival(aspect: number): Pose {
  const { position: [x, eye, z], yaw, pitch, fov } = poseOf(viewFor('overview', aspect))
  return { x, z, eye, yaw, pitch, fov, shift: [0, 0] }
}

/** The pose for using a thing on this screen. */
export function standAt(thing: Thing, map: WalkMap, aspect: number, free: Frame = WHOLE): Pose {
  if (thing.stand.kind === 'view') {
    const v = viewFor(thing.stand.view, aspect), [x, z] = map.nearest([v.position[0], v.position[2]]), { yaw, pitch } = poseOf(v)
    return { x, z, eye: v.position[1], yaw, pitch, fov: v.fov, shift: [0, 0] }
  }
  const { centre: c, from, size: [w, h] } = thing.stand, l = Math.hypot(...from), n = from.map((v) => v / l)
  const f = thing.opens.kind === 'poster' ? free : WHOLE
  const need = Math.max(h / (f.y1 - f.y0), w / aspect / (f.x1 - f.x0)) / FEEL.use.fill, flat = Math.hypot(n[0], n[2])
  let d = need / 2 / Math.tan((FEEL.use.fov * Math.PI) / 360)
  // step closer if the best distance is inside something; the lens then opens to keep the size
  const at = (d: number): P2 => [c[0] + n[0] * d, c[2] + n[2] * d]
  if (flat > 0.9) while (d > 0.4 && !map.reachable(at(d))) d -= 0.03
  const [x, z] = map.nearest(at(d)), eye = c[1] + n[1] * d, dx = c[0] - x, dy = c[1] - eye, dz = c[2] - z, run = Math.hypot(dx, dz)
  return { x, z, eye, yaw: Math.atan2(-dx, -dz), pitch: Math.atan2(dy, run), fov: (Math.atan(need / 2 / Math.hypot(run, dy)) * 360) / Math.PI, shift: [f.x0 + f.x1 - 1, 1 - f.y0 - f.y1] }
}

export type Seen = { kind: 'thing'; thing: Thing; at: V3; d: number } | { kind: 'floor'; at: V3 } | null

/** What a ray meets first: something to use, the floor, or something in the way. */
export function lookAt(o: V3, dir: V3, things: Thing[] = THINGS, solids = SOLIDS): Seen {
  const point = (t: number): V3 => [o[0] + dir[0] * t, o[1] + dir[1] * t, o[2] + dir[2] * t]
  let best = Infinity, thing: Thing | null = null
  for (const t of things) for (const b of t.boxes) { const d = hit(o, dir, b); if (d < best) { best = d; thing = t } }
  const wall = solids.reduce((m, s) => (thing?.own.includes(s.id) ? m : Math.min(m, hit(o, dir, s))), Infinity)
  const floor = dir[1] < -1e-6 ? -o[1] / dir[1] : Infinity
  if (thing && best <= wall && best <= floor) return { kind: 'thing', thing, at: point(best), d: best }
  const any = solids.reduce((m, s) => Math.min(m, hit(o, dir, s)), Infinity)
  return floor < any ? { kind: 'floor', at: point(floor) } : null
}

/** Middle of what there is to point at, for the label. */
export function middle({ boxes: [b], opens }: Thing): V3 {
  // The brown book's centre is underneath the green book. Aim at its near corner.
  if (opens.kind === 'book' && opens.book === 'brown') return [-0.332, b.z1, 0.222]
  const n = b.poly.length
  return [b.poly.reduce((s, p) => s + p[0], 0) / n, (b.z0 + b.z1) / 2, b.poly.reduce((s, p) => s + p[1], 0) / n]
}

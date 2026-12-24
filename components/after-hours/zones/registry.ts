import * as THREE from 'three'
import type { ZoneData, ZoneDef, ZoneId } from '@/lib/after-hours/zones/types'
import cornerData from '@/lib/after-hours/zones/corner.json'
import entranceData from '@/lib/after-hours/zones/entrance.json'
import beyondData from '@/lib/after-hours/zones/beyond.json'
import barData from '@/lib/after-hours/zones/bar.json'
import shelfData from '@/lib/after-hours/zones/shelf.json'
import loungeData from '@/lib/after-hours/zones/lounge.json'
import postersData from '@/lib/after-hours/zones/posters.json'
import wallData from '@/lib/after-hours/zones/wall.json'
import gamesData from '@/lib/after-hours/zones/games.json'
import tvcornerData from '@/lib/after-hours/zones/tvcorner.json'
import cornerwallsData from '@/lib/after-hours/zones/cornerwalls.json'
import poolData from '@/lib/after-hours/zones/pool.json'
import { TV_NODES } from '@/lib/after-hours/tv/nodes'
import BackRoom from '../back/BackRoom'
import Bar from '../back/Bar'
import Lounge from '../back/Lounge'
import PoolTable from '../back/PoolTable'
import CornerWalls from '../corner/CornerWalls'
import { corner } from '../corner/zone'
import { withBounce } from './materials'

/** Light from the green cloth and the rails, as a share of a white surface. */
const BOUNCE = new THREE.Color().setRGB(0.17, 0.19, 0.12)
const POOL_MATERIALS = ['pool_balls', 'pool_cue']
const onTable: ZoneDef['material'] = (src) => (POOL_MATERIALS.includes(src.name) ? withBounce(src, BOUNCE) : null)

/** As much as the bake puts on the front of the set. */
const TV_LIGHT = new THREE.Color().setRGB(1.0, 0.74, 0.5)
/** Metal shows only what it reflects, and in this corner there is no real light to reflect. The bake treats metal as paint, so let it show some of that. */
const inLounge: ZoneDef['material'] = (src, mesh) => {
  let still = false
  for (let o: THREE.Object3D | null = mesh; o; o = o.parent) still ||= o.name.startsWith('static_')
  const m = still ? src.clone() : withBounce(src, TV_LIGHT)
  m.metalness = Math.min(m.metalness, 0.35)
  return m
}

/** One entry per zone. See docs/after-hours/contracts.md, "Adding a zone". */
export const ZONES: Record<ZoneId, ZoneDef> = {
  corner: { ...corner, id: 'corner', data: cornerData as unknown as ZoneData, loadOn: 'first-view', required: true },
  // In the front wall, behind the arrival camera: whoever turns round sees it at once
  entrance: { id: 'entrance', data: entranceData as unknown as ZoneData, loadOn: 'first-view' },
  // Along the walls behind the arrival camera. Not in the first view, but next after the bar: somebody may turn round at once
  cornerwalls: { id: 'cornerwalls', data: cornerwallsData as unknown as ZoneData, loadOn: ['lounge', 'pool'], View: CornerWalls },
  // Seen through the opening from the overview, so they are part of the first view even though the corner works without them.
  beyond: { id: 'beyond', data: beyondData as unknown as ZoneData, behindWall: true, loadOn: 'first-view', nodes: ['pool_balls_far'], material: onTable, View: BackRoom },
  // The bottles over the posters: all that the arrival camera sees of the bar
  shelf: { id: 'shelf', within: 'beyond', data: shelfData as unknown as ZoneData, behindWall: true, loadOn: 'first-view' },
  bar: { id: 'bar', within: 'beyond', data: barData as unknown as ZoneData, behindWall: true, loadOn: ['pool', 'lounge'], next: true, blend: ['bar_clear'], View: Bar },
  // Pictures and shelf on the lounge's left wall. After the bar; if it arrives in sight it fades in, as the bar does
  wall: { id: 'wall', within: 'beyond', data: wallData as unknown as ZoneData, behindWall: true, loadOn: ['lounge', 'pool'], material: inLounge, View: Bar },
  // The wall by the bar with the neon, and what lies about on the floor
  games: { id: 'games', within: 'beyond', data: gamesData as unknown as ZoneData, behindWall: true, pureGlow: ['games_props'], loadOn: ['lounge', 'pool'], blend: ['bar_clear'], View: Bar },
  // Rugs and the brick behind the television. Its aerial, tapes and lava lamp stand on the television and its stand, so it comes and goes with them.
  // Nothing moves; Bar only fades it in if it arrives in sight
  tvcorner: { id: 'tvcorner', within: 'lounge', data: tvcornerData as unknown as ZoneData, behindWall: true, loadOn: ['lounge', 'pool'], View: Bar },
  posters: { id: 'posters', within: 'beyond', data: postersData as unknown as ZoneData, behindWall: true, loadOn: 'first-view' },
  // Behind the brick wall. Also fetched while somebody plays pool, so the short walk across rarely has to wait.
  lounge: { id: 'lounge', within: 'beyond', data: loungeData as unknown as ZoneData, behindWall: true, loadOn: ['lounge', 'pool'], nodes: ['tv_screen', ...Object.values(TV_NODES)], material: inLounge, materialKey: (_, mesh) => (mesh.name.startsWith('static_') || mesh.parent?.name.startsWith('static_') ? 'still' : 'moves'), View: Lounge },
  pool: { id: 'pool', within: 'beyond', data: poolData as unknown as ZoneData, behindWall: true, loadOn: ['pool'], nodes: [...Array.from({ length: 16 }, (_, i) => `pool_ball_${i}`), 'pool_cue'], material: onTable, View: PoolTable },
}
/** Walking freely, these come one after the other as soon as the first view is there, and then all the rest. */
export const QUEUE: ZoneId[] = ['bar', 'cornerwalls', 'wall', 'games', 'tvcorner']
/** The zone a view cannot do without. The camera waits in the opening until it is there. */
export const NEEDS: Partial<Record<string, ZoneId>> = { lounge: 'lounge' }

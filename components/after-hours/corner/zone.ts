import type { ZoneDef } from '@/lib/after-hours/zones/types'
import { ITEMS, SLEEVE_IDS, getItem } from '@/lib/after-hours/content'
import { vinyl } from '../zones/materials'
import ListeningCorner from '../ListeningCorner'

// Covers are found by their sleeve node: glTF dedup merges the identical blank cover materials.
const coverOf = (src: { name: string }, mesh: { name: string; parent: { name: string } | null }) =>
  src.name.startsWith('cover_') ? SLEEVE_IDS.find((id) => mesh.name === `cover_${id}` || mesh.parent?.name === `sleeve_${id}`) : undefined

export const corner: Pick<ZoneDef, 'textures' | 'material' | 'materialKey' | 'blend' | 'gloss' | 'nodes' | 'View'> = {
  textures: Object.fromEntries(SLEEVE_IDS.map((id) => [id, getItem(id)!.cover!])),
  materialKey: (src, mesh) => coverOf(src, mesh) ?? '',
  material: (src, mesh, covers) => {
    if (src.name === 'vinyl') return vinyl(src)
    const id = coverOf(src, mesh)
    if (!id) return null
    const m = src.clone(); m.map = covers[id]
    return m
  },
  blend: ['logo_print', 'tumbler_glass'],
  gloss: { chair_walnut: 0.32 }, // the floor lamp hangs right over the back rail, whose top edge showed as a white line
  nodes: ['tt_platter', 'tt_record', 'tt_tonearm', 'vu_needle_0', 'vu_needle_1', 'tumbler', 'candle_flame', ...SLEEVE_IDS.flatMap((id) => [`sleeve_${id}`, `cover_${id}`]),
    ...ITEMS.flatMap(({ id }) => [`record_${id}`, `label_${id}`])],
  View: ListeningCorner,
}

import type { ZoneData, ZoneDef, ZoneId } from '@/lib/after-hours/zones/types'
import cornerData from '@/lib/after-hours/zones/corner.json'
import beyondData from '@/lib/after-hours/zones/beyond.json'
import { corner } from '../corner/zone'

/** One entry per zone. See docs/after-hours/contracts.md, "Adding a zone". */
export const ZONES: Record<ZoneId, ZoneDef> = {
  corner: { ...corner, id: 'corner', data: cornerData as unknown as ZoneData, loadOn: 'first-view', required: true },
  // Seen through the opening from the overview, so it is part of the first view even though the corner works without it.
  beyond: { id: 'beyond', data: beyondData as unknown as ZoneData, loadOn: 'first-view' },
}

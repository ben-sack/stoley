'use client'

import { useEffect, useState } from 'react'
import { createGroove } from '@/lib/studio/groove/player'

export type { Groove } from '@/lib/studio/groove/player'
export { GrooveModel } from './GrooveModel'
export { GroovePanel } from './GroovePanel'

export function useGroove() {
  const [groove] = useState(createGroove)
  useEffect(groove.mount, [groove])
  return groove
}

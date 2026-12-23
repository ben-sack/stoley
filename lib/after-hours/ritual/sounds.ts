import type { Name } from './timeline'

export interface Cue { at: number; id: string; gain: number }

/**
 * What one beat sounds like. Table from task J's report. A beat can run backwards when the visitor changes their mind, so the sound goes by
 * the direction of travel: a record that turns back in mid-air never lands, and one without a jacket never rustles.
 */
export function cues(name: Name, { sleeved, back, fresh, seconds }: {
  sleeved: boolean
  /** Travelling back to where it came from. */
  back: boolean
  /** Starts from rest rather than halfway through a movement already heard. */
  fresh: boolean
  seconds: number
}): Cue[] {
  switch (name) {
    case 'sleeve-out': return fresh ? [{ id: 'sleeve-out', at: 0.04, gain: 0.65 }] : []
    case 'record-out':
      if (!sleeved) return []
      return back ? [{ id: 'sleeve-in', at: 0.02, gain: 0.85 }] : fresh ? [{ id: 'sleeve-out', at: 0, gain: 0.95 }] : []
    case 'old-record-off': return fresh ? [{ id: 'record-lift', at: 0.02, gain: 0.9 }] : []
    case 'old-record-home': return sleeved && fresh ? [{ id: 'sleeve-in', at: 0.02, gain: 0.85 }] : []
    case 'record-down': return back ? [] : [{ id: 'record-land', at: Math.max(0, seconds - 0.02), gain: 1 }]
    case 'sleeve-home': return [{ id: 'sleeve-in', at: 0.05, gain: 0.6 }]
  }
}

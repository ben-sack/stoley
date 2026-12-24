import type { Change } from '@/art/after-hours/hands/pov/change.mjs'

/** The ritual's own sounds at the beats of the first-person change. `at` is in the step's own time, as its track was authored. */
const CUES: Record<string, { at: number; id: string; gain: number }[]> = {
  'old-record-off': [{ at: 1.35, id: 'record-lift', gain: 0.9 }], //         pov-lift
  'sleeve-and-record-out': [{ at: 1.16, id: 'sleeve-out', gain: 0.65 }, //   pov-sleeve-out: off the shelf
    { at: 2.62, id: 'sleeve-out', gain: 0.95 }], //                          the record slips out of it
  'record-down': [{ at: 2.84, id: 'record-land', gain: 1 }], //              it lies flat at 2.86
  'sleeve-home': [{ at: 1.3, id: 'sleeve-in', gain: 0.6 }], //               behind the shelf's lip
  'tonearm-on': [{ at: 2.36, id: 'needle-drop', gain: 0.85 }], //            pov-arm-lower ends at 2.38
}
export const POV_SOUNDS = Array.from(new Set(Object.values(CUES).flatMap((c) => c.map(({ id }) => id))))
/** In the change's time, in order. */
export const povCues = (change: Change) => change.steps.flatMap((s) => (CUES[s.name] ?? []).map((c) => ({ ...c, at: s.start + c.at / s.rate }))).sort((a, b) => a.at - b.at)

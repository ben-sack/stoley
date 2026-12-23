// Which steps there are, with the track that moves the objects and the plan the hands follow. A track is all the site needs to play a step without hands.
import down from './record-down-pov.json'
import off from './old-record-off-pov.json'
import arm from './tonearm-pov.json'
import { ARM, MOTION, LIFT, NEEDLE } from './pov.mjs'
export const STEPS = {
  'record-down': { track: down, plan: MOTION },
  'old-record-off': { track: off, plan: LIFT },
  'tonearm-on': { track: arm, plan: ARM },
  'tonearm-off': { track: arm, plan: ARM, how: { reverse: true, needle: (NEEDLE.outer + NEEDLE.inner) / 2 } },       // the needle may stand anywhere between outer and inner
}

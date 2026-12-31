import type { Groove } from './groove/player'
import type { Keys, Piece } from './keys'

// Piano and beat have a clock each. They start together on a bar line and,
// at the same tempo, stay there.
let waiting: ReturnType<typeof setTimeout> | undefined
let off: (() => void) | undefined
function forget() {
  clearTimeout(waiting)
  off?.()
  waiting = off = undefined
}

export function performWith(keys: Keys, groove: Groove, piece: Piece) {
  forget()
  if (!groove.get().playing) return keys.perform(piece)
  groove.change({ knob: 'tempo', value: piece.tempo })
  // The sound has to be allowed inside the click, the start may come later.
  keys.ready(true)
  off = groove.onStep(() => {
    if (groove.currentTick()?.step !== 0) return
    forget()
    keys.perform(piece, 240 / piece.tempo - .01)
  })
}

export function along(keys: Keys, groove: Groove) {
  forget()
  const now = keys.playing
  if (groove.get().playing || !now) return groove.toggle()
  const bar = 240 / now.piece.tempo
  groove.change({ knob: 'tempo', value: now.piece.tempo })
  // The groove begins 25 ms after it is asked to.
  waiting = setTimeout(() => {
    waiting = undefined
    if (keys.performing() && !groove.get().playing) groove.toggle()
  }, ((bar - ((now.at % bar) + bar) % bar) - .025) * 1000)
}

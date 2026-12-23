import type { Effects } from '../sound'
import type { PoolGame } from './game'

export const POOL_SOUNDS = ['cue-strike', 'ball-roll', 'pocket-drop', ...[1, 2, 3].flatMap((n) => [`ball-contact-${n}`, `cushion-${n}`])]
const ROLL_DELAY = 25 // ms after the cue strikes
const QUIET = 0.025 //   softer touches between balls and cushions are left out

/** Sounds for one table, whichever view draws it. Reduced motion plays the shot without contacts, so it is silent. Returns the way to stop. */
export function poolSounds(game: PoolGame, effects: Effects) {
  const turn = { ball: 0, cushion: 0 }
  let roll: ReturnType<typeof setTimeout> | undefined
  const cancel = () => { clearTimeout(roll); roll = undefined }
  const offContact = game.onContact(({ type, strength: s, position: [x] }) => {
    const pan = Math.max(-0.6, Math.min(0.6, x))
    if (type === 'cue') {
      const gain = Math.sqrt(s)
      effects.play('cue-strike', { gain, pan })
      cancel()
      roll = setTimeout(() => effects.play('ball-roll', { gain: 0.85 * gain, pan }), ROLL_DELAY)
    } else if (type === 'pocket') effects.play('pocket-drop', { gain: 0.65 + 0.35 * s, pan })
    else if (s >= QUIET) {
      const n = (turn[type] = (turn[type] % 3) + 1)
      effects.play(`${type === 'ball' ? 'ball-contact' : 'cushion'}-${n}`, { gain: Math.sqrt(s), pan })
    }
  })
  const offGame = game.subscribe(() => { if (!game.busy) cancel() }) // racked again before the roll began
  return () => { cancel(); offContact(); offGame() }
}

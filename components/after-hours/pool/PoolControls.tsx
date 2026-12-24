'use client'

import { useEffect, useState, useSyncExternalStore } from 'react'
import type { PoolGame } from '@/lib/after-hours/pool/game'
import { POOL_SOUNDS } from '@/lib/after-hours/pool/sounds'
import type { SoundOwner } from '@/lib/after-hours/sound'
import styles from './pool.module.css'

const degree = Math.PI / 180

/** Fine mode borrows the whole slider for six degrees around each new press.
 * Releasing recentres the thumb without moving the cue, including across ±180°. */
function Aim({ game, disabled }: { game: PoolGame; disabled: boolean }) {
  const [fine, setFine] = useState(false)
  const [anchor, setAnchor] = useState<number | null>(null)
  const angle = game.aim.angle
  const delta = angle - (anchor ?? angle)
  const offset = Math.atan2(Math.sin(delta), Math.cos(delta)) / degree
  const degrees = +((angle / degree).toFixed(fine ? 2 : 1))
  const guide = disabled ? undefined : game.guide()
  const target = guide?.scratch ? ', towards pocket' : guide?.object ? ', ball ' + guide.object.id : ''
  const limit = fine ? 3 : 180
  return <div className={styles.aim}>
    <label>Aim <span>{degrees}°</span>
      <input type="range" min={-limit} max={limit} step={fine ? 0.02 : 0.1}
        value={fine ? +offset.toFixed(2) : degrees} disabled={disabled}
        aria-valuetext={degrees + ' degrees' + target}
        onPointerDown={e => {
          if (fine && e.isPrimary) {
            e.currentTarget.setPointerCapture(e.pointerId)
            setAnchor(angle)
          }
        }}
        onLostPointerCapture={() => setAnchor(null)}
        onChange={e => game.setAim({ angle: (fine ? anchor ?? angle : 0) + +e.target.value * degree })} />
    </label>
    <button type="button" disabled={disabled} aria-pressed={fine} title="Fine aim within three degrees"
      onClick={() => { setAnchor(null); setFine(!fine) }}>Fine</button>
  </div>
}

/** `waiting`: no table is drawn yet, so nothing would carry a shot out. */
export function PoolControls({ game, sound, waiting = false }: { game: PoolGame; sound: SoundOwner; waiting?: boolean }) {
  // The cue strikes 0.42 s after the press that may be the visit's first sound: too soon to start fetching then.
  useEffect(() => sound.effects.prepare(POOL_SOUNDS), [sound])
  const aim = useSyncExternalStore(game.subscribe, () => game.aim, () => game.aim)
  const busy = useSyncExternalStore(game.subscribe, () => game.busy, () => game.busy)
  const result = useSyncExternalStore(game.subscribe, () => game.result, () => game.result)
  const advice = useSyncExternalStore(game.subscribe, () => game.advice, () => game.advice)
  const disabled = busy || waiting || game.cleared
  const message = result?.scratch ? 'White’s back.' : result?.potted ? 'Nice shot.' : 'Your shot.'
  const hint = advice === 'bank' ? 'Tight spot. Try a bank.' : advice === 'line' ? 'Try this line.' : ''
  const power = Math.round(aim.power * 100)
  const spin = Math.round(aim.english * 100)
  return (
    <section className={styles.controls} aria-label="Free play">
      <div className={styles.hint} role="status" aria-atomic="true">
        {waiting ? 'Setting up the balls' : busy ? 'Shot in play' : game.cleared ? 'Table’s clear. Another round?'
          : hint || (result ? message + ' Tap the table to aim.' : 'Tap the table to aim or drag to adjust.')}
      </div>
      <div className={styles.fields}>
        <Aim game={game} disabled={disabled} />
        <label>Power <span>{power}%</span>
          <input type="range" min={5} max={100} value={power} disabled={disabled}
            aria-valuetext={power + '%'} onChange={e => game.setAim({ power: +e.target.value / 100 })} />
        </label>
        <label>Side spin <span>{spin || 'Off'}</span>
          <input type="range" min={-100} max={100} step={5} value={spin} disabled={disabled}
            onChange={e => game.setAim({ english: +e.target.value / 100 })} />
        </label>
      </div>
      <div className={styles.actions}>
        <button type="button" onClick={() => { if (!disabled) { sound.unlock(); game.shoot() } }} aria-disabled={disabled}>Shoot</button>
        <button type="button" onClick={game.lineUp} disabled={disabled}
          title={result ? 'Suggest a shot at this power and spin' : 'Aim straight at the rack'}>
          {result ? 'Hint' : 'Center'}
        </button>
        <button type="button" onClick={game.rackAgain} disabled={waiting}>Rack again</button>
      </div>
    </section>
  )
}

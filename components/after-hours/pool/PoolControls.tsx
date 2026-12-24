'use client'

import { useEffect, useSyncExternalStore } from 'react'
import type { PoolGame } from '@/lib/after-hours/pool/game'
import { POOL_SOUNDS } from '@/lib/after-hours/pool/sounds'
import type { SoundOwner } from '@/lib/after-hours/sound'
import styles from './pool.module.css'

/** `waiting`: no table is drawn yet, so nothing would carry a shot out. */
export function PoolControls({ game, sound, waiting = false }: { game: PoolGame; sound: SoundOwner; waiting?: boolean }) {
  // The cue strikes 0.42 s after the press that may be the visit's first sound: too soon to start fetching then.
  useEffect(() => sound.effects.prepare(POOL_SOUNDS), [sound])
  const aim = useSyncExternalStore(game.subscribe, () => game.aim, () => game.aim)
  const busy = useSyncExternalStore(game.subscribe, () => game.busy, () => game.busy)
  const result = useSyncExternalStore(game.subscribe, () => game.result, () => game.result)
  const advice = useSyncExternalStore(game.subscribe, () => game.advice, () => game.advice)
  const disabled = busy || waiting || game.cleared
  const guide = disabled ? undefined : game.guide()
  const object = guide?.object
  const target = guide?.scratch ? 'White headed for pocket' : object
    ? `Ball ${object.id}${object.pocket ? ' to pocket' : ''}` : ''
  const angle = Math.round(aim.angle * 1800 / Math.PI) / 10
  const nudge = (sign: number) => game.setAim({ angle: aim.angle + sign * Math.PI / 1800 })
  const power = Math.round(aim.power * 100)
  const spin = Math.round(aim.english * 100)
  return (
    <section className={styles.controls} aria-label="Free play">
      <div className={styles.hint} role="status">
        {waiting ? 'Setting up the balls' : busy ? 'Shot in play' : game.cleared ? 'Table cleared! Rack again to play.' : <>
          <span>Tap the table to aim or drag to adjust.</span>
          <span className={styles.score}>
            {result && <span>{result.scratch && 'White returned · '}{result.potted} potted · {result.left} left</span>}
            <strong>{advice || target}</strong>
          </span>
        </>}
      </div>
      <div className={styles.fields}>
        <div className={styles.aim}>
          <label>Aim <span>{angle}°</span>
            <input type="range" min={-180} max={180} step={0.1} value={angle} disabled={disabled}
              aria-valuetext={angle + ' degrees'} onChange={e => game.setAim({ angle: +e.target.value * Math.PI / 180 })} />
          </label>
          <button type="button" disabled={disabled} aria-label="Decrease aim by 0.1 degrees" onClick={() => nudge(-1)}>−</button>
          <button type="button" disabled={disabled} aria-label="Increase aim by 0.1 degrees" onClick={() => nudge(1)}>+</button>
        </div>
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
          title={result ? 'Line up an open pocket at this power and spin' : 'Aim straight at the rack'}>
          {result ? 'Hint' : 'Center'}
        </button>
        <button type="button" onClick={game.rackAgain} disabled={waiting}>Rack again</button>
      </div>
    </section>
  )
}

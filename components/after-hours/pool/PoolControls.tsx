'use client'

import { useEffect, useSyncExternalStore } from 'react'
import type { PoolGame } from '@/lib/after-hours/pool/game'
import { POOL_SOUNDS } from '@/lib/after-hours/pool/sounds'
import type { SoundOwner } from '@/lib/after-hours/sound'
import styles from './pool.module.css'

export function PoolControls({ game, sound }: { game: PoolGame; sound: SoundOwner }) {
  // The cue strikes 0.42 s after the press that may be the visit's first sound: too soon to start fetching then.
  useEffect(() => sound.effects.prepare(POOL_SOUNDS), [sound])
  const aim = useSyncExternalStore(game.subscribe, () => game.aim, () => game.aim)
  const busy = useSyncExternalStore(game.subscribe, () => game.busy, () => game.busy)
  const angle = Math.round(aim.angle * 1800 / Math.PI) / 10
  const power = Math.round(aim.power * 100)
  const spin = Math.round(aim.english * 100)
  return (
    <section className={styles.controls} aria-label="Free play">
      <p className={styles.hint} role="status">
        {busy ? 'Shot in play' : 'Tap the table to aim or use the sliders.'}
      </p>
      <div className={styles.fields}>
        <label>Aim <span>{angle}°</span>
          <input type="range" min={-180} max={180} step={0.1} value={angle} disabled={busy}
            aria-valuetext={angle + ' degrees'} onChange={e => game.setAim({ angle: +e.target.value * Math.PI / 180 })} />
        </label>
        <label>Power <span>{power}%</span>
          <input type="range" min={5} max={100} value={power} disabled={busy}
            aria-valuetext={power + '%'} onChange={e => game.setAim({ power: +e.target.value / 100 })} />
        </label>
        <label>Side spin <span>{spin || 'Off'}</span>
          <input type="range" min={-100} max={100} step={5} value={spin} disabled={busy}
            onChange={e => game.setAim({ english: +e.target.value / 100 })} />
        </label>
      </div>
      <div className={styles.actions}>
        <button type="button" onClick={() => { if (!busy) sound.unlock(); game.shoot() }} aria-disabled={busy}>Shoot</button>
        <button type="button" onClick={game.rackAgain}>Rack again</button>
      </div>
    </section>
  )
}

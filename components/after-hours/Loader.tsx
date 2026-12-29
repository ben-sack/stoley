'use client'
import { useEffect, useState } from 'react'
import s from './loader.module.css'

/**
 * A record goes on while the room loads: the arm swings in as far as the room has come, and the needle goes down when the room is really there. Then it
 * makes way by itself. Everything moves by transform and opacity alone, so it keeps turning while the page is busy.
 */
export default function Loader({ share, done, reduced }: { /** 0 to 1 */ share: number; done: boolean; reduced: boolean }) {
  const [gone, setGone] = useState(false)
  useEffect(() => { if (!done) return; const t = setTimeout(() => setGone(true), 1300); return () => clearTimeout(t) }, [done])
  if (gone) return null
  // -4 degrees is beside the record, 17 is its first groove
  return (
    <div className={s.cover} data-done={done || undefined} data-loader>
      <div className={s.deck} aria-hidden>
        <div className={`${s.disc} ${reduced ? '' : s.spin}`}><div className={s.label} /></div>
        <div className={s.shine} />
        <div className={s.arm} data-down={done || undefined} style={{ transform: `rotate(${done ? 17 : -4 + 17 * Math.min(1, share)}deg)` }}><i /></div>
      </div>
      <p role="status" className={s.words}>{done ? '' : 'Putting a record on'}</p>
    </div>
  )
}

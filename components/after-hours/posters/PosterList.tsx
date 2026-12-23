'use client'
import { useState } from 'react'
import { POSTERS, POSTER_IDS, type PosterId } from '@/lib/after-hours/posters/content'
import { Dates, PosterBody } from './PosterBody'
import s from './posters.module.css'

// Stoley's own first, the two old pieces last.
const ORDER = [...POSTER_IDS].sort((a, b) => Number(a === 'milton' || a === 'street') - Number(b === 'milton' || b === 'street'))

/** The poster wall for the simple view: the same words, pictures and clips as PosterPanel. A poster loads its pictures when it is opened. */
export function PosterList() {
  const [open, setOpen] = useState<PosterId | null>(null)
  return (
    <ul className={s.list}>
      {ORDER.map((id) => {
        const p = POSTERS[id], on = open === id
        return (
          <li key={id} className={s.item}>
            <h3>
              <button type="button" className={s.row} aria-expanded={on} aria-controls={`poster-more-${id}`} onClick={() => setOpen(on ? null : id)}>
                <span className={s.name}>{p.title}</span><span className={s.place}>{p.place}</span>
                <svg className={s.sign} viewBox="0 0 16 16" width="14" height="14" aria-hidden><path d={on ? 'M2 8h12' : 'M2 8h12M8 2v12'} stroke="currentColor" strokeWidth="1.5" /></svg>
              </button>
            </h3>
            <div id={`poster-more-${id}`} hidden={!on} className={s.more}>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              {on && <><img className={s.sheet} src={p.poster.src} width={p.poster.width} height={p.poster.height} alt={p.poster.alt} /><div className={s.words}><Dates poster={p} /><PosterBody poster={p} /></div></>}
            </div>
          </li>
        )
      })}
    </ul>
  )
}

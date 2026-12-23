'use client'
import { useEffect, useRef } from 'react'
import { POSTERS, type PosterId } from '@/lib/after-hours/posters/content'
import { Dates, PosterBody } from './PosterBody'
import s from './posters.module.css'

/**
 * What a poster says, beside it on a wide screen and as a sheet from below on a phone. The poster stays in sight on the wall, and the room stays usable:
 * this is not a modal. It takes the focus when it opens and gives it back when it closes. Escape closes it, and goes no further.
 * Mount it to open it. Nothing it shows is loaded before that.
 */
export default function PosterPanel({ id, onClose }: { id: PosterId; onClose: () => void }) {
  const p = POSTERS[id], title = useRef<HTMLHeadingElement>(null), scroll = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const before = document.activeElement
    return () => { if (before instanceof HTMLElement && before.isConnected && (document.activeElement === document.body || !document.activeElement)) before.focus({ preventScroll: true }) }
  }, [])
  useEffect(() => { scroll.current?.scrollTo(0, 0); title.current?.focus({ preventScroll: true }) }, [id])
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return
      e.stopImmediatePropagation() // the room's own Escape would walk away from the wall
      if (!document.querySelector('dialog[open]')) { e.preventDefault(); onClose() } // an enlarged picture closes by itself first
    }
    window.addEventListener('keydown', key, true)
    return () => window.removeEventListener('keydown', key, true)
  }, [onClose])

  return (
    // Arrow keys and letters scroll and press things in here; they must not walk the visitor away. Key releases still get through.
    <section role="dialog" aria-labelledby={`poster-${id}`} className={s.panel} data-poster={id} onKeyDown={(e) => { if (e.key !== 'Escape') e.stopPropagation() }}>
      <header className={s.head}>
        <div>
          <h2 id={`poster-${id}`} ref={title} tabIndex={-1} className={s.title}>{p.title}</h2>
          <p className={s.place}>{p.place}</p>
          <Dates poster={p} />
        </div>
        <button type="button" className={s.close} onClick={onClose} aria-label="Close and go back to the wall">
          <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden><path d="M2 2l12 12M14 2L2 14" stroke="currentColor" strokeWidth="1.5" /></svg>
        </button>
      </header>
      <div ref={scroll} className={s.scroll}><PosterBody key={id} poster={p} /></div>
    </section>
  )
}

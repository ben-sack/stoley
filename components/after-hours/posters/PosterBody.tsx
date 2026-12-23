'use client'
import { useCallback, useEffect, useRef, useState } from 'react'
import type { Clip, Line, Photo, Poster } from '@/lib/after-hours/posters/content'
import s from './posters.module.css'

const still = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches || !!(navigator as { connection?: { saveData?: boolean } }).connection?.saveData

/** A silent loop. It starts when it comes into sight, except for visitors who ask for less motion or less data. Then nothing but the still is loaded. */
function Loop({ clip, held = false, large = false }: { clip: Clip; held?: boolean; large?: boolean }) {
  const video = useRef<HTMLVideoElement>(null), chosen = useRef<boolean | null>(null)
  const [playing, setPlaying] = useState(false), [bad, setBad] = useState(false)
  const play = useCallback(() => { video.current?.play().catch(() => {}) }, []) // a browser may refuse, and then Play is still offered
  useEffect(() => {
    const v = video.current
    if (!v || held) { v?.pause(); return }
    const seen = new IntersectionObserver(([e]) => { if (!e.isIntersecting) v.pause(); else if (chosen.current ?? !still()) play() }, { threshold: 0.4 })
    seen.observe(v)
    return () => { seen.disconnect(); v.pause() }
  }, [held, play])
  return (
    <>
      <video ref={video} className={large ? s.big : s.fill} width={clip.width} height={clip.height} poster={clip.still} aria-label={clip.alt} muted loop playsInline preload="none"
        onPlaying={() => setPlaying(true)} onPause={() => setPlaying(false)} onError={() => setBad(true)}><source src={clip.src} type="video/mp4" onError={() => setBad(true)} /></video>
      {bad ? <p role="status" className={s.bad}>This clip did not load</p> : (
        <button type="button" className={s.toggle} aria-label={playing ? 'Pause the clip' : 'Play the clip, it has no sound'}
          onClick={() => { chosen.current = !playing; if (playing) video.current?.pause(); else play() }}>
          <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden fill="currentColor"><path d={playing ? 'M3 2h3.5v12H3zM9.5 2H13v12H9.5z' : 'M3.5 1.5l10 6.5-10 6.5z'} /></svg>
        </button>
      )}
    </>
  )
}

/** One picture or clip, large, over everything. The browser's own dialog keeps the focus inside and gives it back. */
function Viewer({ media, at, onAt, onClose }: { media: (Clip | Photo)[]; at: number; onAt: (i: number) => void; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null), m = media[at], n = media.length
  useEffect(() => { const d = dialog.current; if (d && !d.open) d.showModal() }, [])
  const step = (by: number) => onAt((at + by + n) % n)
  return (
    <dialog ref={dialog} className={s.viewer} aria-label={`${m.caption}, ${at + 1} of ${n}`} onClose={onClose}
      onClick={(e) => { if (e.target === e.currentTarget) dialog.current?.close() }}
      onKeyDown={(e) => { if (n > 1 && e.key === 'ArrowRight') step(1); else if (n > 1 && e.key === 'ArrowLeft') step(-1); if (e.key !== 'Escape') e.stopPropagation() }}>
      <figure className={s.figure}>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <div className={s.stage}>{m.kind === 'clip' ? <Loop key={m.src} clip={m} large /> : <img key={m.src} className={s.big} src={m.src} width={m.width} height={m.height} alt={m.alt} />}</div>
        <figcaption className={s.bar}>
          <span aria-live="polite">{m.caption}{n > 1 && <span className={s.count}>{at + 1} of {n}</span>}</span>
          <span className={s.steps}>
            {n > 1 && <><button type="button" className={s.btn} onClick={() => step(-1)}>Previous</button><button type="button" className={s.btn} onClick={() => step(1)}>Next</button></>}
            <button type="button" className={s.btn} onClick={() => dialog.current?.close()}>Close</button>
          </span>
        </figcaption>
      </figure>
    </dialog>
  )
}

const Words = ({ line }: { line: Line }) => typeof line === 'string' ? <>{line}</> : <span className={s.toCome}>{line.toCome}</span>

export const Dates = ({ poster: p }: { poster: Poster }) => <>{p.dates?.map((d, i) => <p key={i} className={s.date}><Words line={d} /></p>)}</>

/** The text, pictures, clips, links and credits of one poster. The same in the room and in the simple view. */
export function PosterBody({ poster: p }: { poster: Poster }) {
  const [large, setLarge] = useState<number | null>(null)
  const close = useCallback(() => setLarge(null), [])
  return (
    <>
      {p.text.map((t) => <p key={t} className={s.text}>{t}</p>)}
      {p.media.length > 0 && (
        <ul className={s.media} aria-label="Photos and clips">
          {p.media.map((m, i) => {
            const shape = m.width / m.height // one on its own fills the width; a tall one loses a little at the top and bottom, and is whole when enlarged
            return (
              <li key={m.src} className={s.tile} style={{ flexGrow: shape * 10, flexBasis: `calc(var(--row) * ${shape})`, aspectRatio: p.media.length === 1 ? Math.max(shape, 0.8) : shape }}>
                {/* eslint-disable-next-line @next/next/no-img-element */}
                {m.kind === 'clip' ? <Loop clip={m} held={large !== null} /> : <img className={s.fill} src={m.thumb} width={m.width} height={m.height} alt={m.alt} loading="lazy" decoding="async" />}
                <button type="button" className={s.open} onClick={() => setLarge(i)} aria-label={`Enlarge ${m.kind === 'clip' ? 'the clip' : 'the photo'}: ${m.alt}`} />
              </li>
            )
          })}
        </ul>
      )}
      {p.links.length > 0 && (
        <ul className={s.links}>
          {p.links.map((l) => <li key={l.href}><a className={s.btn} href={l.href} target="_blank" rel="noopener noreferrer">{l.label}<span className={s.hidden}> (new tab)</span></a></li>)}
        </ul>
      )}
      {p.credits.length > 0 && <ul className={s.credits} aria-label="Credits">{p.credits.map((c, i) => <li key={i}><Words line={c} /></li>)}</ul>}
      {large !== null && <Viewer media={p.media} at={large} onAt={setLarge} onClose={close} />}
    </>
  )
}

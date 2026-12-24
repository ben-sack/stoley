'use client'
import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { credit, releases, titles, type Book, type Release } from '@/lib/after-hours/books/content'
import { photos } from '@/lib/after-hours/books/photos'
import { spread, swipe, turn, type Direction, type Width } from '@/lib/after-hours/books/pages'
import s from './book.module.css'

const wide = '(min-width: 760px) and (min-height: 500px) and (min-aspect-ratio: 6/5)'
function subscribe(update: () => void) {
  const mq = matchMedia(wide)
  mq.addEventListener('change', update)
  return () => mq.removeEventListener('change', update)
}
const columns = (): Width => matchMedia(wide).matches ? 2 : 1

function Credit() {
  return <small className={s.credit}>{typeof credit === 'string' ? credit : `[${credit.toCome}]`}</small>
}

function Link({ record }: { record: Release }) {
  return <a href={record.href} target="_blank" rel="noopener noreferrer" aria-label={`${record.title} on ${record.site} (new tab)`}>{record.site} <span aria-hidden>↗</span></a>
}

function Page({ book, index, copy = false }: { book: Book; index: number; copy?: boolean }) {
  const photo = book === 'green' && photos[index]
  const record = book === 'brown' && releases[index]
  if (!photo && !record) return <div className={s.end} aria-hidden />
  return (
    <article className={s.page} data-page={index + 1}>
      <div className={s.head} aria-hidden><span>Stoley</span><i>{titles[book]}</i></div>
      {photo && <figure className={s.photo}>
        <div><img src={photo.src} alt={photo.alt} draggable={false} /></div>
        <figcaption>{photo.venue && <span>{photo.venue}</span>}{photo.caption}</figcaption>
        {index === photos.length - 1 && <Credit />}
      </figure>}
      {record && <div className={s.record}>
        {record.cover && <img src={record.cover} alt="" draggable={false} />}
        <h3 className={record.cover ? '' : s.display} data-long={record.title.length > 15}>{record.title}</h3>
        <p>{record.year} &nbsp;·&nbsp; {record.type}</p>
        <p>{record.label}</p>
        {copy ? <span>{record.site} ↗</span> : <Link record={record} />}
      </div>}
      <div className={s.folio} aria-hidden>{String(index + 1).padStart(2, '0')}</div>
    </article>
  )
}

interface Flip { from: number; direction: Direction; width: Width }

export default function Reader({ book, reduced }: { book: Book; reduced: boolean }) {
  const width = useSyncExternalStore(subscribe, columns, () => 1 as const)
  const length = book === 'green' ? photos.length : releases.length
  const [page, setPage] = useState(0)
  const [flip, setFlip] = useState<Flip | null>(null)
  const { first, last, previous, next } = spread(page, width, length)
  const root = useRef<HTMLElement>(null)
  const touch = useRef<{ x: number; y: number } | null>(null)
  const handledTouch = useRef(false)

  useEffect(() => { root.current?.focus({ preventScroll: true }) }, [])
  useEffect(() => { setFlip(null) }, [width, reduced])
  function leaf(direction: Direction) {
    const to = turn(page, width, length, direction)
    if (to === page) return
    if (document.activeElement?.closest('article')) root.current?.focus({ preventScroll: true })
    setFlip(reduced ? null : { from: first, direction, width })
    setPage(to)
  }
  function tap(binding: HTMLElement, x: number) {
    const b = binding.getBoundingClientRect()
    leaf(x < b.left + b.width * (width === 1 ? 0.32 : 0.5) ? -1 : 1)
  }
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault()
        leaf(e.key === 'ArrowRight' ? 1 : -1)
      }
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  })

  const forward = flip?.direction === 1
  const range = first === last ? String(first + 1) : `${first + 1}–${last + 1}`
  return (
    <section ref={root} data-book={book} data-width={width} className={s.reader} aria-label={titles[book]} tabIndex={-1}>
      <div className={s.binding}
        onPointerDown={() => { handledTouch.current = false }}
        onTouchStart={({ touches }) => {
          touch.current = touches.length === 1 ? { x: touches[0].clientX, y: touches[0].clientY } : null
        }}
        onTouchCancel={() => { touch.current = null }}
        onTouchEnd={({ changedTouches, currentTarget, target }) => {
          if (!touch.current) return
          const end = changedTouches[0]
          const dx = end.clientX - touch.current.x, dy = end.clientY - touch.current.y
          touch.current = null
          const dir = swipe(dx, dy)
          // Touch browsers don't always synthesize a click. Leave real links to
          // the browser and ignore a compatibility click after a turn.
          if (!dir && (target as Element).closest('a')) return
          handledTouch.current = true
          if (dir) leaf(dir)
          else if (Math.hypot(dx, dy) < 12) tap(currentTarget, end.clientX)
        }}
        onClickCapture={(e) => {
          if (handledTouch.current && e.detail) { e.preventDefault(); e.stopPropagation(); handledTouch.current = false }
        }}
        onClick={(e) => {
          if ((e.target as Element).closest('a')) return
          tap(e.currentTarget, e.clientX)
        }}>
        <div className={s.block}>
          <div className={s.spread} aria-live="polite" aria-atomic>
            <span className="sr-only">{titles[book]}, {range} of {length}</span>
            <div key={first} className={s.recto}><Page book={book} index={first} /></div>
            {width === 2 && <div key={first + 1} className={s.verso}><Page book={book} index={first + 1} /></div>}
          </div>
          {/* The outgoing sheet stays over the new spread. Its reverse falls on the other side of the spine. */}
          {flip && !reduced && flip.width === width && <div key={first} className={s.turn} aria-hidden data-forward={forward}>
            {width === 2 && <div className={s.still}><Page book={book} copy index={flip.from + (forward ? 0 : 1)} /></div>}
            <div className={s.leaf} onAnimationEnd={() => setFlip(null)}>
              <div className={s.front}><Page book={book} copy index={flip.from + (forward ? width - 1 : 0)} /></div>
              {width === 2 && <div className={s.reverse}><Page book={book} copy index={first + (forward ? 0 : 1)} /></div>}
            </div>
          </div>}
        </div>
      </div>
      <nav className={s.controls} aria-label="Pages">
        <button type="button" aria-label="Previous page" aria-disabled={!previous} onClick={() => leaf(-1)}>←</button>
        <span>{range} / {length}</span>
        <button type="button" aria-label="Next page" aria-disabled={!next} onClick={() => leaf(1)}>→</button>
      </nav>
    </section>
  )
}

export function BookList() {
  const [open, setOpen] = useState<Book | null>(null)
  return <div className={s.list}>
    {(['green', 'brown'] as const).map((id) => (
      <div key={id}>
        <h3><button type="button" aria-expanded={open === id} onClick={() => setOpen(open === id ? null : id)}>
          {titles[id]} <span aria-hidden>{open === id ? '−' : '+'}</span>
        </button></h3>
        {open === id && (id === 'green' ? <>
          <ol>{photos.map((p) => <li key={p.src}>
            <a href={p.src} target="_blank" rel="noopener noreferrer">
              <img src={p.thumb} loading="lazy" alt={p.alt} />
              <span>{p.venue && <>{p.venue}<br /></>}{p.caption}</span>
            </a>
          </li>)}</ol>
          <Credit />
        </> : <ol>{releases.map((r) => <li key={r.href}>
          {r.cover && <img src={r.cover} alt="" loading="lazy" />}
          <div><h4>{r.title}</h4><p>{r.year} · {r.type} · {r.label}</p><Link record={r} /></div>
        </li>)}</ol>)}
      </div>
    ))}
  </div>
}

'use client'
import { useCallback, useEffect, useRef, useState, type CSSProperties } from 'react'
import { flushSync } from 'react-dom'
import Loop from './Loop'
import { nights, played, socials, type Night } from './content'
import type { PaperStage } from './three/papers'
import { useStage } from './useStage'

// Where each print lies: x, y, width in the wide spread (1440 x 880) and its turn, then the same for a phone (390 x 1040)
const LIE: Record<string, [number, number, number, number, number, number, number, number]> = {
  cruise: [292, 26, 318, 3, 186, 4, 192, 4], roadrunner: [806, 14, 340, -3, 8, 250, 216, 3], pinnacle: [64, 34, 262, -4, 14, 12, 186, -4], bridge: [560, 62, 278, 2, 196, 118, 180, 2], london: [1118, 44, 250, 4, 206, 338, 168, -3],
  echostage: [478, 330, 172, -5, 160, 640, 108, -6], sound: [116, 408, 384, 3, 12, 408, 210, -4], daytrip: [826, 298, 348, 4, 126, 846, 246, -3], brooklyn: [652, 412, 208, -2, 28, 574, 132, 3], exchange: [1070, 470, 330, -4, 14, 836, 170, 5], artique: [858, 520, 252, -5, 240, 590, 140, 5],
}
const order = Object.keys(LIE)

export default function Shows() {
  const [open, setOpen] = useState<Night | null>(null), dialog = useRef<HTMLDialogElement>(null), from = useRef<HTMLElement | null>(null)
  const { box, stage, ready } = useStage<PaperStage>(async (c) => {
    const { createPapers } = await import('./three/papers'); const el = Array.from(c.parentElement!.querySelectorAll<HTMLElement>('.print'))
    await Promise.all(el.map((e) => { const i = e.querySelector('img')!; i.loading = 'eager'; return i.decode().catch(() => {}) }))
    return createPapers(c, el)
  })

  const show = useCallback((id: string, by: HTMLElement) => {
    const night = nights.find((n) => n.id === id)!; from.current = by
    const print = box.current!.querySelector<HTMLElement>(`[data-id="${id}"]`)!, a = print.getBoundingClientRect()
    flushSync(() => setOpen(night)); dialog.current!.showModal(); document.documentElement.style.overflow = 'hidden'
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
    // the print itself comes up from where it lies
    const big = dialog.current!.querySelector<HTMLElement>('.night-front')!, b = big.getBoundingClientRect(), r = getComputedStyle(print).getPropertyValue('--r')
    const seen = a.bottom > 0 && a.top < innerHeight
    big.animate(seen ? [{ transform: `translate(${a.left + a.width / 2 - b.left - b.width / 2}px, ${a.top + a.height / 2 - b.top - b.height / 2}px) scale(${print.offsetWidth / b.width}) rotate(${r})` }, { transform: 'none' }] : [{ transform: 'translateY(60px) rotate(-3deg)', opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 620, easing: 'cubic-bezier(.2,.75,.2,1)', fill: 'backwards' })
    dialog.current!.querySelectorAll<HTMLElement>('.night-media > li').forEach((el, i) => el.animate([{ transform: `translateY(${70 + i * 20}px) rotate(${i % 2 ? 9 : -9}deg)`, opacity: 0 }, { opacity: 1, offset: 0.3 }, { transform: 'none', opacity: 1 }], { duration: 560, delay: 190 + i * 90, easing: 'cubic-bezier(.2,.8,.25,1)', fill: 'backwards' }))
  }, [box])
  const closed = () => { document.documentElement.style.overflow = ''; setOpen(null); from.current?.focus({ preventScroll: true }) }
  useEffect(() => () => { document.documentElement.style.overflow = '' }, [])

  return (
    <section className="shows" id="shows" aria-labelledby="shows-h">
      <div className="shows-head">
        <h2 id="shows-h">Shows</h2>
        <p>Pick up a print for its photographs and clips. <br />There are no new dates to announce here right now. They go up on <a href={socials[0].href} target="_blank" rel="noreferrer">Instagram</a>, and you can <a href="#book">book one yourself</a>.</p>
      </div>
      <div className={`prints${ready ? ' is-ready' : ''}`} ref={box}>
        {order.map((id, i) => {
          const n = nights.find((x) => x.id === id)!, [x, y, w, r, mx, my, mw, mr] = LIE[id]
          return (
            <button key={id} type="button" className="print" data-id={id} data-edge={n.print ? 9 : 0} onClick={(e) => show(id, e.currentTarget)} aria-label={`${n.title}, ${n.place}. Open`}
              style={{ '--x': `${x / 14.4}%`, '--y': `${y / 8.8}%`, '--w': `${w / 14.4}%`, '--wr': `${r}deg`, '--mx': `${mx / 3.9}%`, '--my': `${my / 10.4}%`, '--mw': `${mw / 3.9}%`, '--mr': `${mr}deg`, aspectRatio: `${n.front.w} / ${n.front.h}`, zIndex: i + 1 } as CSSProperties}>
              <img src={n.front.src} width={n.front.w} height={n.front.h} alt="" loading="lazy" className={n.print ? 'edged' : undefined} />
            </button>
          )
        })}
      </div>
      <h3 className="shows-sub">Where he has played</h3>
      <ul className="venues">
        {played.map((v) => (
          <li key={v.venue}>{v.night ? <button type="button" onClick={(e) => show(v.night!, e.currentTarget)} onPointerEnter={() => stage.current?.point(v.night!)} onPointerLeave={() => stage.current?.point(null)}>{v.venue}</button> : <b>{v.venue}</b>} <span>{v.city}</span></li>
        ))}
      </ul>

      <dialog ref={dialog} className="night" onClose={closed} onClick={(e) => { if (e.target === e.currentTarget) e.currentTarget.close() }} aria-labelledby="night-h">
        {open && (
          <div className="night-in">
            <button type="button" className="act night-close" onClick={() => dialog.current!.close()}>Close</button>
            <img className={`night-front${open.print ? ' edged' : ''}`} src={open.print ? open.media.find((m) => m.kind === 'photo')?.src ?? open.front.src : open.front.src} width={open.front.w} height={open.front.h} alt={open.front.alt} style={{ '--a': open.front.w / open.front.h } as CSSProperties} />
            <div className="night-text">
              <h2 id="night-h">{open.title}</h2><p className="night-place">{open.place}</p>
              {open.text.map((t) => <p key={t}>{t}</p>)}
              {open.links.map((l) => <p key={l.href}><a className="act" href={l.href} target="_blank" rel="noreferrer">{l.label}</a></p>)}
              <p className="night-note">Date to come.{open.ours ? ' The poster was made for this site from a press photo. It is not the event’s flyer.' : ''}</p>
            </div>
            {open.media.length > 0 && <ul className="night-media">{open.media.filter((m) => !(open.print && m.kind === 'photo' && m === open.media.find((x) => x.kind === 'photo'))).map((m) => <li key={m.src} style={{ '--a': m.w / m.h } as CSSProperties}>{m.kind === 'clip' ? <Loop src={m.src} poster={m.still} w={m.w} h={m.h} label={m.alt} /> : <img src={m.src} width={m.w} height={m.h} alt={m.alt} loading="lazy" />}{m.caption && <span>{m.caption}</span>}</li>)}</ul>}
          </div>
        )}
      </dialog>
    </section>
  )
}

'use client'
import { useEffect, useRef, useState } from 'react'

/** On a phone the lists lie below their object: bring the object back into view when something is picked. */
export const backTo = (el: HTMLElement | null) => { if (innerWidth < 900) el?.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }) }

let line: Promise<unknown> = Promise.resolve() // one stage is made at a time, when the page has a quiet moment
const quiet = () => new Promise<void>((ok) => { // no scrolling for a moment, but never longer than a second
  const t0 = performance.now(); let y = scrollY
  const look = () => { if (scrollY === y || performance.now() - t0 > 1000) ok(); else { y = scrollY; setTimeout(look, 140) } }; setTimeout(look, 140)
})

/** Makes a 3D stage when its place in the page comes near, and frees it when the visitor is far away again. */
export function useStage<T extends { end(): void }>(make: (canvas: HTMLCanvasElement) => Promise<T>, near = '1400px') {
  const box = useRef<HTMLDivElement>(null), stage = useRef<T | null>(null), [ready, setReady] = useState(false), fn = useRef(make); fn.current = make
  useEffect(() => {
    const el = box.current!; let run = 0, canvas: HTMLCanvasElement | null = null
    const clear = () => { run++; stage.current?.end(); stage.current = null; canvas?.remove(); canvas = null; setReady(false) }
    const io = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) { if (stage.current && Math.abs(e.boundingClientRect.top) > innerHeight * 4) clear(); return }
      if (canvas) return
      const mine = ++run, c = (canvas = document.createElement('canvas')); c.setAttribute('aria-hidden', 'true'); el.appendChild(c)
      const made = line.then(quiet).then(() => { if (mine !== run) throw new Error('no longer needed'); return fn.current(c) }); line = made.catch(() => {})
      made.then((s) => { if (mine !== run) { s.end(); return } stage.current = s; setReady(true) }).catch((e) => { if (mine === run) { console.warn('3D left out:', e); c.remove() } })
    }, { rootMargin: `${near} 0px` })
    io.observe(el)
    return () => { io.disconnect(); clear() }
  }, [near])
  return { box, stage, ready }
}

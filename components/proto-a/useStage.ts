'use client'
import { useEffect, useRef, useState } from 'react'

/** On a phone the lists lie below their object: bring the object back into view when something is picked. */
export const backTo = (el: HTMLElement | null) => { if (innerWidth < 900) el?.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }) }

/** Makes a 3D stage when its place in the page comes near, and frees it when the visitor is far away again. */
export function useStage<T extends { end(): void }>(make: (canvas: HTMLCanvasElement) => Promise<T>, near = '900px') {
  const box = useRef<HTMLDivElement>(null), stage = useRef<T | null>(null), [ready, setReady] = useState(false), fn = useRef(make); fn.current = make
  useEffect(() => {
    const el = box.current!; let run = 0, canvas: HTMLCanvasElement | null = null
    const clear = () => { run++; stage.current?.end(); stage.current = null; canvas?.remove(); canvas = null; setReady(false) }
    const io = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) { if (stage.current && Math.abs(e.boundingClientRect.top) > innerHeight * 4) clear(); return }
      if (canvas) return
      const mine = ++run, c = (canvas = document.createElement('canvas')); c.setAttribute('aria-hidden', 'true'); el.appendChild(c)
      fn.current(c).then((s) => { if (mine !== run) { s.end(); return } stage.current = s; setReady(true) }).catch((e) => { console.warn('3D left out:', e); if (mine === run) { c.remove() } })
    }, { rootMargin: `${near} 0px` })
    io.observe(el)
    return () => { io.disconnect(); clear() }
  }, [near])
  return { box, stage, ready }
}

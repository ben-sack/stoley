'use client'
import { useEffect, useRef } from 'react'

const N = 19, src = (i: number) => `/proto-a/door/${String(i).padStart(2, '0')}.webp`

/** The way into the 3D room, and the end of the page. The door opens a little further as you come closer, and all the way for a pointer or the keyboard. */
export default function Door() {
  const link = useRef<HTMLAnchorElement>(null), canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const a = link.current!, c = canvas.current!, g = c.getContext('2d')!; if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
    let frames: HTMLImageElement[] = [], raf = 0, at = 0, goal = 0, shown = -1, inside = false, last = 0
    const paint = (now: number) => {
      raf = 0; const dt = Math.min((now - last) / 1000, 0.05); last = now; at += (goal - at) * (1 - Math.exp(-5 * dt))
      const i = Math.round(at), f = frames[i]; if (i !== shown && f?.complete && f.naturalWidth) { if (c.width !== f.naturalWidth) { c.width = f.naturalWidth; c.height = f.naturalHeight } g.drawImage(f, 0, 0); shown = i; c.style.opacity = '1' }
      if (Math.abs(goal - at) > 0.02) wake()
    }
    const wake = () => { if (!raf) { if (performance.now() - last > 100) last = performance.now(); raf = requestAnimationFrame(paint) } }
    const near = () => { const r = a.getBoundingClientRect(), p = Math.min(1, Math.max(0, (innerHeight - r.top) / r.height - 0.4) / 0.58); goal = inside ? N - 1 : p * (N - 1) * 0.72; if (frames.length) wake() }
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting && !frames.length) { frames = Array.from({ length: N }, (_, i) => { const m = new Image(); m.onload = () => { shown = -1; wake() }; m.src = src(i); return m }); near() } }, { rootMargin: '500px 0px' }); io.observe(a)
    const enter = () => { inside = true; near() }, leave = () => { inside = false; near() }
    a.addEventListener('pointerenter', enter); a.addEventListener('pointerleave', leave); a.addEventListener('focus', enter); a.addEventListener('blur', leave); addEventListener('scroll', near, { passive: true })
    return () => { io.disconnect(); cancelAnimationFrame(raf); a.removeEventListener('pointerenter', enter); a.removeEventListener('pointerleave', leave); a.removeEventListener('focus', enter); a.removeEventListener('blur', leave); removeEventListener('scroll', near) }
  }, [])
  return (
    <section className="door" aria-labelledby="door-h">
      <a ref={link} href="/after-hours/lab?move=free">
        <span className="door-pic"><img src={src(6)} width={1440} height={900} alt="" loading="lazy" /><canvas ref={canvas} aria-hidden="true" /></span>
        <span className="door-say"><strong id="door-h">Step inside</strong><span>His records, the turntable, the TV and a pool table.</span><span className="act">Go in</span></span>
      </a>
    </section>
  )
}

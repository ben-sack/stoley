'use client'
import { useEffect, useRef, useState } from 'react'

/** Our own pictures of the room's television corner. `g`: where the glass is in them, middle and size as shares of the picture. `at`: where that middle should stand in the window. */
const WIDE = { w: 1600, h: 1000, g: { x: 0.29, y: 0.525, w: 0.2432, h: 0.2919 }, at: 0.3 }
const TALL = { w: 390, h: 844, g: { x: 0.5, y: 0.475, w: 0.6498, h: 0.2252 }, at: 0.5 }
const UPRIGHT = '(max-aspect-ratio: 4/5)'
const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v)), soft = (k: number) => k * k * (3 - 2 * k)

/** The stage fills the window. Scroll, and it turns out to be the picture on his television. The page scrolls by itself; this only follows. */
export default function Opening() {
  const root = useRef<HTMLElement>(null), win = useRef<HTMLDivElement>(null), room = useRef<HTMLImageElement>(null), pic = useRef<HTMLDivElement>(null), video = useRef<HTMLVideoElement>(null)
  const hand = useRef<boolean | null>(null), [on, setOn] = useState(false)

  useEffect(() => {
    const el = root.current!, box = win.current!, img = room.current!, p = pic.current!, v = video.current!
    const calm = matchMedia('(prefers-reduced-motion: reduce)'), upright = matchMedia(UPRIGHT)
    let raf = 0, last = 0, y = scrollY, set = false, W = 0, H = 0, top = 0, tall = 0, was = -1
    const measure = () => { W = box.clientWidth; H = box.clientHeight; top = el.offsetTop; tall = el.offsetHeight; was = -1; place() }
    const place = () => {
      const far = Math.max(1, (tall - H) * 0.78) // the rest of the way the set just stands there
      const u = calm.matches ? +(scrollY - top > H * 0.5) : clamp((y - top) / far); film(u); if (u === was) return; was = u
      const k = soft(u), shot = upright.matches ? TALL : WIDE, { g } = shot
      // the room covers the window, moved sideways so that the set is where it should be
      const s = Math.max(W / shot.w, H / shot.h), iw = shot.w * s, ih = shot.h * s, ox = clamp(shot.at * W - g.x * iw, W - iw, 0), oy = clamp(H / 2 - g.y * ih, H - ih, 0)
      const end = { x: ox + g.x * iw, y: oy + g.y * ih, w: g.w * iw }, full = Math.max(W, (H * 4) / 3) * 1.004
      // even to the eye: the size changes by a constant factor
      const w = full * Math.pow(end.w / full, k), x = W / 2 + (end.x - W / 2) * k, my = H / 2 + (end.y - H / 2) * k, q = w / end.w
      img.style.width = `${iw}px`; img.style.height = `${ih}px`; img.style.transform = `translate(${x - g.x * iw * q}px, ${my - g.y * ih * q}px) scale(${q})`
      p.style.width = `${full}px`; p.style.height = `${full * 0.75}px`; p.style.transform = `translate(${x}px, ${my}px) translate(-50%, -50%) scale(${w / full})`
      el.style.setProperty('--pull', String(u)); el.dataset.tv = String(u > 0.6)
    }
    const film = (u: number) => { const see = u > 0.15 && scrollY < top + tall - H * 0.1 && !document.hidden; if (see !== set) { set = see; if (see && (hand.current ?? !calm.matches)) v.play().catch(() => {}); else v.pause() } }
    const frame = (now: number) => {
      const dt = Math.min(0.05, (now - last) / 1000); last = now
      if (calm.matches || Math.abs(scrollY - y) > innerHeight * 1.6) y = scrollY; else y += (scrollY - y) * (1 - Math.exp(-dt * 14)) // a jump by the menu is a cut
      if (Math.abs(scrollY - y) < 0.2) y = scrollY
      place(); raf = y === scrollY ? 0 : requestAnimationFrame(frame)
    }
    const wake = () => { if (!raf) { last = performance.now(); raf = requestAnimationFrame(frame) } }
    const near = () => { if (scrollY < top + tall + innerHeight || y < top + tall) wake() }
    const size = new ResizeObserver(measure); size.observe(box)
    addEventListener('scroll', near, { passive: true }); document.addEventListener('visibilitychange', place); calm.addEventListener('change', measure); upright.addEventListener('change', measure); measure()
    return () => { cancelAnimationFrame(raf); size.disconnect(); removeEventListener('scroll', near); document.removeEventListener('visibilitychange', place); calm.removeEventListener('change', measure); upright.removeEventListener('change', measure) }
  }, [])

  const toggle = () => { const v = video.current!; hand.current = v.paused; if (v.paused) void v.play().catch(() => {}); else v.pause() }
  return (
    <header className="entry" id="top" ref={root}>
      <div className="entry-win" ref={win}>
        <picture>
          <source media={UPRIGHT} type="image/avif" srcSet="/proto-a/open/tv-tall.avif" /><source media={UPRIGHT} srcSet="/proto-a/open/tv-tall.webp" />
          <source type="image/avif" srcSet="/proto-a/open/tv-wide-1600.avif 1600w, /proto-a/open/tv-wide.avif 2880w" sizes="150vw" />
          <img ref={room} className="entry-room" src="/proto-a/open/tv-wide-1600.webp" srcSet="/proto-a/open/tv-wide-1600.webp 1600w, /proto-a/open/tv-wide.webp 2880w" sizes="150vw" alt="" fetchPriority="low" decoding="async" />
        </picture>
        <div className="entry-pic" ref={pic}>
          <picture>
            <source type="image/avif" srcSet="/proto-a/open/stage-1000.avif 1000w, /proto-a/open/stage-1800.avif 1800w" sizes="(max-aspect-ratio: 4/3) 134vh, 100vw" />
            <img src="/proto-a/open/stage-1800.webp" srcSet="/proto-a/open/stage-1000.webp 1000w, /proto-a/open/stage-1800.webp 1800w" sizes="(max-aspect-ratio: 4/3) 134vh, 100vw" width={2131} height={1598} alt="The Pinnacle in Nashville from the back of a full floor: blue beams, and Stoley’s name in lights above the stage." fetchPriority="high" />
          </picture>
          <video ref={video} src="/proto-a/tv/brooklyn.mp4" muted loop playsInline preload="none" aria-label="Stoley at the decks at Brooklyn Store House, New York, facing the crowd. Without sound." onPlay={() => setOn(true)} onPause={() => setOn(false)} />
        </div>
        <button type="button" className="entry-tap" onClick={toggle}>{on ? 'Pause' : 'Play'}</button>
      </div>
      <div className="entry-say">
        <h1>House music built for the dance floor</h1>
        <p className="entry-who">Stoley. DJ and producer, Los Angeles.</p>
        <p className="acts"><a className="act" href="#music">Hear the music</a><a className="act line" href="#book">Book Stoley</a></p>
      </div>
    </header>
  )
}

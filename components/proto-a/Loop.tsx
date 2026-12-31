'use client'
import { useEffect, useRef, useState } from 'react'

/** A short silent clip in the page. It loads when it is near, plays while it is seen, and has a button to stop it. */
export default function Loop({ src, sources, poster, w, h, label }: { src?: string; /** Better ones first; the browser takes the first it can play. */ sources?: { src: string; type: string }[]; poster?: string; w: number; h: number; label: string }) {
  const v = useRef<HTMLVideoElement>(null), [on, setOn] = useState(false), hand = useRef<boolean | null>(null)
  useEffect(() => {
    const el = v.current!, calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting && (hand.current ?? !calm)) el.play().catch(() => {}); else el.pause() }, { threshold: 0.25 }); io.observe(el)
    return () => io.disconnect()
  }, [])
  return (
    <div className="loop">
      <video ref={v} src={src} poster={poster} width={w} height={h} muted loop playsInline preload="none" aria-label={`${label} Without sound.`} onPlay={() => setOn(true)} onPause={() => setOn(false)}>
        {sources?.map(s => <source key={s.src} {...s} />)}
      </video>
      <button type="button" className="tap" onClick={() => { const el = v.current!; hand.current = el.paused; if (el.paused) void el.play(); else el.pause() }}>{on ? 'Pause' : 'Play'}</button>
    </div>
  )
}

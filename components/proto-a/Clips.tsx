'use client'
import { useCallback, useEffect, useRef, useState } from 'react'
import { clips } from './content'
import type { TvStage } from './three/tv'
import { backTo, useStage } from './useStage'

export default function Clips() {
  const [at, setAt] = useState(0), [on, setOn] = useState(false), video = useRef<HTMLVideoElement>(null), hand = useRef<boolean | null>(null), seen = useRef(false), current = useRef(0)
  const toggle = useCallback(() => { const v = video.current!; hand.current = v.paused; if (v.paused) void v.play().catch(() => {}); else v.pause() }, [])
  const { box, stage, ready } = useStage<TvStage>(async (c) => { const { createTv } = await import('./three/tv'); return createTv(c, video.current!, clips[current.current], '#17100c', toggle) })

  useEffect(() => { // on while somebody is looking
    const v = video.current!, calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    const io = new IntersectionObserver(([e]) => { seen.current = e.isIntersecting; stage.current?.power(e.isIntersecting); if (e.isIntersecting && (hand.current ?? !calm)) v.play().catch(() => {}); else v.pause() }, { threshold: 0.35 }); io.observe(box.current!)
    return () => io.disconnect()
  }, [box, stage])
  useEffect(() => { if (ready) stage.current?.power(seen.current) }, [ready, stage])

  const tune = (i: number) => {
    const v = video.current!; current.current = i; setAt(i); stage.current?.tune(clips[i], i)
    v.src = `/proto-a/clips/${clips[i].id}.mp4`; v.poster = `/proto-a/clips/${clips[i].id}.webp`; hand.current = true; v.play().catch(() => {})
  }
  const c = clips[at]
  return (
    <section className="clips" id="clips" aria-labelledby="clips-h">
      <h2 id="clips-h">Clips</h2>
      <div className={`tv${ready ? ' is-ready' : ''}`} ref={box}>
        <video ref={video} src={`/proto-a/clips/${clips[0].id}.mp4`} poster={`/proto-a/clips/${clips[0].id}.webp`} width={c.w} height={c.h} style={{ objectPosition: `50% ${c.mid * 100}%` }} muted loop playsInline preload="none" aria-label={`${c.title}, ${c.place}. Without sound.`} onPlay={() => setOn(true)} onPause={() => setOn(false)} />
      </div>
      <div className="channels">
        <ol>{clips.map((x, i) => <li key={x.id}><button type="button" aria-pressed={i === at} onClick={() => { tune(i); backTo(box.current) }}><b>{x.title}</b> <span>{x.place}</span></button></li>)}</ol>
        <p><button type="button" className="act line" onClick={toggle}>{on ? 'Pause' : 'Play'}</button> <span>Picture only, no sound.</span></p>
      </div>
    </section>
  )
}

'use client'
import { useCallback, useEffect, useRef, useState } from 'react'
import Player from './Player'
import { releases } from './content'
import type { MusicStage } from './three/music'
import { backTo, useStage } from './useStage'

export default function Music() {
  const [at, setAt] = useState(0), [deck, setDeck] = useState(-1), [moving, setMoving] = useState(false), [player, setPlayer] = useState(-1), [playing, setPlaying] = useState(false)
  const now = useRef({ at: 0, deck: -1 }); now.current = { at, deck }
  const api = useRef<MusicStage | null>(null), wantPlay = useRef(false), section = useRef<HTMLElement>(null)

  const browse = useCallback((i: number) => { setAt(i); api.current?.browse(i) }, [])
  const choose = useCallback((i: number, play = false) => {
    setAt(i); wantPlay.current = play
    if (now.current.deck !== i) { setPlayer(-1); setPlaying(false); api.current?.play(false, 0) }
    if (!api.current) { setDeck(i); if (play) setPlayer(i); return }
    if (now.current.deck !== i) setMoving(true)
    api.current.choose(i)
  }, [])
  const landed = useCallback((i: number) => { setDeck(i); setMoving(false); if (wantPlay.current) { wantPlay.current = false; setPlayer(i) } }, [])

  const { box, stage, ready } = useStage<MusicStage>(async (c) => {
    const { createMusic } = await import('./three/music')
    return createMusic(c, releases, { browse, choose: (i) => choose(i), landed, deck: () => { if (now.current.deck >= 0) setPlayer(now.current.deck) } }, '#f2a33a')
  })
  // The first record goes on by itself once the visitor can see it, so that everybody sees what the page can do
  useEffect(() => {
    if (!ready) { api.current = null; return }
    api.current = stage.current; api.current!.browse(now.current.at)
    if (now.current.deck >= 0) { setMoving(true); api.current!.choose(now.current.deck); return }
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { io.disconnect(); setTimeout(() => { if (now.current.deck < 0) choose(now.current.at) }, 700) } }, { threshold: 0.6 })
    io.observe(box.current!); return () => io.disconnect()
  }, [ready, stage, box, choose])
  const state = useCallback((yes: boolean, p: number) => { setPlaying(yes); api.current?.play(yes, p) }, [])

  const r = releases[at], onIt = deck === at && !moving
  return (
    <section className="music" id="music" aria-labelledby="music-h" ref={section}>
      <h2 id="music-h">Music</h2>
      <div className={`music-stage${ready ? ' is-ready' : ''}`} ref={box}>
        <picture className="stage-still"><source media="(max-width: 899px)" srcSet="/proto-a/stills/music-tall.webp" /><img src="/proto-a/stills/music-wide.webp" alt="" loading="lazy" /></picture>
      </div>
      <div className="now">
        <p className="now-title">{r.title}</p>
        <p className="now-facts">{r.by ? `${r.by[0].toUpperCase()}${r.by.slice(1)}. ` : ''}{r.type}, {r.year}. {r.label}{r.label === 'Independent' ? ' release' : ''}.</p>
        <p className="acts">
          <button type="button" className="act" onClick={() => choose(at, true)} disabled={player === at && onIt}>{player === at && onIt ? (playing ? 'Playing' : 'On the deck') : 'Play it here'}</button>
          <a className="act line" href={r.href} target="_blank" rel="noreferrer">Open in {r.site}</a>
          {r.video && <a className="more" href={r.video} target="_blank" rel="noreferrer">Watch the video</a>}
        </p>
        <div className="now-player">{player >= 0 && player === deck ? <Player release={releases[player]} onState={state} /> : <p>Drag through the crate and tap a cover, or pick from the list. Play it here brings in {r.site}’s own player.</p>}</div>
        <p className="quiet" role="status">{moving ? '' : deck >= 0 ? `${releases[deck].title} is on the turntable` : ''}</p>
      </div>
      <ol className="list" aria-label="All 15 releases, newest first">
        {releases.map((x, i) => (
          <li key={x.id} data-on={i === at || undefined} data-deck={i === deck || undefined}>
            <button type="button" onClick={() => { choose(i); backTo(section.current) }} onPointerEnter={(e) => { if (e.pointerType === 'mouse' && !moving) browse(i) }} onFocus={(e) => { if (e.currentTarget.matches(':focus-visible')) browse(i) }} aria-label={`Put ${x.title} on the turntable`}><b>{x.title}</b>{x.by && <i> {x.by}</i>}</button>
            <span>{x.year}</span><a href={x.href} target="_blank" rel="noreferrer" aria-label={`${x.title} on ${x.site}`}>{x.site}</a>
          </li>
        ))}
      </ol>
    </section>
  )
}

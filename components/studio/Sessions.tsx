'use client'
import { useCallback, useEffect, useRef, useState } from 'react'
import dynamic from 'next/dynamic'
import { flushSync } from 'react-dom'
import { sound } from '@/lib/studio/sound'
import * as filmSound from '@/lib/studio/film'
import { createGroove } from '@/lib/studio/groove/player'
import { createKeys } from '@/lib/studio/keys'
import { KeysPanel } from './KeysPanel'
import { GroovePanel } from './instrument/GroovePanel'
import Road from './Road'
import LookPanel from './LookPanel'
import { createLook } from '@/lib/studio/look'
import Player from '../proto-a/Player'
import { releases, type Release } from '../proto-a/content'
import type { Session } from '@/lib/studio/session'
import { follow, manifest } from './scroll'
import { pages } from './pages'

const Studio = dynamic(() => import('./Studio'), { ssr: false })

// The instrument index also imports Three. Mount the same player here so
// the server-rendered panel doesn't load the canvas code on first paint.
function useGroove() {
  const [groove] = useState(createGroove)
  useEffect(groove.mount, [groove])
  return groove
}

export default function Sessions({ audio }: { audio: boolean }) {
  const groove = useGroove()
  const [keys] = useState(createKeys)
  useEffect(keys.mount, [keys])
  const root = useRef<HTMLElement>(null)
  const video = useRef<HTMLVideoElement>(null)
  const [session, setSession] = useState<Session>()
  const [near, setNear] = useState(false), [active, setActive] = useState(false)
  const [ready, setReady] = useState(false), [failed, setFailed] = useState(false)
  const [calm, setCalm] = useState(false)
  const [release, setRelease] = useState<Release | null>(null)
  const [open, setOpen] = useState(false), [playing, setPlaying] = useState(false)
  const [busy, setBusy] = useState(false), [film, setFilm] = useState(false)
  const [making, setMaking] = useState(false), [atKeys, setAtKeys] = useState(false), [looking, setLooking] = useState(false)
  const [loud, setLoud] = useState(false)
  const live = useRef<Session>()
  // The provider can be ready before the deferred scene or even its manifest.
  const transport = useRef({ playing: false, progress: 0, cued: false })
  // The music waits for the needle, wherever there is one to be seen.
  const needle = useRef({ down: Promise.resolve(), lowered: () => {} })
  const skip = useRef<HTMLButtonElement>(null)
  const focus = useRef<HTMLElement | null>(null)
  const stop = useCallback(() => {
    sound.release('record')
    transport.current.playing = transport.current.cued = false
    transport.current.progress = 0
    setOpen(false)
    setPlaying(false)
  }, [])
  const choose = useCallback((r: Release) => {
    stop()
    focus.current = document.activeElement as HTMLElement
    setRelease(r)
    root.current!.querySelector('#music')!.scrollIntoView({ behavior: 'instant' })
    // The deck asks where the page stands as soon as the record is chosen.
    // Don't let it read the place from before this jump and skip the hands.
    live.current?.sync?.()
  }, [stop])
  const play = () => {
    // Removing the embed synchronously ends its audio before the groove
    // transport is created, including a player still waiting on its API.
    sound.claim('record', () => flushSync(stop))
    needle.current.down = new Promise(done => { needle.current.lowered = done })
    if (!live.current?.change || failed) needle.current.lowered()
    setOpen(true)
  }
  // A record that is taken off the shelf is played.
  const pick = (r: Release) => { choose(r); play() }
  const toggle = () => {
    // His hand takes the needle off, and the music ends as it leaves the
    // record. Pressed again, or with nothing to be seen, it ends at once.
    if (open) return !calm && live.current?.lift?.() ? undefined : stop()
    if (!release) choose(releases[0])
    play()
  }
  const latest = useRef({ toggle, pick })
  latest.current = { toggle, pick }
  useEffect(() => {
    const quiet = () => { stop(); filmSound.stop() }
    const hide = () => { if (document.hidden) quiet() }
    addEventListener('pagehide', quiet)
    document.addEventListener('visibilitychange', hide)
    return () => {
      removeEventListener('pagehide', quiet)
      document.removeEventListener('visibilitychange', hide)
      filmSound.stop()
      sound.release('record')
    }
  }, [stop])
  useEffect(() => {
    const el = root.current!
    const controller = new AbortController()
    // The page starts on the moving stage and carries the same clip into the
    // television. Until it plays, its first frame stands there.
    const v = video.current!
    const shape = matchMedia('(max-aspect-ratio: 7/10)').matches ? 'tall' : 'wide'
    // Ten bits keep the dark blues smooth. Safari has them in HEVC, the
    // others in AV1.
    const plays = (codecs: string) => v.canPlayType(`video/mp4; codecs="${codecs}"`) === 'probably'
    const kind = plays('av01.0.12M.10') ? 'av1' : plays('hvc1.2.4.L150.B0') ? 'hevc' : 'h264'
    v.src = `/studio/open/name-${shape}-${kind}.mp4`
    // One swipe, one scene. Phones have it from the start, ?scroll=snap tries
    // it on a computer and ?scroll=free turns it off.
    const scroll = new URLSearchParams(location.search).get('scroll')
    const paged = scroll === 'snap' || scroll !== 'free' && matchMedia('(max-width: 899px)').matches
    const unpage = paged ? pages(el, () => el.dataset.busy === 'true') : undefined
    let off: (() => void) | undefined
    manifest(controller.signal).then(scene => {
      if (controller.signal.aborted) return
      const s: Session = {
        scene, path: { pull: 0, room: 0, listen: 0, keys: 0, make: 0, look: 0 }, look: createLook(scene.cameras), octave: 0, video: video.current!,
        transport: transport.current, panel: el.querySelector('.catalog')!, tool: el.querySelector('.tool')!,
        card: el.querySelector('.keys-card')!, setMaking, setPlaying: setAtKeys, setLooking,
        hear: share => { groove.fade(share); keys.fade(share) },
        select: r => latest.current.pick(r), halt: stop, setBusy, ready: () => { setReady(true); requestAnimationFrame(() => live.current?.sync?.()) },
        toggle: () => latest.current.toggle(), lowered: () => needle.current.lowered(), progress: n => el.style.setProperty('--load', String(n)),
        fail: () => { needle.current.lowered(); setFailed(true); setReady(false); setBusy(false) },
      }
      live.current = s
      setSession(s)
      off = follow(el, s, () => setNear(true), setActive, setCalm)
    }).catch(() => { if (!controller.signal.aborted) setFailed(true) })
    return () => { controller.abort(); off?.(); unpage?.() }
  }, [choose, groove, keys])
  useEffect(() => {
    const escape = (e: KeyboardEvent) => {
      if (e.key !== 'Escape' || document.querySelector('dialog[open]')) return
      if (session?.change?.active) session.change.skip()
      else if (session?.look.spot) session.look.visit(null)
      else if (sound.current() === 'film') filmSound.stop()
      else if (sound.current() === 'keys') keys.stop()
      else if (groove.get().playing) groove.stop()
      else stop()
    }
    document.addEventListener('keydown', escape)
    return () => document.removeEventListener('keydown', escape)
  }, [session, stop, groove, keys])
  useEffect(() => {
    if (busy) {
      if (document.activeElement !== document.body) focus.current = document.activeElement as HTMLElement
      skip.current?.focus({ preventScroll: true })
    } else if (focus.current) {
      if (document.activeElement === document.body) focus.current.focus({ preventScroll: true })
      focus.current = null
    }
  }, [busy])
  const state = (on: boolean, progress: number) => {
    if (on && sound.current() !== 'record') return
    transport.current.progress = progress
    if (transport.current.playing !== on) {
      transport.current.playing = on
      setPlaying(on)
    }
  }
  const current = release ?? releases[0]
  return <>
    <a className="skip" href="#music">Skip to the music</a>
    <nav className="bar" aria-label="Main">
      <a className="bar-logo" href="#top"><img src="/site/photos/logo-cream.webp" alt="Stoley" width={1000} height={468} /></a>
      <a href="#music">Music</a><a href="#shows">Shows</a><a href="#press">Press kit</a><a href="#book">Book</a>
    </nav>
    <main>
      <article className="entry studio-film" ref={root} data-ready={ready} data-busy={busy} data-open="video" id="top">
        <div className="entry-win">
          <picture>
            <source media="(max-aspect-ratio: 9/10)" type="image/avif" srcSet="/studio/stills/start-tall-780.avif 780w, /studio/stills/start-tall.avif 1170w" />
            <source media="(max-aspect-ratio: 9/10)" srcSet="/studio/stills/start-tall.webp" />
            <source type="image/avif" srcSet="/studio/stills/start-wide-1600.avif 1600w, /studio/stills/start-wide.avif 2880w" />
            <img className="entry-room" alt="" src="/studio/stills/start-wide-1600.webp" />
          </picture>
          <div className="entry-pic">
            <picture>
              <source media="(max-aspect-ratio: 7/10)" type="image/avif" srcSet="/studio/open/first-tall.avif" />
              <source media="(max-aspect-ratio: 7/10)" srcSet="/studio/open/first-tall.webp" />
              <source type="image/avif" srcSet="/studio/open/first-wide.avif" />
              <img src="/studio/open/first-wide.webp" alt="Stoley’s name in lights above the stage at The Pinnacle, Nashville." fetchPriority="high" />
            </picture>
            <video ref={video} muted loop playsInline preload="none" aria-label="Stoley’s name above the stage at The Pinnacle, Nashville. Silent."
              onLoadedData={e => { e.currentTarget.dataset.loaded = 'true' }}
              onPlay={() => setFilm(true)} onPause={() => setFilm(false)} />
          </div>
          {near && failed && <picture className="still">
            <source media="(max-aspect-ratio: 9/10)" srcSet="/studio/stills/room-tall-780.webp" />
            <img src="/studio/stills/room-wide-1600.webp" alt="Record shelf, turntable and production desk in a studio at night." />
          </picture>}
          {near && failed && making && <img className="still machine" src="/studio/stills/instrument-1600.webp" alt="STOLEY-01" />}
          <div className="world" aria-hidden="true" onPointerMove={e => {
            const tag = e.currentTarget.nextElementSibling as HTMLElement
            const name = e.currentTarget.dataset.name ?? ''
            tag.textContent = name
            tag.style.transform = `translate(${e.clientX}px, ${e.clientY}px)`
          }}>
            {near && session && !failed && <Studio {...{ session, active, release, wanted: open, playing, calm, groove, keys, making, atKeys, looking }} />}
          </div>
          <div className="names" aria-hidden="true" />
          {near && !ready && !failed && <div className="tuning" role="status"><i /><span>Warming up the studio</span></div>}
          <LookPanel session={session} on={looking} />
          <div className="film-tools">
          {audio && <button className="entry-tap" aria-pressed={loud} onClick={() => {
            if (loud) return filmSound.stop()
            const v = video.current!
            v.dataset.pause = 'false'
            void v.play().catch(() => {})
            void filmSound.start(setLoud)
          }}>{loud ? 'Sound off' : 'Sound on'}</button>}
          <button className="entry-tap" onClick={() => {
            const v = video.current!
            if (!v.paused) filmSound.stop()
            v.dataset.pause = String(!v.paused)
            if (v.paused) void v.play().catch(() => {})
            else v.pause()
          }}>{film ? 'Pause' : 'Play'} clip</button>
          </div>
          {busy && <button className="bypass act" ref={skip} onClick={() => session?.change?.skip()}>Skip change</button>}
        </div>
        <i className="stop" />
        <header className="entry-say">
          <h1><span className="said">Stoley, </span>DJ · Producer · Los Angeles</h1>
          <p className="acts"><a href="#music" className="act">Hear the music</a><a href="#book" className="act line">Book Stoley</a></p>
        </header>
        <section id="music" className="listen">
          <div className="catalog">
            <h2>Listen</h2>
            <div className="choice">
              {current.cover && <img src={current.cover} width={92} height={92} alt="" loading="lazy" />}
              <div><h3>{current.title}</h3><small>{current.by ?? current.label} · {current.year}</small></div>
            </div>
            <div className="acts">
              <button className="act" onClick={toggle}>{open ? 'Stop' : 'Play'}</button>
              <a href={current.href} target="_blank" rel="noreferrer">Open in {current.site} ↗</a>
              <a href="#keys">Make ↓</a>
            </div>
            {open && <Player release={current} onState={state} when={() => needle.current.down} />}
            <ol aria-label="Releases">{releases.map(r => <li key={r.id}>
              <button onClick={() => pick(r)} aria-pressed={release === r}>
                {r.cover ? <img src={r.cover.replace('/site/', '/studio/')} srcSet={`${r.cover.replace('/site/', '/studio/')} 128w, ${r.cover.replace('/site/', '/studio/').replace('.webp', '-288.webp')} 288w`} sizes="(max-width: 899px) 92px, 40px" width={40} height={40} alt="" loading="lazy" /> : <span className="plain" />}
                <b>{r.title}</b><span>{r.year}</span>
              </button>
            </li>)}</ol>
          </div>
        </section>
        <section id="keys" aria-label="Keys">
          <div className="keys-card">
            <h2>Play</h2>
            <KeysPanel keys={keys} groove={groove} here={atKeys} onOctave={n => { if (live.current) live.current.octave = n }} />
          </div>
        </section>
        <section id="make" aria-label="Make">
          <div className="tool">
            <h2>Make</h2>
            <GroovePanel groove={groove} here={making} />
          </div>
        </section>
        <section id="look" aria-label="The room" />
      </article>
      <div className="road"><Road /></div>
    </main>
  </>
}

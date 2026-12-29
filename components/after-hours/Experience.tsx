'use client'
import dynamic from 'next/dynamic'
import { Component, useCallback, useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from 'react'
import { Playback } from '@/lib/after-hours/playback'
import { VIEWS, type ViewName } from '@/lib/after-hours/scene-manifest'
import { PoolGame } from '@/lib/after-hours/pool/game'
import { poolSounds } from '@/lib/after-hours/pool/sounds'
import { TV_NODES } from '@/lib/after-hours/tv/nodes'
import { Television } from '@/lib/after-hours/tv/player'
import { EffectsMute, MusicSwitch, Player, RecordPanel, RecordSelector, ZoneMenu, btn, type Changing } from './Controls'
import { FlatPool } from './pool/FlatPool'
import Loader from './Loader'
import { PoolControls } from './pool/PoolControls'
import { TvControls } from './tv/TvControls'
import { PosterList } from './posters/PosterList'
import PosterPanel from './posters/PosterPanel'
import { POSTER_IDS, type PosterId } from '@/lib/after-hours/posters/content'
import type { FreeHooks, Walker, WalkerState } from '@/lib/after-hours/free/walker'
import { BOOKS, thingOf } from '@/lib/after-hours/free/things'
import type { ZoneStatus } from './zones/ZoneLayer'

const Reader = dynamic(() => import('./books/Book'), { ssr: false })
const BookList = dynamic(() => import('./books/Book').then((m) => m.BookList), { ssr: false })
const Scene = dynamic(() => import('./Scene'), { ssr: false })
/** Longest wait for the back room before the visitor is let in, ms. */
const SLOW = 6000
type Mode = 'pending' | '3d' | 'simple'

class Boundary extends Component<{ onError: () => void; children: ReactNode }, { bad: boolean }> {
  state = { bad: false }
  static getDerivedStateFromError() { return { bad: true } }
  componentDidCatch() { this.props.onError() }
  render() { return this.state.bad ? null : this.props.children }
}

function hasWebGL2() {
  try {
    const gl = document.createElement('canvas').getContext('webgl2')
    gl?.getExtension('WEBGL_lose_context')?.loseContext()
    return !!gl
  } catch { return false }
}

/** `free`: walking about, with the visitor's own hands. The room at /room has it; in the lab it needs ?move=free. */
export default function Experience({ free = false }: { free?: boolean }) {
  // One of each for the whole visit. The 3D room and the simple view show the same ones, so changing over loses nothing.
  const [{ playback, sound, tv, pool }] = useState(() => {
    const playback = new Playback(), sound = playback.soundOwner()
    return { playback, sound, tv: new Television(TV_NODES, sound), pool: new PoolGame() }
  })
  const state = useSyncExternalStore(playback.subscribe, playback.get, playback.get)
  const { programme, effectsMuted } = useSyncExternalStore(sound.subscribe, sound.get, sound.get)
  const [mode, setMode] = useState<Mode>('pending')
  const [notice, setNotice] = useState<string | null>(null)
  const [view, setView] = useState<ViewName>('overview')
  const [ready, setReady] = useState(false)
  const [reduced, setReduced] = useState(false)
  const [opts, setOpts] = useState<{ stats: boolean; bare: boolean; free: boolean; enter: boolean; quality: 'auto' | 'high' | 'low' }>({ stats: false, bare: false, free: false, enter: false, quality: 'auto' })
  const [walking, setWalking] = useState(false)
  const [skips, setSkips] = useState(0)
  /** On the long way out of the back room. */
  const [far, setFar] = useState(false)
  const [zones, setZones] = useState<ZoneStatus>({})
  /** A record is being changed in first person. */
  const [changing, setChanging] = useState<Changing | null>(null)

  useEffect(() => {
    const q = new URLSearchParams(window.location.search)
    const quality = q.get('quality'), walks = free || q.get('move') === 'free'
    setOpts({ stats: q.has('stats'), bare: q.has('bare'), free: walks, enter: walks && !q.has('bare') && !q.has('stay') && !q.has('view'), quality: quality === 'high' || quality === 'low' ? quality : 'auto' })
    if (q.has('stats')) (window as unknown as Record<string, unknown>).__afterHoursStations = tv.stations // tests add a stand-in clip here
    const v = q.get('view'); if (v && v in VIEWS) setView(v as ViewName)
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)')
    const onMq = () => setReduced(mq.matches)
    onMq(); mq.addEventListener('change', onMq)
    if (q.has('simple')) setMode('simple')
    else if (hasWebGL2()) setMode('3d')
    else { setMode('simple'); setNotice('This browser can’t show the 3D room, so here is everything on a flat page.') }
    return () => mq.removeEventListener('change', onMq)
  }, [tv, free])

  useEffect(() => () => { tv.dispose(); playback.dispose() }, [playback, tv])
  useEffect(() => poolSounds(pool, sound.effects), [pool, sound])
  useEffect(() => { if (opts.free && mode === '3d') return // the rig sets it by distance
    playback.setRoom(mode === '3d' ? VIEWS[view][programme === 'tv' ? 'tvRoom' : 'room'] : 1) }, [playback, view, mode, programme, opts.free])

  const moved = useRef(false)
  // The way in needs no click. The loader stays until the whole room is there and has been drawn once, so that the walk up to the records does not
  // stutter; a slow line does not keep anybody out for longer than SLOW after the first view. `?stay` leaves the visitor standing at the door.
  const [warm, setWarm] = useState(false), [inside, setInside] = useState(false)
  const onWarm = useCallback(() => setWarm(true), [])
  useEffect(() => { if (!ready || warm) return; const t = setTimeout(() => setWarm(true), SLOW); return () => clearTimeout(t) }, [ready, warm])
  const loaded = ready && (warm || !opts.enter), parts = Object.values(zones), came = parts.filter((s) => s === 'ready' || s === 'error').length
  // ---- ?move=free. The walker decides where the visitor is; `view` follows it, so everything below works the same either way.
  const [walker, setWalker] = useState<Walker | null>(null)
  useEffect(() => { walker?.setZones(zones) }, [walker, zones])
  const [person, setPerson] = useState<WalkerState | null>(null)
  const opened = person?.mode === 'focus' ? person.thing?.opens : null
  const book = opened?.kind === 'book' ? opened.book : null
  const [poster, setPoster] = useState<PosterId | null>(null)
  const [hint, setHint] = useState(true)
  const onMoved = useCallback(() => setHint(false), [])
  const [hooks] = useState<FreeHooks>(() => ({
    // The panel shows for as long as the poster is in use: closing it, Escape, Back and scrolling out are all walker.leave()
    onFocusPoster: (id) => setPoster(POSTER_IDS.find((p) => p === id) ?? null),
    onTurntablePov: () => {}, // HOOK: show the hands while true
  }))
  useEffect(() => {
    if (!walker) { setPerson(null); return }
    const read = () => {
      const s = walker.get(), at = s.mode === 'focus' && s.thing?.opens.kind === 'view' ? s.thing.opens.view : 'overview'
      setPerson(s); setView(at); setWalking(s.mode === 'settle' || (s.mode === 'travel' && !!s.thing))
      if (s.mode !== 'free') moved.current = true
    }
    read()
    return walker.subscribe(read)
  }, [walker])

  useEffect(() => {
    if (!walker || !loaded || inside) return
    if (!opts.enter) { setInside(true); return }
    // while the record makes way; with less motion the walker is simply there
    const t = setTimeout(() => { setInside(true); if (walker.get().mode === 'free') walker.use(thingOf('cabinet')!) }, 500)
    return () => clearTimeout(t)
  }, [walker, loaded, inside, opts.enter])
  /** On the way in there is nothing to press yet. */
  const [arrived, setArrived] = useState(false), off = useRef(false)
  useEffect(() => {
    if (!inside || !person) return
    if (person.mode === 'travel' || person.mode === 'settle') off.current = true
    if (person.mode === 'focus' || (person.mode === 'free' && off.current)) setArrived(true) // there, or stopped on the way
  }, [inside, person])
  const entering = opts.enter && !arrived

  // `walking` is set here as well as by the camera, so that controls for the place ahead never flash up before the first step.
  const go = useCallback((v: ViewName) => { if (walker) { const t = thingOf(v); if (t) walker.use(t); else walker.leave() } else if (v !== view) { moved.current = true; setFar(view === 'pool' || view === 'lounge' || (far && walking)); setWalking(true); setView(v) } }, [view, walker, far, walking])
  // The buttons bring you there quickly; leaving is then a step back instead of the whole way.
  const quick = useCallback((v: ViewName) => { const t = thingOf(v); if (walker && t) walker.use(t, true); else go(v) }, [go, walker])
  const back = useCallback(() => { if (walker) walker.leave(); else go(view === 'deck' ? 'cabinet' : 'overview') }, [go, view, walker])
  const skipWalk = useCallback(() => { if (walker) walker.skip(); else setSkips((n) => n + 1) }, [walker])
  // The button that was pressed is often gone after the press. If that left the focus nowhere, put it on Skip during the walk and on the controls
  // on arrival, so that the next Tab continues from there. Focus somebody has put elsewhere stays.
  // Walking about with the mouse, focus stays where it is: moving it would only draw a ring round a button nobody asked for.
  const byKey = useRef(true)
  useEffect(() => {
    const key = () => { byKey.current = true }, point = () => { byKey.current = false }
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', point, true)
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', point, true) }
  }, [])
  const skip = useRef<HTMLButtonElement>(null), panel = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (mode !== '3d' || !moved.current || (walker && !byKey.current) || (document.activeElement && document.activeElement !== document.body)) return
    const at = walking ? skip.current : panel.current
    at?.focus({ preventScroll: true })
  }, [mode, view, walking, walker, entering])
  useEffect(() => {
    if (mode !== '3d') return
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') back() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [mode, back])

  const fail = useCallback(() => { setMode('simple'); setNotice('The 3D room stopped working, so here is everything on a flat page. Your music is unaffected.') }, [])
  const onReady = useCallback(() => setReady(true), [])
  const select = playback.select
  const heard = state.status === 'playing' || state.status === 'paused'
  const back3d = view === 'pool' || view === 'lounge'
  const music = back3d && programme !== 'tv' && heard && <MusicSwitch state={state} playback={playback} />
  const effects = <EffectsMute muted={effectsMuted} onMute={sound.effects.setMuted} />

  if (mode === 'simple') return (
    <div className="absolute inset-0 overflow-y-auto bg-[#171411] font-mono">
      <div className="mx-auto max-w-4xl px-5 py-10">
        <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <h1 className="text-xl text-[#F6ECDA]"><a href="/">Stoley</a></h1>
          <div className="flex flex-wrap gap-2">
            {effects}
            <button type="button" className={btn} onClick={() => { setNotice(null); setReady(false); setWalking(false); setZones({}); setMode('3d') }}>Open the 3D room</button>
          </div>
        </div>
        {notice && <p role="alert" className="mb-6 text-sm text-[#E9C48F]">{notice}</p>}
        <div className="sticky top-0 z-10 mb-8 border-y border-[#C0A17A]/25 bg-[#171411] py-4"><Player state={state} playback={playback} /></div>
        <h2 className="mb-4 text-lg text-[#F6ECDA]">Records</h2>
        <RecordSelector state={state} onSelect={select} large />
        <h2 className="mb-4 mt-14 text-lg text-[#F6ECDA]">Pool table</h2>
        {/* Fit the table between the sticky player and the shot controls. */}
        <div className="mx-auto mb-4 aspect-[137/236] max-h-[max(14rem,100svh-24rem)] w-full sm:aspect-[236/137] sm:max-h-[max(15rem,100svh-19rem)]"><FlatPool game={pool} active reduced={reduced} /></div>
        <PoolControls game={pool} sound={sound} />
        <h2 className="mb-4 mt-14 text-lg text-[#F6ECDA]">Television</h2>
        <TvControls tv={tv} simple reduced={reduced} />
        <h2 className="mb-4 mt-14 text-lg text-[#F6ECDA]">Posters</h2>
        <PosterList />
        <h2 className="mb-4 mt-14 text-lg text-[#F6ECDA]">Books</h2>
        <BookList />
      </div>
    </div>
  )

  return (
    <div className="absolute inset-0 font-mono" data-ready={ready} data-view={view} data-status={state.status} data-walking={walking} data-mode={person?.mode} data-thing={person?.thing?.id} data-panel={poster ?? undefined}>
      {mode === '3d' && (
        <div className={`absolute inset-0 transition-opacity duration-700 ${ready ? 'opacity-100' : 'opacity-0'}`}>
          <Boundary onError={fail}>
            <Scene view={view} state={state} playback={playback} reduced={reduced} stats={opts.stats} quality={opts.quality}
              onView={go} onSelect={select} onReady={onReady} onLost={fail}
              sound={sound} tv={tv} pool={pool} skips={skips} onWalking={setWalking} onZones={setZones} onChanging={setChanging}
              free={opts.free} hooks={hooks} onWalker={setWalker} onMoved={onMoved} onWarm={onWarm} />
          </Boundary>
        </div>
      )}
      {!opts.bare && <Loader share={ready ? 0.55 + (0.45 * came) / Math.max(12, parts.length) : 0.5 * Math.min(1, came / 4)} done={loaded} reduced={reduced} />}
      {!opts.bare && (
        <div className={`contents ${entering ? '[&>*]:invisible' : ''}`}>
          <header className="pointer-events-none absolute inset-x-0 top-0 flex flex-wrap items-start justify-between gap-2 bg-gradient-to-b from-black/60 to-transparent p-4 pb-10 sm:p-6 sm:pb-12">
            <h1 className={`pt-3 text-sm text-[#F6ECDA] ${view === 'overview' && !poster && !book ? '' : 'sr-only sm:not-sr-only sm:pt-3'}`}><a href="/" className="pointer-events-auto">Stoley</a></h1>
            <div className={`pointer-events-auto ml-auto flex flex-wrap justify-end gap-2 ${book ? '[&>button]:px-2 sm:[&>button]:px-4' : ''}`}>
              {walking && far && !back3d && view !== 'overview' && <button ref={skip} type="button" className={`${btn} bg-black/50`} onClick={skipWalk}>Skip walk</button>}
              {view === 'cabinet' && <button type="button" className={`${btn} bg-black/50`} onClick={() => go('deck')}>Turntable</button>}
              {(view !== 'overview' || poster || book) && <button type="button" className={`${btn} bg-black/50`} onClick={back}>Back</button>}
              {effects}
              <button type="button" className={`${btn} bg-black/50`} onClick={() => setMode('simple')}>Simple view</button>
            </div>
            {back3d && (
              <div className="pointer-events-auto flex w-full flex-wrap gap-2">
                <ZoneMenu view={view} onView={quick} />
                {walking && <button ref={skip} type="button" className={`${btn} bg-black/50`} onClick={skipWalk}>Skip walk</button>}
                {/* under the others, clear of the posters; a phone has no room there and gets it below */}
                {music && <div className="hidden w-full sm:block">{music}</div>}
              </div>
            )}
          </header>
          <div ref={panel} tabIndex={-1} className="pointer-events-none absolute inset-x-0 bottom-0 outline-none bg-gradient-to-t from-black/90 via-black/70 to-transparent p-4 pt-12 sm:p-6 sm:pt-14">
            {music && !walking && <div className="pointer-events-auto mb-2 flex justify-center sm:hidden">{music}</div>}
            {poster || book ? null : view === 'overview' ? (
              <>
              {opts.free && ready && hint && <p className="mb-3 text-sm text-[#CDBB9E]"><span className="hidden [@media(pointer:fine)]:inline">Drag to look. Walk with W A S D or the arrow keys, by scrolling, or by clicking the floor. Click a thing to use it.</span><span className="[@media(pointer:fine)]:hidden">Drag to look. Tap a thing to use it.</span></p>}
              {person?.waiting && <p role="status" className="mb-3 text-sm text-[#F1E6D2]">Opening the back room</p>}
              <div className="pointer-events-auto flex w-fit max-w-full flex-wrap items-end gap-4">
                <ZoneMenu view={view} onView={quick} />
                {walker && ready && !walking && <nav aria-label="Books" className="flex flex-wrap gap-2 min-[900px]:absolute min-[900px]:bottom-6 min-[900px]:right-6">
                  {BOOKS.map((t) => <button key={t.id} type="button" aria-label={t.label} className={`${btn} bg-black/50`} onClick={() => walker.use(t, true)}>{t.shortcut}</button>)}
                </nav>}
                {walking && <button ref={skip} type="button" className={`${btn} bg-black/50`} onClick={skipWalk}>Skip walk</button>}
                {heard && <div className="w-full max-w-xl"><Player state={state} playback={playback} /></div>}
              </div>
              </>
            ) : back3d && walking ? (
              view === 'lounge' && zones.lounge === 'loading' && ready && <p role="status" className="text-center text-sm text-[#F1E6D2]">Opening the television corner</p>
            ) : view === 'pool' ? (
              <div className="pointer-events-auto">
                {zones.pool === 'error' && <div className="mx-auto mb-3 h-[38vh] w-full max-w-2xl"><FlatPool game={pool} active reduced={reduced} /></div>}
                <PoolControls game={pool} sound={sound} waiting={zones.pool !== 'ready' && zones.pool !== 'error'} />
              </div>
            ) : view === 'lounge' ? (
              <div className="pointer-events-auto">
                <TvControls key={String(zones.lounge === 'error')} tv={tv} simple={zones.lounge === 'error'} reduced={reduced} />
              </div>
            ) : (
              <RecordPanel state={state} playback={playback} onSelect={select} changing={changing} />
            )}
          </div>
          {book && <Reader book={book} key={book} reduced={reduced} />}
          {poster && <PosterPanel id={poster} onClose={back} />}
        </div>
      )}
    </div>
  )
}

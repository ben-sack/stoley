'use client'
import dynamic from 'next/dynamic'
import { Component, useCallback, useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from 'react'
import { Playback } from '@/lib/after-hours/playback'
import { VIEWS, type ViewName } from '@/lib/after-hours/scene-manifest'
import { Player, RecordSelector, btn } from './Controls'

const Scene = dynamic(() => import('./Scene'), { ssr: false })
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

export default function Experience() {
  const [playback] = useState(() => new Playback())
  const state = useSyncExternalStore(playback.subscribe, playback.get, playback.get)
  const [mode, setMode] = useState<Mode>('pending')
  const [notice, setNotice] = useState<string | null>(null)
  const [view, setView] = useState<ViewName>('overview')
  const [ready, setReady] = useState(false)
  const [reduced, setReduced] = useState(false)
  const [opts, setOpts] = useState<{ stats: boolean; bare: boolean; quality: 'auto' | 'high' | 'low' }>({ stats: false, bare: false, quality: 'auto' })
  const main = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const q = new URLSearchParams(window.location.search)
    const quality = q.get('quality')
    setOpts({ stats: q.has('stats'), bare: q.has('bare'), quality: quality === 'high' || quality === 'low' ? quality : 'auto' })
    const v = q.get('view'); if (v && v in VIEWS) setView(v as ViewName)
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)')
    const onMq = () => setReduced(mq.matches)
    onMq(); mq.addEventListener('change', onMq)
    if (q.has('simple')) setMode('simple')
    else if (hasWebGL2()) setMode('3d')
    else { setMode('simple'); setNotice('This browser can’t show the 3D room, so here are the records on their own.') }
    return () => mq.removeEventListener('change', onMq)
  }, [])

  useEffect(() => () => playback.dispose(), [playback])
  useEffect(() => { playback.setRoom(mode === '3d' ? VIEWS[view].room : 1) }, [playback, view, mode])

  const back = useCallback(() => setView((v) => (v === 'deck' ? 'cabinet' : 'overview')), [])
  useEffect(() => {
    if (mode !== '3d') return
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') back() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [mode, back])

  const fail = useCallback(() => { setMode('simple'); setNotice('The 3D room stopped working, so here are the records on their own. Your music is unaffected.') }, [])
  const onReady = useCallback(() => setReady(true), [])
  const select = playback.select

  if (mode === 'simple') return (
    <div className="absolute inset-0 overflow-y-auto bg-[#171411] font-mono">
      <div className="mx-auto max-w-4xl px-5 py-10">
        <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <h1 className="text-xl text-[#F6ECDA]">After Hours</h1>
          <button type="button" className={btn} onClick={() => { setNotice(null); setReady(false); setMode('3d') }}>Open the 3D room</button>
        </div>
        {notice && <p role="alert" className="mb-6 text-sm text-[#E9C48F]">{notice}</p>}
        <div className="sticky top-0 z-10 mb-8 border-y border-[#C0A17A]/25 bg-[#171411] py-4"><Player state={state} playback={playback} /></div>
        <RecordSelector state={state} onSelect={select} large />
      </div>
    </div>
  )

  return (
    <div ref={main} className="absolute inset-0 font-mono" data-ready={ready} data-view={view} data-status={state.status}>
      {mode === '3d' && (
        <div className={`absolute inset-0 transition-opacity duration-700 ${ready ? 'opacity-100' : 'opacity-0'}`}>
          <Boundary onError={fail}>
            <Scene view={view} state={state} playback={playback} reduced={reduced} stats={opts.stats} quality={opts.quality}
              onView={setView} onSelect={select} onReady={onReady} onLost={fail} />
          </Boundary>
        </div>
      )}
      {!opts.bare && (
        <>
          <header className="pointer-events-none absolute inset-x-0 top-0 flex items-start justify-between gap-4 bg-gradient-to-b from-black/60 to-transparent p-4 pb-10 sm:p-6 sm:pb-12">
            <h1 className={`pt-3 text-sm text-[#F6ECDA] ${view === 'overview' ? '' : 'sr-only sm:not-sr-only sm:pt-3'}`}>After Hours</h1>
            <div className="pointer-events-auto ml-auto flex gap-2">
              {view === 'cabinet' && <button type="button" className={`${btn} bg-black/50`} onClick={() => setView('deck')}>Turntable</button>}
              {view !== 'overview' && <button type="button" className={`${btn} bg-black/50`} onClick={back}>Back</button>}
              <button type="button" className={`${btn} bg-black/50`} onClick={() => setMode('simple')}>Simple view</button>
            </div>
          </header>
          <div className="pointer-events-none absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/90 via-black/70 to-transparent p-4 pt-12 sm:p-6 sm:pt-14">
            {!ready && <p role="status" className="mb-3 text-sm text-[#F1E6D2]">Opening the room</p>}
            {view === 'overview' ? (
              <div className="pointer-events-auto flex w-fit max-w-full flex-wrap items-end gap-4">
                <button type="button" className={`${btn} bg-[#C0A17A]/25`} onClick={() => setView('cabinet')}>Go to the records</button>
                {(state.status === 'playing' || state.status === 'paused') && <div className="w-full max-w-xl"><Player state={state} playback={playback} /></div>}
              </div>
            ) : (
              <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
                <div className="pointer-events-auto min-w-0"><RecordSelector state={state} onSelect={select} /></div>
                <div className="pointer-events-auto w-full lg:max-w-xl"><Player state={state} playback={playback} /></div>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  )
}

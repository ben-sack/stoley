'use client'
import { useLayoutEffect, useRef, useState } from 'react'
import Image from 'next/image'
import { ITEMS, getItem } from '@/lib/after-hours/content'
import type { ViewName } from '@/lib/after-hours/scene-manifest'
import type { Playback, PlaybackState } from '@/lib/after-hours/playback'

const STATUS: Record<PlaybackState['status'], string> = {
  loading: 'Loading', ready: 'Ready', playing: 'Playing', paused: 'Paused',
  unavailable: 'No approved audio for this record yet', error: '',
}
const btn = 'whitespace-nowrap min-h-[44px] px-4 text-sm rounded-sm border border-[#C0A17A]/50 text-[#F1E6D2] hover:bg-[#C0A17A]/15 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#E9C48F]'

export function Player({ state, playback }: { state: PlaybackState; playback: Playback }) {
  const item = getItem(state.id)!
  const playing = state.status === 'playing'
  return (
    <section aria-label="Player" className="flex flex-wrap items-center gap-x-5 gap-y-3">
      <div className="min-w-0 flex-1 basis-52">
        <p className="text-base text-[#F6ECDA]">{item.title}</p>
        <p className="text-xs text-[#CDBB9E]">{item.meta}</p>
        <p role="status" className="mt-1 text-xs text-[#E9C48F]">{state.error ?? STATUS[state.status]}</p>
      </div>
      <div className="flex flex-wrap gap-2">
        {item.media ? (
          <button type="button" className={`${btn} min-w-[88px] bg-[#C0A17A]/20`} onClick={playback.toggle} disabled={state.status === 'loading'}>
            {playing ? 'Pause' : state.status === 'error' ? 'Try again' : 'Play'}
          </button>
        ) : item.links.map((l) => (
          <a key={l.href} className={`${btn} inline-flex items-center`} href={l.href} target="_blank" rel="noopener noreferrer">{l.label}</a>
        ))}
        <button type="button" className={btn} aria-pressed={state.muted} onClick={() => playback.setMuted(!state.muted)}>{state.muted ? 'Unmute' : 'Mute'}</button>
      </div>
    </section>
  )
}

export function RecordSelector({ state, onSelect, large = false }: { state: PlaybackState; onSelect: (id: string) => void; large?: boolean }) {
  return (
    <ul aria-label="Records" className={large ? 'grid grid-cols-2 gap-4 sm:grid-cols-4' : 'flex gap-2 overflow-x-auto p-1'}>
      {ITEMS.map((i) => (
        <li key={i.id} className={large ? '' : 'shrink-0'}>
          <button type="button" aria-pressed={i.id === state.id} aria-label={`${i.title}. ${i.meta}`} title={i.title} onClick={() => onSelect(i.id)}
            className={`block text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#E9C48F] ${i.id === state.id ? 'ring-2 ring-[#E9C48F]' : 'opacity-75 hover:opacity-100'}`}>
            {i.cover
              ? <Image src={i.cover} alt="" width={large ? 320 : 52} height={large ? 320 : 52} className={large ? 'h-auto w-full' : 'h-[52px] w-[52px]'} />
              : <span className={`flex items-center justify-center bg-[#8A7B66] text-center text-xs text-[#1B1510] ${large ? 'aspect-square w-full' : 'h-[52px] w-[52px]'}`}>Test {i.id.slice(-1).toUpperCase()}</span>}
            {large && <span className="mt-2 block text-sm text-[#F1E6D2]">{i.title}<span className="block text-xs text-[#CDBB9E]">{i.meta}</span></span>}
          </button>
        </li>
      ))}
    </ul>
  )
}

const PLACES: { view: ViewName; label: string }[] = [
  { view: 'cabinet', label: 'Go to the records' }, { view: 'pool', label: 'Pool table' }, { view: 'lounge', label: 'Television' },
]
/** Where to go. The way to the back room is out of the picture on a phone, so this is the only way to find it there. */
export function ZoneMenu({ view, onView }: { view: ViewName; onView: (v: ViewName) => void }) {
  return (
    <nav aria-label="Places in the room" className="flex flex-wrap gap-2">
      {PLACES.filter((p) => p.view !== view).map((p) => <button key={p.view} type="button" className={`${btn} ${view === 'overview' && p.view === 'cabinet' ? 'bg-[#C0A17A]/25' : 'bg-black/50'}`} onClick={() => onView(p.view)}>{p.label}</button>)}
    </nav>
  )
}

/** Separate from the music's mute, in both directions. */
export function EffectsMute({ muted, onMute }: { muted: boolean; onMute: (muted: boolean) => void }) {
  return <button type="button" className={`${btn} bg-black/50`} aria-pressed={!muted} onClick={() => onMute(!muted)}>{muted ? 'Effects off' : 'Effects on'}</button>
}

/** For places where the player itself is not shown. */
export function MusicSwitch({ state, playback }: { state: PlaybackState; playback: Playback }) {
  return <button type="button" className={`${btn} bg-black/50`} onClick={playback.toggle}>{state.status === 'playing' ? 'Pause music' : 'Play music'}</button>
}

/** Where the controls would cover the turntable. */
export const NARROW = '(max-width: 640px), (max-height: 500px)'
/** A change of record that is being shown: its own way to end it. */
export interface Changing { skip: () => void }

/**
 * Records and player. On a narrow screen they fold to one line while a record is changed, because they would hide the platter just when records
 * come off and go on. Nothing is taken out of the page, so what was chosen, scrolled or focused is still there afterwards.
 */
export function RecordPanel({ state, playback, onSelect, changing }: { state: PlaybackState; playback: Playback; onSelect: (id: string) => void; changing: Changing | null }) {
  const [narrow, setNarrow] = useState(false), full = useRef<HTMLDivElement>(null), line = useRef<HTMLDivElement>(null), skip = useRef<HTMLButtonElement>(null), before = useRef<HTMLElement | null>(null)
  useLayoutEffect(() => {
    const q = window.matchMedia(NARROW), read = () => setNarrow(q.matches)
    read(); q.addEventListener('change', read)
    return () => q.removeEventListener('change', read)
  }, [])
  const folded = narrow && !!changing, title = getItem(state.id)!.title
  // The button that was pressed is about to disappear: its focus waits on Skip and goes back to it. Focus that is elsewhere stays there.
  useLayoutEffect(() => {
    const at = document.activeElement as HTMLElement | null
    if (folded) { if (full.current?.contains(at)) { before.current = at; skip.current?.focus({ preventScroll: true }) } return }
    const back = before.current
    before.current = null
    if (back && (!at || at === document.body || line.current?.contains(at))) { back.focus({ preventScroll: true }); if (document.activeElement !== back) full.current?.querySelector<HTMLElement>('[aria-pressed=true]')?.focus({ preventScroll: true }) }
  }, [folded])
  return (
    <>
      <p role="status" className="sr-only">{folded ? `Changing the record to ${title}` : ''}</p>
      <div ref={line} hidden={!folded} role="group" aria-label="Changing the record" className="pointer-events-auto">
        <div className="flex items-center gap-2">
          <p className="min-w-0 flex-1 truncate text-sm text-[#F6ECDA]">{title}</p>
          <button ref={skip} type="button" className={`${btn} bg-black/50`} onClick={changing?.skip}>Skip change</button>
          <button type="button" className={`${btn} bg-black/50`} aria-pressed={state.muted} onClick={() => playback.setMuted(!state.muted)}>{state.muted ? 'Unmute' : 'Mute'}</button>
        </div>
      </div>
      <div ref={full} hidden={folded}>
        <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="pointer-events-auto min-w-0"><RecordSelector state={state} onSelect={onSelect} /></div>
          <div className="pointer-events-auto w-full lg:max-w-xl"><Player state={state} playback={playback} /></div>
        </div>
      </div>
    </>
  )
}
export { btn }

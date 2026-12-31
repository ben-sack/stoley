import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { chords, noteFor, piece, row, type Keys, type Piece } from '@/lib/studio/keys'
import { along, performWith } from '@/lib/studio/together'
import type { Groove } from '@/lib/studio/groove/player'

const black = (i: number) => [1, 3, 6, 8, 10].includes(i % 12)
// Where the letters lie: ten white keys, the black ones between them.
const spots = Array.from(row, (letter, i) => {
  const before = Array.from(row).slice(0, i).filter((_, j) => !black(j)).length
  return { letter: letter.toUpperCase(), i, black: black(i), left: black(i) ? before * 10 - 3.2 : before * 10 }
})

// The keys themselves are in the room. This holds what else one needs.
export function KeysPanel({ keys, groove, here, onOctave }: { keys: Keys; groove: Groove; here: boolean; onOctave: (n: number) => void }) {
  const { playing } = useSyncExternalStore(groove.subscribe, groove.get, groove.get)
  const [sounding, setSounding] = useState('')
  const performing = useSyncExternalStore(keys.watch, keys.performing, () => false)
  const [demo, setDemo] = useState<Piece>()
  const [octave, setOctave] = useState(0)
  const at = useRef(0)
  const strip = useRef<HTMLDivElement>(null)
  const shift = (way: number) => {
    at.current = Math.max(-1, Math.min(1, at.current + way))
    setOctave(at.current)
    onOctave(at.current)
  }
  const move = useRef(shift)
  move.current = shift
  // What sounds lights up on the letters. No React render for each note.
  useEffect(() => keys.subscribe((note, down) => {
    strip.current?.querySelector(`[data-i="${note - 60 - 12 * at.current}"]`)?.toggleAttribute('data-down', down)
  }), [keys])
  useEffect(() => { strip.current?.querySelectorAll('[data-down]').forEach(el => el.removeAttribute('data-down')) }, [octave])
  useEffect(() => {
    if (!here) return
    // Opening the sound device stops the page for a moment: not in the middle
    // of a scroll, neither the one that brings him here nor the next.
    let timer: ReturnType<typeof setTimeout>
    const settle = () => { clearTimeout(timer); timer = setTimeout(() => { removeEventListener('scroll', settle); keys.ready() }, 700) }
    addEventListener('scroll', settle, { passive: true })
    settle()
    let gone = false
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) piece('/studio/hands/demo.json').then(p => { if (!gone) setDemo(p) }).catch(() => {})
    const held = new Map<string, number>()
    const down = (e: KeyboardEvent) => {
      if (e.repeat || e.metaKey || e.ctrlKey || e.altKey || held.has(e.code)) return
      if ((e.target as Element).closest?.('input, textarea, select, dialog')) return
      const way = 'zx'.indexOf(e.key.toLowerCase())
      if (e.key.length === 1 && way >= 0) return move.current(way ? 1 : -1)
      const note = noteFor(e.key, at.current)
      if (note === undefined) return
      held.set(e.code, note)
      keys.press(note, 'type ' + e.code)
    }
    const up = (e: KeyboardEvent) => {
      const note = held.get(e.code)
      if (note === undefined) return
      held.delete(e.code)
      keys.lift(note, 'type ' + e.code)
    }
    addEventListener('keydown', down)
    addEventListener('keyup', up)
    return () => {
      gone = true
      keys.rest()
      clearTimeout(timer)
      removeEventListener('scroll', settle)
      removeEventListener('keydown', down)
      removeEventListener('keyup', up)
      held.forEach((note, code) => keys.lift(note, 'type ' + code))
    }
  }, [keys, here])
  const start = ({ name, notes }: typeof chords[number]) => {
    setSounding(name)
    notes.forEach((note, i) => keys.press(note, name, i ? .62 : .8))
  }
  const end = ({ name, notes }: typeof chords[number]) => {
    setSounding(now => now === name ? '' : now)
    notes.forEach(note => keys.lift(note, name))
  }
  const letter = (i: number, down: boolean) => {
    const note = 60 + 12 * at.current + i
    if (down) keys.press(note, 'type strip')
    else keys.lift(note, 'type strip')
  }
  return <>
    {demo && <button type="button" className="along" aria-pressed={performing} onClick={() => performing ? keys.stop() : performWith(keys, groove, demo)}>{performing ? 'Let me try' : 'Watch him play'}</button>}
    <div className="letters">
      <p><b>Play it on your keyboard</b><span>
        <button type="button" onClick={() => shift(-1)} disabled={octave < 0} aria-label="One octave down (Z)">Z −</button>
        <button type="button" onClick={() => shift(1)} disabled={octave > 0} aria-label="One octave up (X)">X +</button></span></p>
      <div ref={strip} aria-hidden="true">{spots.map(s => <i key={s.i} data-i={s.i} data-black={s.black || undefined} style={{ left: s.left + '%' }}
        onPointerDown={e => { if (e.button === 0) { e.currentTarget.setPointerCapture(e.pointerId); letter(s.i, true) } }}
        onPointerUp={() => letter(s.i, false)} onPointerCancel={() => letter(s.i, false)} onLostPointerCapture={() => letter(s.i, false)}>{s.letter}</i>)}</div>
    </div>
    <div className="chords" role="group" aria-label="Chords">
      {chords.map(chord => <button type="button" key={chord.name} data-on={sounding === chord.name}
        onPointerDown={e => { if (e.button === 0) { e.currentTarget.setPointerCapture(e.pointerId); start(chord) } }}
        onPointerUp={() => end(chord)} onPointerCancel={() => end(chord)} onLostPointerCapture={() => end(chord)}
        onKeyDown={e => { if ((e.key === 'Enter' || e.key === ' ') && !e.repeat) { e.preventDefault(); start(chord) } }}
        onKeyUp={e => { if (e.key === 'Enter' || e.key === ' ') end(chord) }} onBlur={() => end(chord)}>{chord.name}</button>)}
    </div>
    <button type="button" className="along" aria-pressed={playing} onClick={() => along(keys, groove)}>{playing ? 'Stop the beat' : 'Add the beat'}</button>
    <p>Demo sound, not Stoley&apos;s music.</p>
  </>
}

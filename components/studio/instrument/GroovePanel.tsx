import { useEffect, useRef, useState, useSyncExternalStore, type KeyboardEvent } from 'react'
import { channel, knobs, steps, tracks, type Knob } from '@/lib/studio/groove/state'
import type { Groove } from '@/lib/studio/groove/player'
import { createShow } from '@/lib/studio/groove/show'
import css from './panel.module.css'

function movePad(e: KeyboardEvent<HTMLButtonElement>, row: number, step: number) {
  const offset: Record<string, number> = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -16, ArrowDown: 16 }
  if (!(e.key in offset)) return
  e.preventDefault()
  const n = (row * 16 + step + offset[e.key] + 64) % 64
  e.currentTarget.closest('section')?.querySelector<HTMLButtonElement>(`[data-pad="${n}"]`)?.focus()
}

export function GroovePanel({ groove, here }: { groove: Groove; here: boolean }) {
  const { settings, playing, error } = useSyncExternalStore(groove.subscribe, groove.get, groove.get)
  const { values, patterns, pattern, muted } = settings
  const panel = useRef<HTMLElement>(null)
  // A phone shows one track at a time, and either its pads or its sound.
  const [track, setTrack] = useState(0), [more, setMore] = useState(false)
  useEffect(() => {
    const pads = panel.current!.querySelectorAll<HTMLButtonElement>('[data-pad]')
    function show() {
      const tick = groove.currentTick()
      pads.forEach((pad, i) => {
        const row = Math.floor(i / 16)
        const here = tick?.step === i % 16
        pad.toggleAttribute('data-here', here)
        pad.toggleAttribute('data-hit', !!(here && tick?.hits[row] && !muted[row] && values.level && values[channel(row)]))
      })
    }
    show()
    return groove.onStep(show)
  }, [groove, muted, values])

  // He builds the beat, until one touches anything or goes on.
  const [show] = useState(() => createShow(groove))
  const building = useSyncExternalStore(show.subscribe, show.on, () => false)
  useEffect(() => {
    if (!building) return
    if (!here) return show.stop()
    const own = (e: Event) => { if (!(e.target as Element).closest?.('[data-show]')) show.stop() }
    const off = groove.subscribe(() => { if (!groove.get().playing) show.stop() })
    addEventListener('pointerdown', own, true)
    addEventListener('keydown', own, true)
    return () => {
      off()
      removeEventListener('pointerdown', own, true)
      removeEventListener('keydown', own, true)
    }
  }, [building, here, show, groove])
  useEffect(() => show.stop, [show])

  function slider(knob: Knob, label: string, title = label) {
    const [min, max] = knobs[knob]
    const value = values[knob]
    const unit = knob === 'tempo' ? ' BPM' : '%'
    return <label className={css.slider} data-control={'knob_' + knob}>
      <span>{label}</span><b>{value}{knob !== 'tempo' && '%'}</b>
      <input type="range" min={min} max={max} value={value} aria-label={title}
        aria-valuetext={value + unit} onChange={e => groove.change({ knob, value: e.currentTarget.valueAsNumber })} />
    </label>
  }

  return <section ref={panel} className={css.panel} aria-label="STOLEY-01 rhythm workstation"
    data-more={more}
    onKeyDown={e => {
      if (e.key !== ' ' || e.altKey || e.metaKey || e.ctrlKey) return
      e.preventDefault()
      e.stopPropagation()
      if (!e.repeat) groove.toggle()
    }}>
    <p className={css.demo}>Demo beat, made for this page. Not Stoley&apos;s music.</p>
    <div className={css.transport}>
      <button type="button" className={css.play} data-control="transport_play" aria-pressed={playing} aria-label="Play" onClick={playing ? groove.stop : groove.play}>
        <i aria-hidden="true" /><span>Play</span>
      </button>
      <button type="button" data-control="transport_stop" onClick={groove.stop}><i aria-hidden="true" />Stop</button>
      <div role="group" aria-label="Pattern">
        {patterns.map((_, i) => <button type="button" key={i} aria-pressed={pattern === i}
          aria-label={i ? 'Pattern B' : 'Pattern A'} onClick={() => groove.change({ pattern: i })}>
          {i ? 'B' : 'A'}
        </button>)}
      </div>
    </div>
    {here && <button type="button" data-quiet data-show className={css.show} aria-pressed={building} onClick={building ? show.stop : show.start}>{building ? 'Let me try' : 'Watch him build a beat'}</button>}
    <div role="status">{error}</div>
    <div className={css.master}>
      {slider('tempo', 'BPM', 'Tempo')}
      {slider('swing', 'Swing')}
      {slider('level', 'Main', 'Main level')}
    </div>
    <div className={css.pick} role="group" aria-label="Track">
      {tracks.map((name, row) => <button type="button" data-quiet key={name} aria-pressed={track === row} data-muted={muted[row]}
        onClick={() => setTrack(row)}>{name}</button>)}
    </div>
    {tracks.map((name, row) => <div key={name} className={css.track} data-off={row !== track} role="group" aria-label={name}>
      <div className={css.channel}>
        {slider(channel(row), name, name + ' level')}
        <button type="button" data-control={'mute_' + row} aria-label={'Mute ' + name} aria-pressed={muted[row]}
          onClick={() => groove.change({ mute: row })}>{muted[row] ? 'Muted' : 'Mute'}</button>
      </div>
      <div className={css.pads}>
        {steps.map(step => <button type="button" key={step} data-pad={row * 16 + step}
          aria-label={name + ' step ' + (step + 1)} aria-pressed={patterns[pattern][row][step]}
          tabIndex={step === 0 ? 0 : -1} onKeyDown={e => movePad(e, row, step)}
          onClick={() => groove.change({ pad: row, step })}>{step + 1}</button>)}
      </div>
    </div>)}
    <button type="button" data-quiet className={css.more} aria-pressed={more} onClick={() => setMore(!more)}>{more ? 'Pads' : 'Tempo and sound'}</button>
    <p className={css.help}>Arrow keys move between pads. Enter toggles a pad. Space plays or stops.</p>
  </section>
}

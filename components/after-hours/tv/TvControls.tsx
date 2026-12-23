'use client'

import { useLayoutEffect, useRef, useSyncExternalStore } from 'react'
import type { Television } from '../../../lib/after-hours/tv/player'
import { testCard } from './card'
import styles from './tv.module.css'
import { useSeen } from './useSeen'

/** Native controls are shared by the room overlay and the standalone, WebGL-free view. */
export function TvControls({ tv, simple = false, reduced = false }: { tv: Television; simple?: boolean; reduced?: boolean }) {
  const { power, channel, volume } = useSyncExternalStore(tv.subscribe, tv.settings, tv.settings)
  const sound = useSyncExternalStore(tv.sound.subscribe, tv.sound.get, tv.sound.get)
  const clip = useSyncExternalStore(tv.subscribe, tv.clip, tv.clip)
  const station = tv.stations[channel]
  const silent = station.kind === 'clip' && !!station.silent
  // A silent clip starts by itself, so Play is only for one that is paused or was not allowed to start.
  const button = !silent || clip === 'playing' || clip === 'paused' || clip === 'waiting'
  const playing = silent ? clip === 'playing' : sound.programme === 'tv' && (sound.status === 'playing' || sound.status === 'loading')
  const outlet = useRef<HTMLDivElement>(null)
  // Without the room, this page is the television. In the room TvSet is.
  useSeen(simple ? tv : null, simple, outlet)
  useLayoutEffect(() => { if (simple) tv.setReduced(reduced) }, [tv, simple, reduced])
  useLayoutEffect(() => {
    if (!simple) return
    return tv.mount(true)
  }, [tv, simple])
  useLayoutEffect(() => {
    if (!simple || !outlet.current) return
    if (!power) return
    let image: HTMLElement
    if (station.kind !== 'clip') image = testCard()
    else if (tv.video && clip !== 'unavailable') image = tv.video
    else if (station.poster) {
      const still = new Image()
      still.src = station.poster
      image = still
    } else return
    if (image instanceof HTMLCanvasElement && station.kind === 'static') {
      const c = image.getContext('2d')!
      let seed = 19
      for (let y = 0; y < 576; y += 4) {
        for (let x = 0; x < 768; x += 4) {
          seed = seed * 16807 % 2147483647
          c.fillStyle = `hsl(192,10%,${22 + seed % 58}%)`
          c.fillRect(x, y, 4, 4)
        }
      }
      c.fillStyle = '#101c24'
      c.fillRect(0, 246, 768, 84)
      c.font = 'bold 31px Arial, sans-serif'
      c.textAlign = 'center'
      c.fillStyle = '#ffc577'
      c.fillText('PLACEHOLDER  /  NOT STOLEY’S', 384, 300)
    }
    image.style.cssText = 'display:block;width:100%;height:100%;object-fit:contain'
    outlet.current.append(image)
    return () => image.remove()
  }, [tv, simple, power, station, clip])

  return (
    <section aria-label="Television" className={styles.controls}>
      {simple && <div ref={outlet} className={styles.screen} />}
      <div aria-live="polite" className={styles.status}>
        {power ? `CH ${String(channel + 1).padStart(2, '0')} · ${station.title}` : 'TV off'}
        {power && station.kind !== 'clip' && ' · Placeholder / Not Stoley’s'}
        {power && station.kind === 'clip' && !silent && sound.programme === 'tv' && sound.error}
        {power && silent && (clip === 'unavailable' ? ' · Unavailable' : ' · Silent')}
      </div>
      <div onKeyDown={event => {
        if (event.repeat && event.target instanceof HTMLButtonElement) event.preventDefault()
      }} className={styles.row}>
        <button type="button" aria-pressed={power} onClick={tv.toggle}>Power</button>
        <button type="button" aria-label="Previous channel" onClick={() => tv.step(-1)}>CH −</button>
        <button type="button" aria-label="Next channel" onClick={() => tv.step(1)}>CH +</button>
        {!(power && silent) && <label>
          Volume
          <input type="range" value={Math.round(volume * 100)} min={0} max={100}
            onChange={e => tv.volume(e.currentTarget.valueAsNumber / 100)} />
          <output>{Math.round(volume * 100)}%</output>
        </label>}
        {power && station.kind === 'clip' && button &&
          <button type="button" onClick={() => playing ? tv.pauseClip() : void tv.playClip()}>
            {playing ? 'Pause TV' : 'Play TV'}
          </button>}
      </div>
    </section>
  )
}

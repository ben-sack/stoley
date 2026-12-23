'use client'

import { useLayoutEffect, useRef, useSyncExternalStore } from 'react'
import type { Television } from '../../../lib/after-hours/tv/player'
import { testCard } from './card'

/** Native controls are shared by the room overlay and the standalone, WebGL-free view. */
export function TvControls({ tv, simple = false }: { tv: Television; simple?: boolean }) {
  const { power, channel, volume } = useSyncExternalStore(tv.subscribe, tv.settings, tv.settings)
  const sound = useSyncExternalStore(tv.sound.subscribe, tv.sound.get, tv.sound.get)
  const playing = sound.programme === 'tv' && (sound.status === 'playing' || sound.status === 'loading')
  const station = tv.stations[channel]
  const button = { minHeight: 44, minWidth: 44 }
  const outlet = useRef<HTMLDivElement>(null)
  useLayoutEffect(() => {
    if (!simple) return
    return tv.mount(true)
  }, [tv, simple])
  useLayoutEffect(() => {
    if (!simple || !outlet.current) return
    if (!power) return
    const image = tv.video ?? testCard()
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
  }, [tv, simple, power, station])

  return (
    <section aria-label="Television">
      {simple && <div ref={outlet} style={{ background: '#0a1012', width: '100%', maxWidth: 512, aspectRatio: '4/3', margin: 'auto' }} />}
      <div aria-live="polite">
        {power ? `CH ${String(channel + 1).padStart(2, '0')} · ${station.title}` : 'TV off'}
        {power && station.kind !== 'clip' && ' · Placeholder / Not Stoley’s'}
        {power && station.kind === 'clip' && sound.programme === 'tv' && sound.error}
      </div>
      <div onKeyDown={event => {
        if (event.repeat && event.target instanceof HTMLButtonElement) event.preventDefault()
      }} style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', flexWrap: 'wrap', gap: 8 }}>
        <button type="button" style={button} aria-pressed={power} onClick={tv.toggle}>Power</button>
        <button type="button" style={button} aria-label="Previous channel" onClick={() => tv.step(-1)}>CH −</button>
        <button type="button" style={button} aria-label="Next channel" onClick={() => tv.step(1)}>CH +</button>
        <label style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          Volume
          <input type="range" style={{ height: 44 }} value={Math.round(volume * 100)} min={0} max={100}
            onChange={e => tv.volume(e.currentTarget.valueAsNumber / 100)} />
          <output>{Math.round(volume * 100)}%</output>
        </label>
        {power && station.kind === 'clip' &&
          <button type="button" style={button} onClick={() => playing ? tv.sound.tv.pause() : void tv.playClip()}>
            {playing ? 'Pause TV' : 'Play TV'}
          </button>}
      </div>
    </section>
  )
}

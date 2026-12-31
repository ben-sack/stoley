'use client'
import { useEffect, useRef } from 'react'
import type { Release } from './content'

const script = (src: string) => new Promise<void>((ok, no) => { const old = document.querySelector<HTMLScriptElement>(`script[src="${src}"]`); if (old?.dataset.done) return ok(); const s = old ?? document.createElement('script'); s.addEventListener('load', () => { s.dataset.done = '1'; ok() }); s.addEventListener('error', () => no(new Error(src))); if (!old) { s.src = src; s.async = true; document.body.appendChild(s) } })
let spotify: Promise<any> | null = null
const spotifyApi = () => (spotify ??= new Promise((ok, no) => { (window as any).onSpotifyIframeApiReady = ok; script('https://open.spotify.com/embed/iframe-api/v1').catch((e) => { spotify = null; no(e) }) }))

/** `when`: plays only after that, such as the needle being down.
 *  The service's own player, asked for only when somebody presses Play. It tells us whether music is really playing, and the needle follows that. */
export default function Player({ release, onState, when }: { release: Release; when?: () => Promise<void>; onState: (playing: boolean, progress: number) => void }) {
  const host = useRef<HTMLDivElement>(null), tell = useRef(onState), wait = useRef(when); tell.current = onState; wait.current = when
  useEffect(() => {
    let live = true, off = () => {}
    const el = document.createElement('div'); host.current!.replaceChildren(el)
    if (release.site === 'Spotify') {
      spotifyApi().then((api) => { if (live) api.createController(el, { uri: `spotify:track:${release.href.split('/track/')[1]}`, width: '100%', height: 80 }, (c: any) => {
        off = () => c.destroy?.()
        c.addListener('ready', async () => { await wait.current?.(); if (live) c.play() }); c.addListener('playback_update', (e: any) => { if (live) tell.current(!e.data.isPaused && e.data.position > 0, e.data.duration ? e.data.position / e.data.duration : 0) })
      }) }).catch(() => { if (live) el.textContent = 'Spotify’s player did not load. The link above still works.' })
    } else {
      const f = document.createElement('iframe'); f.title = `${release.title} on SoundCloud`; f.allow = 'autoplay'; f.width = '100%'; f.height = '120'; f.src = `https://w.soundcloud.com/player/?url=${encodeURIComponent(release.href)}&auto_play=${!wait.current}&visual=false&show_artwork=false&color=%23c92e1b`; el.appendChild(f)
      script('https://w.soundcloud.com/player/api.js').then(() => { if (!live) return; const SC = (window as any).SC, w = SC.Widget(f), E = SC.Widget.Events; if (wait.current) w.bind(E.READY, async () => { await wait.current?.(); if (live) w.play() }); w.bind(E.PLAY_PROGRESS, (e: any) => live && tell.current(true, e.relativePosition)); w.bind(E.PAUSE, () => live && tell.current(false, 0)); w.bind(E.FINISH, () => live && tell.current(false, 0)) }).catch(() => {})
    }
    return () => { live = false; off(); tell.current(false, 0) }
  }, [release])
  return <div className="player" ref={host} />
}

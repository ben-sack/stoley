import { useEffect, useRef, useState } from 'react'
import { clips } from '../proto-a/content'
import type { Session } from '@/lib/studio/session'
import type { SpotId } from '@/lib/studio/look'
import { best } from '@/lib/studio/shows'

const shows = clips.filter(clip => !clip.id.startsWith('clubview'))
const names: Record<SpotId, string> = {
  photo: 'Shows', computer: 'Press kit', notebook: 'Book', tv: 'Clips', console: 'Records', keys: 'Keys', pads: 'Beat pad',
}
const main: SpotId[] = ['photo', 'computer', 'notebook']

export default function LookPanel({ session, on }: { session?: Session; on: boolean }) {
  const root = useRef<HTMLDivElement>(null), card = useRef<HTMLDivElement>(null)
  const [spot, setSpot] = useState<SpotId | null>(null)
  const [clip, setClip] = useState(shows[0].id)
  const last = useRef<SpotId>('photo')
  if (spot) last.current = spot
  const shown = spot ?? last.current
  useEffect(() => {
    if (!session) return
    session.marks = new Map(Array.from(root.current!.querySelectorAll<HTMLElement>('[data-spot]')).map(el => [el.dataset.spot as SpotId, el]))
    session.sheet = card.current!
    return session.look.subscribe(() => setSpot(session.look.spot))
  }, [session])
  useEffect(() => {
    if (!spot) return
    const back = root.current!.querySelector<HTMLElement>('[data-spot="' + spot + '"]')
    const byKey = root.current!.contains(document.activeElement)
    if (byKey) card.current!.querySelector<HTMLElement>('a, button')?.focus({ preventScroll: true })
    return () => { if (card.current?.contains(document.activeElement)) back?.focus({ preventScroll: true }) }
  }, [spot])
  function show(id: string) {
    const video = session!.video, c = shows.find(c => c.id === id)!
    setClip(id)
    video.src = best(id, video)
    video.ariaLabel = c.title + ', ' + c.place + '. Silent.'
    video.dataset.pause = 'false'
    void video.play().catch(() => {})
  }
  return <div className="look" ref={root} data-on={on} data-visit={!!spot}>
    <p className="look-hint">Drag to look around<span>. Click the floor to walk.</span></p>
    {(Object.keys(names) as SpotId[]).map(id => <button type="button" key={id} className="look-mark" data-spot={id} data-main={main.includes(id)}
      tabIndex={on && !spot ? 0 : -1} onClick={() => session?.look.visit(id)}><span>{names[id]}</span></button>)}
    <div className="look-card" ref={card} {...(spot ? {} : { inert: '' as unknown as boolean })} aria-live="polite">
      {shown === 'photo' && <><h2>Shows</h2><p>The Pinnacle, Nashville.</p><a className="act" href="#shows">See the shows</a></>}
      {shown === 'computer' && <><h2>Press kit</h2><p>Biography and photos.</p>
        <a className="act" href="/site/press/stoley-epk.pdf" download>Download PDF</a><a className="act line" href="#press">Open press kit</a></>}
      {shown === 'notebook' && <><h2>Book Stoley</h2><p>Tell him the date and the place.</p><a className="act" href="#book">Write to him</a></>}
      {shown === 'tv' && <><h2>Clips</h2><div className="look-clips" role="group" aria-label="Live clips">{shows.map(c =>
        <button type="button" key={c.id} aria-pressed={clip === c.id} onClick={() => show(c.id)}>{c.title}<small>{c.place}</small></button>)}</div></>}
      {shown === 'console' && <><h2>Records</h2><p>Pick one and he puts it on.</p><a className="act" href="#music">Pick a record</a></>}
      {shown === 'keys' && <><h2>Keys</h2><p>Demo sound, not Stoley&apos;s music.</p><a className="act" href="#keys">Play the keys</a></>}
      {shown === 'pads' && <><h2>Beat pad</h2><p>Demo beat, not Stoley&apos;s music.</p><a className="act" href="#make">Make a beat</a></>}
      <button type="button" className="look-back" onClick={() => session?.look.visit(null)}>Back to the room</button>
    </div>
  </div>
}

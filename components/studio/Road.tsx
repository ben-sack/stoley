import { useRef, useState, type CSSProperties } from 'react'
import { bio, clips, clubview, nights, played, pressPhotos, sets, socials, type Night } from '../proto-a/content'
import Loop from '../proto-a/Loop'
import Booking from '../proto-a/Booking'
import { full, sources, still } from '@/lib/studio/shows'

const ratio = (media: { w: number; h: number }) => ({ '--a': media.w / media.h } as CSSProperties)
const shows = clips.filter(clip => !clip.id.startsWith('clubview'))

export default function Road() {
  const dialog = useRef<HTMLDialogElement>(null)
  const [show, setShow] = useState<Night>()
  const [clip, setClip] = useState(shows[0])
  function open(night: Night) {
    setShow(night)
    dialog.current?.showModal()
    dialog.current?.scrollTo(0, 0)
  }
  return <>
    <section className="shows" id="shows" aria-labelledby="road-title">
      <div className="shows-head">
        <h2 id="road-title">Shows</h2>
        <p>New dates and tickets on <a href={socials[0].href} target="_blank" rel="noreferrer">Instagram</a>.</p>
      </div>
      <div className="tour">
        <div>
          <Loop key={clip.id} sources={sources(clip.id)} poster={still(clip.id)}
            w={1440} h={1080} label={clip.title + ', ' + clip.place} />
          <p>{clip.title} · {clip.place} · Silent</p>
        </div>
        <div className="stops" role="group" aria-label="Live clips">
          {shows.map(c => <button key={c.id} onClick={() => setClip(c)} aria-pressed={clip === c}>
            {c.title}<small>{c.place}</small>
          </button>)}
        </div>
      </div>
      <h3 className="shows-sub">Played</h3>
      <ul className="venues">{played.map(venue => {
        const n = nights.find(n => n.id === venue.night)
        return <li key={venue.venue}>
          {n ? <button onClick={() => open(n)}>{venue.venue}</button> : <b>{venue.venue}</b>}
          {venue.city}
        </li>
      })}</ul>
      <dialog className="night" ref={dialog} aria-labelledby="city" onClose={() => setShow(undefined)}>
        <button className="act night-close" onClick={() => dialog.current?.close()}>Close</button>
        {show && <div className="night-in">
          <img className="night-front" alt={show.front.alt} src={show.front.src.startsWith('/site/clips/') ? still(full(show.front.src)) : show.front.src} style={ratio(show.front)} />
          <div className="night-text"><h2 id="city">{show.title}</h2><p className="night-place">{show.place}</p>
            {show.text.map(t => <p key={t}>{t}</p>)}
            {show.links.map(link => <a className="act" key={link.href} href={link.href} target="_blank" rel="noreferrer">{link.label}</a>)}
          </div>
          <ul className="night-media">{show.media.map(m => <li key={m.src} style={ratio(m)}>
            {m.kind === 'photo' ? <img src={m.src} width={m.w} height={m.h} alt={m.alt} />
              : <Loop sources={sources(full(m.src))} poster={still(full(m.src))} w={m.w} h={m.h} label={m.alt} />}
            {m.caption}
          </li>)}</ul>
        </div>}
      </dialog>
    </section>
    <section className="sets">
      <h3>Live sets</h3>
      <ul>{sets.map(s => <li key={s.href}><a href={s.href} target="_blank" rel="noreferrer"><b>{s.title}</b>{s.site} ↗</a></li>)}</ul>
    </section>
    <section className="press" id="press">
      <h2>Press kit</h2>
      <div className="press-bio">
        <p>{bio[0]}</p>
        <p>{bio[1]}</p>
        <a className="act" href="/site/press/stoley-epk.pdf" download>Download press kit · PDF</a>
      </div>
      <img className="press-book" src="/site/photos/portrait.webp" width={1300} height={1381} loading="lazy" alt="Stoley at the decks." />
      <div className="press-photos">
        <h3>Press photos</h3><p>Download full size. Photo credits to come.</p>
        <ul>{pressPhotos.map(photo => <li key={photo.id} style={ratio(photo)}>
          <a download href={'/site/press/stoley-' + photo.id + '.jpg'}>
            <img src={'/site/press/' + photo.id + '-thumb.webp'} width={photo.w} height={photo.h} loading="lazy" alt="" />{photo.name} ↓
          </a>
        </li>)}</ul>
      </div>
    </section>
    <Booking fine />
    <footer className="foot">
      <ul>{socials.filter(link => link.name !== 'YouTube').map(link =>
        <li key={link.href}><a href={link.href} target="_blank" rel="noreferrer">{link.name}</a></li>)}</ul>
      <p>Stoley · Founder of <a href={clubview.instagram} target="_blank" rel="noreferrer">ClubView Records</a></p>
    </footer>
  </>
}

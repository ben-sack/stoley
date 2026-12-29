import Booking from './Booking'
import Clips from './Clips'
import Door from './Door'
import Loop from './Loop'
import Music from './Music'
import Opening from './Opening'
import Shows from './Shows'
import { bio, booking, clubview, pressPhotos, sets, socials } from './content'

const nav = [['Music', '#music'], ['Shows', '#shows'], ['Press kit', '#press'], ['Book', '#book']]

/** Website prototype A: the site leads, and a few of our objects lie on it. */
export default function Page() {
  return (
    <>
      <a className="skip" href="#music">Skip to the music</a>
      <nav className="bar" aria-label="Main">
        <a href="#top" className="bar-logo" aria-label="Stoley, back to the top"><img src="/proto-a/photos/logo-cream.webp" alt="" width={1000} height={468} /></a>
        {nav.map(([t, h]) => <a key={h} href={h}>{t}</a>)}
      </nav>

      <main>
        <Opening />

        <section className="open" aria-label="Who he is">
          <picture className="open-photo">
            <source media="(max-width: 899px)" srcSet="/proto-a/photos/portrait-small.webp" width={860} height={806} />
            <img src="/proto-a/photos/portrait.webp" width={1300} height={1381} alt="Stoley at the decks in warm light, looking up and laughing." loading="lazy" />
          </picture>
          <h2><img className="open-logo" src="/proto-a/photos/logo-cream.webp" width={1000} height={468} alt="Stoley" /></h2>
          <div className="open-say">
            <p>Rolling basslines, big drums, vocals that stick. Founder of ClubView Records.</p>
          </div>
          <a className="open-single" href="#music"><img src="/proto-a/stills/single.webp" width={760} height={584} alt="" /><span>Out now: Twilight Zone</span></a>
        </section>

        <section className="proof" aria-label="In short">
          <p className="proof-big"><span><b>10,000+</b> at Gunnersbury Park, London. </span><span><b>7,000+</b> in New York City. </span><span>Toured with <b>FISHER.</b> </span><span>Played <b>EDC Las Vegas</b> and <b>Bonnaroo.</b></span></p>
          <div className="proof-more">
            <p><b>Released on</b> Catch &amp; Release, In / Rotation and ClubView Records</p>
            <p><b>On the radar of</b> Fisher, Chris Lake, Noizu, Wax Motif and Deeper Purpose</p>
          </div>
        </section>

        <Music />
        <section className="sets" aria-labelledby="sets"><h3 id="sets">Live sets</h3><ul>{sets.map((s) => <li key={s.href}><a href={s.href} target="_blank" rel="noreferrer"><b>{s.title}</b> <span>{s.site}</span></a></li>)}</ul></section>
        <Shows />
        <Clips />

        <section className="club" id="clubview" aria-labelledby="club-h">
          <h2 id="club-h">ClubView</h2>
          <div className="club-film"><Loop src="/proto-a/clips/clubview-wurstkuche-1.mp4" poster="/proto-a/clips/clubview-wurstkuche-1.webp" w={960} h={540} label="A crowd around the decks at Würstküche, under a red ceiling." /></div>
          <p className="club-lead">Stoley’s label and party series in West LA.</p>
          <div className="club-text">
            <p><b>The label.</b> New house and techno every month, from artists around the world.</p>
            <p><b>Würstküche, monthly.</b> A German bratwurst hall turned club night: full production, lights and sound.</p>
            <p><b>The View, monthly.</b> ClubView’s own cocktail lounge. Same energy, a more intimate room. <a href={clubview.view} target="_blank" rel="noreferrer">theview.la</a></p>
          </div>
          <p className="acts"><a className="act" href={clubview.instagram} target="_blank" rel="noreferrer">Upcoming dates</a><a className="act line" href={clubview.promos} target="_blank" rel="noreferrer">Send promos</a></p>
        </section>

        <section className="press" id="press" aria-labelledby="press-h">
          <h2 id="press-h">Press kit</h2>
          <a className="press-book" href="/proto-a/press/stoley-epk.pdf" target="_blank" rel="noreferrer"><img src="/proto-a/stills/book.webp" width={1000} height={837} loading="lazy" alt="" /><span className="act">Download press kit <small>PDF, 2.3 MB</small></span></a>
          <div className="press-bio">
            <p className="press-lead">{bio[0].split('. Before')[0]}.</p>
            <details><summary>Full bio</summary><p>Before{bio[0].split('. Before')[1]}</p>{bio.slice(1).map((p) => <p key={p.slice(0, 20)}>{p}</p>)}</details>
          </div>
          <div className="press-photos">
            <h3>Photos</h3><p>Full size, for press. Photo credits to come.</p>
            <ul>{pressPhotos.map((p) => <li key={p.id} style={{ '--a': p.w / p.h } as React.CSSProperties}><a href={`/proto-a/press/stoley-${p.id}.jpg`} download><img src={`/proto-a/press/${p.id}-thumb.webp`} width={p.w} height={p.h} loading="lazy" alt="" /><span>{p.name}</span></a></li>)}</ul>
          </div>
        </section>

        <Booking email={booking.email} />
        <Door />
      </main>

      <footer className="foot">
        <ul>{socials.map((s) => <li key={s.name}><a href={s.href} target="_blank" rel="noreferrer">{s.name}</a></li>)}</ul>
        <p>Bookings: <a href={`mailto:${booking.email}`}>{booking.email}</a></p>
        <p>© 2026 Stoley</p>
      </footer>
    </>
  )
}

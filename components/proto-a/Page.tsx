import Booking from './Booking'
import Clips from './Clips'
import Door from './Door'
import Loop from './Loop'
import Music from './Music'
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
        <header className="open" id="top">
          <picture className="open-photo">
            <source media="(max-width: 899px)" srcSet="/proto-a/photos/portrait-small.webp" width={860} height={806} />
            <img src="/proto-a/photos/portrait.webp" width={1300} height={1381} alt="Stoley at the decks in warm light, looking up and laughing." fetchPriority="high" />
          </picture>
          <h1>
            <img className="open-logo" src="/proto-a/photos/logo-cream.webp" width={1000} height={468} alt="Stoley" fetchPriority="high" />
            <span>House DJ and producer from Los Angeles</span>
          </h1>
          <div className="open-say">
            <p>Founder of ClubView Records and its parties. Support on FISHER’s world tour. Played EDC Las Vegas, Bonnaroo and Gunnersbury Park.</p>
            <p className="acts"><a className="act" href="#music">Hear the music</a><a className="act line" href="#book">Book Stoley</a></p>
          </div>
          <a className="open-single" href="#music"><img src="/proto-a/stills/single.webp" width={760} height={584} alt="" /><span>New single: Twilight Zone</span></a>
        </header>

        <section className="proof" aria-label="In short">
          <figure><picture><source media="(max-width: 899px)" srcSet="/proto-a/photos/pinnacle-small.webp" width={900} height={1125} /><img src="/proto-a/photos/pinnacle.webp" width={2000} height={1332} loading="lazy" alt="A full hall seen from the back. Blue light, and Stoley’s name on the screen above the stage." /></picture><figcaption>The Pinnacle, Nashville</figcaption></figure>
          <p className="proof-big">Over <b>10,000</b> people at Gunnersbury Park in London. More than <b>7,000</b> in New York City. Support for <b>FISHER</b> on his world tour. <b>EDC Las Vegas. Bonnaroo.</b></p>
          <div className="proof-more">
            <p>His records are out on Catch &amp; Release, Insomniac’s In / Rotation and his own ClubView Records. Fisher, Chris Lake, Noizu, Wax Motif and Deeper Purpose have taken notice.</p>
            <p>Before house music he wrote indie pop. That earlier project has more than 44 million streams on Spotify.</p>
          </div>
        </section>

        <Music />
        <section className="sets" aria-labelledby="sets"><h3 id="sets">Whole sets</h3><ul>{sets.map((s) => <li key={s.href}><a href={s.href} target="_blank" rel="noreferrer"><b>{s.title}</b> <span>on {s.site}</span></a></li>)}</ul></section>
        <Shows />
        <Clips />

        <section className="club" id="clubview" aria-labelledby="club-h">
          <h2 id="club-h">ClubView</h2>
          <div className="club-film"><Loop src="/proto-a/clips/clubview-wurstkuche-1.mp4" poster="/proto-a/clips/clubview-wurstkuche-1.webp" w={960} h={540} label="Stoley and friends behind the decks at Würstküche, under a red ceiling." /></div>
          <p className="club-lead">Stoley’s own label and party series, from the heart of West Los Angeles.</p>
          <div className="club-text">
            <p><b>The label</b> puts out new house and techno every month, by artists from around the world.</p>
            <p><b>Würstküche, monthly.</b> A German bratwurst hall that had never hosted parties until ClubView took it over and brought in the production, the lights and the security.</p>
            <p><b>The View, monthly.</b> ClubView’s own cocktail lounge and bar. Same energy, more intimate. <a href={clubview.view} target="_blank" rel="noreferrer">theview.la</a></p>
            <p><b>A few times a year,</b> a larger event with touring DJs, often from the UK.</p>
          </div>
          <p className="acts"><a className="act" href={clubview.instagram} target="_blank" rel="noreferrer">Dates on @clubviewrecords</a><a className="act line" href={clubview.promos} target="_blank" rel="noreferrer">Send a promo</a></p>
        </section>

        <section className="press" id="press" aria-labelledby="press-h">
          <h2 id="press-h">Press kit</h2>
          <a className="press-book" href="/proto-a/press/stoley-epk.pdf" target="_blank" rel="noreferrer"><img src="/proto-a/stills/book.webp" width={1000} height={837} loading="lazy" alt="" /><span className="act">Open the press kit <small>PDF, 2.3 MB</small></span></a>
          <div className="press-bio">
            <p className="press-lead">{bio[0].split('. Before')[0]}.</p>
            <p>Before{bio[0].split('. Before')[1]}</p><p>{bio[1]}</p>
            <details><summary>Read the whole biography</summary>{bio.slice(2).map((p) => <p key={p.slice(0, 20)}>{p}</p>)}</details>
          </div>
          <div className="press-photos">
            <h3>Photographs</h3><p>Full size, for print and web. Photographers: credit to come.</p>
            <ul>{pressPhotos.map((p) => <li key={p.id} style={{ '--a': p.w / p.h } as React.CSSProperties}><a href={`/proto-a/press/stoley-${p.id}.jpg`} download><img src={`/proto-a/press/${p.id}-thumb.webp`} width={p.w} height={p.h} loading="lazy" alt="" /><span>{p.name} <small>{p.w} by {p.h}</small></span></a></li>)}</ul>
          </div>
        </section>

        <Booking name={booking.name} email={booking.email} />
        <Door />
      </main>

      <footer className="foot">
        <ul>{socials.map((s) => <li key={s.name}><a href={s.href} target="_blank" rel="noreferrer">{s.name}</a></li>)}</ul>
        <p>Bookings: {booking.name}, <a href={`mailto:${booking.email}`}>{booking.email}</a></p>
      </footer>
    </>
  )
}

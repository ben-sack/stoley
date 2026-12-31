'use client'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { socials } from './content'

const TO = '/__forms.html' // public/__forms.html: Netlify takes the requests in and mails them on. The address is set there, not in this site

// fine: the lab's larger render of the same lamp, in the same place
export default function Booking({ fine = false }: { fine?: boolean }) {
  const [lit, setLit] = useState(true), [state, setState] = useState<'open' | 'sending' | 'sent' | 'failed'>('open'), thanks = useRef<HTMLParagraphElement>(null)
  useEffect(() => { if (state === 'sent') thanks.current?.focus({ preventScroll: true }) }, [state])
  const send = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault(); if (state === 'sending') return
    const body = new URLSearchParams(Array.from(new FormData(e.currentTarget), ([k, v]) => [k, String(v)])).toString()
    setState('sending')
    try { const r = await fetch(TO, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body }); setState(r.ok ? 'sent' : 'failed') } catch { setState('failed') }
  }
  return (
    <section className="book" id="book" aria-labelledby="book-h" data-lit={lit}>
      {(['off', 'on'] as const).map((s) => <div key={s} className={`book-lamp ${s}`}>{fine ? <picture>
        <source type="image/avif" srcSet={[1600, 2400, 3200, 3840].map((w) => `/studio/lamp/lamp-${s}-${w}.avif ${w}w`).join(', ')} sizes="max(100vw, 1300px)" />
        <img src={`/studio/lamp/lamp-${s}-2400.webp`} width={3840} height={2400} alt="" loading="lazy" />
      </picture> : <img src={`/site/stills/lamp-wide-${s}.webp`} width={1600} height={1000} alt="" loading="lazy" />}</div>)}
      <button type="button" className="book-switch" aria-pressed={lit} aria-label="Desk lamp" onClick={() => setLit(!lit)} />
      <h2 id="book-h">Book Stoley</h2>
      {state === 'sent' ? (
        <div className="ask-done"><p ref={thanks} tabIndex={-1}>Got it. You’ll hear back within 48 hours.</p><button type="button" className="act line" onClick={() => setState('open')}>Send another</button></div>
      ) : (
        <form className="ask" name="booking" method="POST" action={TO} onSubmit={send}>
          <input type="hidden" name="form-name" value="booking" />
          <p className="quiet" aria-hidden="true"><input name="website" tabIndex={-1} autoComplete="off" /></p>
          <label className="half long">Name<input name="name" autoComplete="name" required /></label>
          <label className="half long">Email<input name="email" type="email" autoComplete="email" required /></label>
          <label>Event or venue<input name="event" required /></label>
          <label className="half">City<input name="city" autoComplete="address-level2" /></label>
          <label className="half">Date or month<input name="date" /></label>
          <label>Details<textarea name="details" rows={2} /></label>
          <div className="ask-end">
            <button className="act" type="submit" disabled={state === 'sending'}>{state === 'sending' ? 'Sending' : 'Send request'}</button>
            <p role="status">{state === 'failed' ? <>That didn’t go through. Try again, or message Stoley on <a href={socials[0].href} target="_blank" rel="noreferrer">Instagram</a>.</> : 'You’ll hear back within 48 hours.'}</p>
          </div>
        </form>
      )}
    </section>
  )
}

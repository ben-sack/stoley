'use client'
import { useState, type FormEvent } from 'react'

export default function Booking({ name, email }: { name: string; email: string }) {
  const [lit, setLit] = useState(true), [asked, setAsked] = useState(false), [copied, setCopied] = useState(false)
  const send = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const f = new FormData(e.currentTarget), g = (k: string) => String(f.get(k) ?? '').trim()
    const lines = [['Name', g('who')], ['Event or venue', g('event')], ['City', g('city')], ['Date', g('date')]].filter(([, v]) => v).map(([k, v]) => `${k}: ${v}`)
    location.href = `mailto:${email}?subject=${encodeURIComponent(`Booking Stoley${g('event') ? `: ${g('event')}` : ''}`)}&body=${encodeURIComponent([...lines, '', g('more')].join('\r\n'))}`
    setAsked(true)
  }
  const copy = async () => { try { await navigator.clipboard.writeText(email); setCopied(true) } catch { setCopied(false) } }
  return (
    <section className="book" id="book" aria-labelledby="book-h" data-lit={lit}>
      {(['off', 'on'] as const).map((s) => <picture key={s} className={`book-lamp ${s}`}><source media="(max-width: 899px)" srcSet={`/proto-a/stills/lamp-tall-${s}.webp`} /><img src={`/proto-a/stills/lamp-wide-${s}.webp`} width={1600} height={1000} alt="" loading="lazy" /></picture>)}
      <button type="button" className="book-switch" aria-pressed={lit} aria-label="Desk lamp" onClick={() => setLit(!lit)} />
      <div className="book-say">
        <h2 id="book-h">Book Stoley</h2>
        <p>Write to {name}:</p>
        <p className="book-mail"><a href={`mailto:${email}`}>{email}</a></p>
        <p><button type="button" className="act line" onClick={copy}>{copied ? 'Copied' : 'Copy the address'}</button></p>
      </div>
      <form className="slip" onSubmit={send}>
        <label>Your name<input name="who" autoComplete="name" required /></label>
        <label>Event or venue<input name="event" required /></label>
        <label className="half">City<input name="city" autoComplete="address-level2" /></label>
        <label className="half">Date<input name="date" placeholder="or roughly when" /></label>
        <label>Anything else<textarea name="more" rows={2} /></label>
        <button className="act" type="submit">Open it in my mail app</button>
        <p role="status">{asked ? 'Your mail app should now be open with this written out. Nothing goes out until you send it there. If nothing opened, copy the address instead.' : 'This writes the email for you. You send it yourself.'}</p>
      </form>
    </section>
  )
}

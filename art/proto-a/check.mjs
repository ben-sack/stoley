// Behaviour of prototype A without 3D: plain HTML, keyboard, dialog, booking mail, anchors, overflow, contrast, reduced motion.
//   node art/proto-a/check.mjs                      the local build
//   BASE=https://... node art/proto-a/check.mjs     a real address; the form is still answered here, nothing is sent
import { readFileSync } from 'node:fs'
import { open, PAGE, to } from './site.mjs'
let bad = 0; const say = (ok, what, more = '') => { if (!ok) bad++; console.log(ok ? 'ok  ' : 'FAIL', what, more) }
const run = async (kind, opts, fn) => { const o = await open(kind, { gl: false, ...opts }); try { await o.p.goto(PAGE); await o.p.waitForTimeout(700); await fn(o) } catch (e) { say(false, `${kind} run`, e.message.split('\n')[0]) } finally { await o.b.close() } }

await Promise.all([
  run('desk', { javaScriptEnabled: false }, async ({ p }) => {
    const t = await p.locator('.pa').innerText(), links = await p.locator('.list li a').evaluateAll((a) => a.map((x) => x.href))
    say(links.length === 15 && new Set(links).size === 15, 'without JavaScript: 15 releases, 15 different links', `${links.length}/${new Set(links).size}`)
say(!/[\w.]+@[\w-]+\.\w+|mailto:/.test(await p.content()), 'no email address anywhere in the page')
    say((await p.locator('meta[name=robots][content*=noindex]').count()) === 0, 'search engines may list the page')
    say((await p.locator('.door a').getAttribute('href')) === '/room', 'the door leads to the room')
    say((await p.locator('h1').count()) === 1, 'one h1')
    say((await p.locator('img:not([alt])').count()) === 0, 'every image has an alt attribute')
  }),
  ...['desk', 'phone'].map((kind) => run(kind, {}, async ({ p, log }) => {
    for (let y = 0; y < 14000; y += 700) { await p.evaluate((y) => scrollTo(0, y), y); await p.waitForTimeout(60) }
    const o = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]); say(o[0] <= o[1], `${kind}: no sideways scrolling`, o.join('/'))
    const broken = await p.evaluate(() => [...document.images].filter((i) => i.complete && !i.naturalWidth && i.currentSrc).map((i) => i.currentSrc.split('/').pop())); say(!broken.length, `${kind}: no broken pictures`, broken.join(' '))
    const dead = await p.evaluate(() => [...document.querySelectorAll('.pa a[href^="#"]')].filter((a) => !document.querySelector(a.getAttribute('href'))).map((a) => a.href)); say(!dead.length, `${kind}: page anchors all lead somewhere`, dead.join(' '))
    const small = await p.evaluate(() => [...document.querySelectorAll('.pa a, .pa button')].map((e) => [e, e.getBoundingClientRect()]).filter(([e, r]) => r.width && r.height && r.height < 24 && !e.closest('.shows-head p')) /* links inside a sentence are exempt */.map(([e, r]) => `${e.textContent.slice(0, 18)} ${e.closest('p') ? 'in text ' : ''}${Math.round(r.height)}`)); say(!small.length, `${kind}: targets at least 24 px high`, small.slice(0, 8).join(', '))
    const low = await p.evaluate(() => {
      const L = ([r, g, b]) => { const f = (v) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b) }, n = (s) => (s.match(/[\d.]+/g) ?? []).map(Number), out = []
      for (const e of document.querySelectorAll('.pa *')) {
        if (![...e.childNodes].some((c) => c.nodeType === 3 && c.textContent.trim()) || !e.getClientRects().length) continue
        const s = getComputedStyle(e); if (s.visibility === 'hidden') continue; let b = e, bg; while (b && !bg) { const c = n(getComputedStyle(b).backgroundColor); if (c.length === 3 || c[3] === 1) bg = c; b = b.parentElement } bg ??= [255, 255, 255]
        const c = n(s.color), a = c[3] ?? 1, m = c.slice(0, 3).map((v, i) => v * a + bg[i] * (1 - a)), [x, y] = [L(m), L(bg)].sort((p, q) => q - p), k = (x + 0.05) / (y + 0.05), px = parseFloat(s.fontSize)
        if (k < (px >= 24 ? 3 : 4.5)) out.push(`${e.className || e.tagName} "${e.textContent.trim().slice(0, 20)}" ${k.toFixed(1)}`)
      } return [...new Set(out)]
    }); say(!low.length, `${kind}: text contrast against its flat ground`, low.slice(0, 10).join(' | '))
    const other = [...new Set(log)].filter((l) => !/WebGL|3D left out|GL Driver|BindToCurrentSequence|music-(wide|tall)|Failed to load resource/.test(l)); say(!other.length, `${kind}: clean console`, other.join(' | '))
  })),
  run('desk', {}, async ({ p }) => {
    const seen = []; let noRing = []
    for (let i = 0; i < 140; i++) {
      await p.keyboard.press('Tab'); await p.waitForFunction(() => { const r = document.activeElement.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight }, null, { timeout: 1500 }).catch(() => {})
      const f = await p.evaluate(() => { const e = document.activeElement; if (!e || e === document.body) return null; const s = getComputedStyle(e), r = e.getBoundingClientRect(); return { n: (e.getAttribute('aria-label') || e.textContent || e.getAttribute('name') || e.tagName).trim().slice(0, 40), ring: s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2, seen: r.bottom > 0 && r.top < innerHeight, sec: e.closest('section,nav,footer,header')?.className } })
      if (!f) break; seen.push(f); if (!f.ring) noRing.push(f.n)
    }
    say(seen.length > 60, 'keyboard: reaches', `${seen.length} stops in ${[...new Set(seen.map((s) => s.sec))].join(', ')}`); say(!noRing.length, 'keyboard: every stop has a visible ring', noRing.slice(0, 8).join(' | ')); say(seen.every((s) => s.seen), 'keyboard: every stop is on screen', seen.filter((s) => !s.seen).slice(0, 5).map((s) => s.n).join(' | '))
  }),
  run('desk', { reducedMotion: 'reduce' }, async ({ p }) => {
    await to(p, '.shows'); await p.waitForTimeout(500); const b = p.locator('.print').nth(4), name = await b.getAttribute('aria-label')
    await b.focus(); await p.keyboard.press('Enter'); await p.waitForTimeout(300)
    say(await p.locator('dialog.night').evaluate((d) => d.open), 'print opens with Enter', name)
    say((await p.evaluate(() => document.getAnimations().filter((a) => a.playState === 'running').length)) === 0, 'reduced motion: nothing is animating in the dialog')
    say(await p.evaluate(() => [...document.querySelectorAll('video')].every((v) => v.paused)), 'reduced motion: no clip plays by itself')
    await p.keyboard.press('Escape'); await p.waitForTimeout(300)
    say((await p.evaluate(() => document.activeElement.getAttribute('aria-label'))) === name, 'Escape closes it and focus returns')
    await to(p, '.music'); await p.locator('.list li button').nth(6).click(); await p.waitForTimeout(200); const t = await p.locator('.list li b').nth(6).innerText(); say((await p.locator('.now-title').innerText()) === t, 'list picks a release without 3D', t)
    say((await p.locator('iframe').count()) === 0, 'no outside player before Play is pressed')
  }),
  run('phone', {}, async ({ p }) => {
    let code = 500, body = ''; await p.route('**/__forms.html', (r) => { body = r.request().postData() ?? ''; return r.fulfill({ status: code, body: '' }) }); await to(p, '.book')
    await p.click('.ask button[type=submit]'); say(!body, 'form: does not send while empty')
    await p.fill('[name=name]', 'A & B'); await p.fill('[name=email]', 'someone@example.com'); await p.fill('[name=event]', 'Test night'); await p.fill('[name=details]', 'Zeile 1\nüber 2'); await p.click('.ask button[type=submit]'); await p.waitForTimeout(400)
    say(/didn.t go through/.test(await p.locator('.ask [role=status]').innerText()) && (await p.inputValue('[name=event]')) === 'Test night', 'form: a refusal is said plainly and what was written stays')
    code = 200; await p.click('.ask button[type=submit]'); await p.waitForTimeout(400); const f = new URLSearchParams(body)
    say(f.get('form-name') === 'booking' && f.get('name') === 'A & B' && f.get('details').includes('über 2') && !f.get('website'), 'form: sends every field', [...f.keys()].join(' '))
    const known = [...readFileSync('public/__forms.html', 'utf8').matchAll(/ name="(\w+)"/g)].map((m) => m[1]); say([...f.keys()].every((k) => k === 'form-name' || known.includes(k)), 'form: Netlify is told about every field')
    say(/Got it/.test(await p.locator('.ask-done').innerText()) && (await p.evaluate(() => document.activeElement.textContent.startsWith('Got it'))), 'form: says so once it is taken, and focus goes there')
  }),
])
console.log(bad ? `${bad} failed` : 'all passed'); process.exit(bad ? 1 : 0)

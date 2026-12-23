// Required smoke scenarios, run as independent parallel contexts. usage: node smoke.mjs [url or port]
import { chromium } from 'playwright-core'
import { baseUrl } from './target.mjs'
const base = baseUrl(process.argv[2]), lab = base + '/after-hours/lab'
const args = ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=user-gesture-required']
const b = await chromium.launch({ channel: 'chrome', headless: true, args })
const noGl = await chromium.launch({ channel: 'chrome', headless: true, args: ['--disable-gpu', '--disable-3d-apis'] })
const results = []
const must = (ok, msg) => { if (!ok) throw new Error(msg) }
async function test(name, fn, { browser = b, ...ctx } = {}) {
  const c = await browser.newContext({ viewport: { width: 1000, height: 640 }, ...ctx }), p = await c.newPage(), errs = []
  p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => m.type() === 'error' && errs.push(`${m.text()} ${m.location().url}`))
  // count every audio element the page makes, so overlap is measured rather than assumed
  await p.addInitScript(() => { window.__a = []; const A = window.Audio; window.Audio = function (...x) { const e = new A(...x); window.__a.push(e); return e } })
  const t = Date.now()
  try { const note = await fn(p); results.push([true, name, note ?? '', errs, Date.now() - t]) } catch (e) { results.push([false, name, e.message.split('\n')[0], errs, Date.now() - t]) }
  await c.close()
}
const ready = (p) => p.waitForSelector('[data-ready=true]', { timeout: 45000 })
const status = (p, s) => p.waitForSelector(`[data-status=${s}]`, { timeout: 15000 })
const sounding = (p) => p.evaluate(() => window.__a.filter((a) => !a.paused).length)
const btn = (p, n) => p.getByRole('button', { name: n, exact: true })

await Promise.all([
  test('homepage opens with 13 covers, does not load 3D files', async (p) => {
    const urls = []; p.on('request', (r) => urls.push(r.url()))
    await p.goto(base, { waitUntil: 'load' }); await p.waitForSelector('#releases')
    const n = await p.locator('#releases img').count(); must(n === 13, `${n} covers`)
    must(!urls.some((u) => /after-hours|\.glb|\.hdr/.test(u)), 'homepage requested lab files')
  }),
  test('overview -> cabinet -> deck -> back with Escape', async (p) => {
    await p.goto(lab); await ready(p); await btn(p, 'Go to the records').click(); await p.waitForSelector('[data-view=cabinet]')
    await p.waitForTimeout(2300); await p.mouse.click(409, 470); await p.waitForSelector('[data-view=deck]', { timeout: 4000 })
    await p.keyboard.press('Escape'); await p.waitForSelector('[data-view=cabinet]'); await p.keyboard.press('Escape'); await p.waitForSelector('[data-view=overview]')
    await btn(p, 'Go to the records').click(); await btn(p, 'Turntable').click(); await p.waitForSelector('[data-view=deck]')
  }),
  test('select, play, pause, resume, switch: one sound, no phantom playing', async (p) => {
    await p.goto(lab + '?view=cabinet'); await ready(p); must((await sounding(p)) === 0, 'sound before a gesture')
    await btn(p, 'Play').click(); await status(p, 'playing'); must((await sounding(p)) === 1, 'not exactly one source')
    await btn(p, 'Pause').click(); await status(p, 'paused'); must((await sounding(p)) === 0, 'still sounding when paused')
    await btn(p, 'Play').click(); await status(p, 'playing')
    const t0 = await p.evaluate(() => window.__a.at(-1).currentTime); await p.keyboard.press('Escape'); await p.waitForTimeout(700)
    must((await p.evaluate(() => window.__a.at(-1).currentTime)) > t0 && (await sounding(p)) === 1, 'camera move interrupted the music')
    await btn(p, 'Go to the records').click(); await p.getByRole('button', { name: /^Annie/ }).click(); await status(p, 'unavailable')
    must((await sounding(p)) === 0, 'sound after picking a record with no audio'); must((await btn(p, 'Play').count()) === 0, 'Play offered with no media')
    must((await p.getByRole('link', { name: /Spotify/ }).count()) === 1, 'no external link')
    for (const n of [/side A/, /side B/, /^Yesu/, /side A/, /side B/]) await p.getByRole('button', { name: n }).click()
    await btn(p, 'Play').click(); await status(p, 'playing'); must((await sounding(p)) === 1, 'overlap after rapid switching')
    must((await p.evaluate(() => window.__a.filter((a) => !a.paused)[0].src)).endsWith('test-loop-b.m4a'), 'wrong source')
  }),
  test('missing file gives an error state, then retry works', async (p) => {
    await p.route('**/audio/*.m4a', (r) => r.abort()); await p.goto(lab + '?simple=1'); await btn(p, 'Play').click()
    await p.getByText('could not be played').waitFor({ timeout: 8000 }); await p.unroute('**/audio/*.m4a')
    await btn(p, 'Try again').click(); await btn(p, 'Pause').waitFor({ timeout: 8000 }); return 'network errors here are deliberate'
  }),
  test('narrow touch viewport: tap controls, no sideways scroll', async (p) => {
    await p.goto(lab); await ready(p); await btn(p, 'Go to the records').tap(); await p.getByRole('button', { name: /^Push That/ }).tap(); await status(p, 'unavailable')
    must(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'overflow')
    const off = await p.evaluate(() => [...document.querySelectorAll('header button, section button, section a')].filter((e) => { const r = e.getBoundingClientRect(); return r.left < 0 || r.right > innerWidth || r.bottom > innerHeight }).map((e) => e.textContent))
    must(!off.length, 'off screen: ' + off)
  }, { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 }),
  test('keyboard only: reach the records, choose, play', async (p) => {
    await p.goto(lab); await ready(p)
    const to = async (re) => { for (let i = 0; i < 25; i++) { await p.keyboard.press('Tab'); if (re.test(await p.evaluate(() => document.activeElement?.getAttribute('aria-label') ?? document.activeElement?.textContent ?? ''))) return } throw new Error('cannot tab to ' + re) }
    await to(/Go to the records/); await p.keyboard.press('Enter'); await to(/side B/); await p.keyboard.press('Enter'); await to(/^Play$/); await p.keyboard.press('Enter'); await status(p, 'playing')
  }),
  test('no WebGL: simple view plays', async (p) => {
    await p.goto(lab); await p.getByRole('alert').first().waitFor({ timeout: 15000 }); await btn(p, 'Play').click(); await btn(p, 'Pause').waitFor({ timeout: 8000 })
  }, { browser: noGl }),
  test('reduced motion: camera cuts', async (p) => {
    await p.goto(lab); await ready(p); await p.addStyleTag({ content: '.grain-overlay{display:none}*{transition:none!important}' }); await p.waitForTimeout(900) // the site-wide grain animates over everything
    await btn(p, 'Go to the records').click(); await p.waitForTimeout(350)
    const a = await p.screenshot(); await p.waitForTimeout(500); const c = await p.screenshot(); must(a.equals(c), 'view still moving 350 ms after the cut')
  }, { reducedMotion: 'reduce' }),
])
await Promise.all([b.close(), noGl.close()])
for (const [ok, n, note, errs, ms] of results) console.log(ok ? 'PASS' : 'FAIL', n, `(${(ms / 1000).toFixed(1)}s)`, note, errs.length ? '\n     console: ' + [...new Set(errs)].join(' | ').slice(0, 400) : '')
process.exit(results.every((r) => r[0]) ? 0 : 1)

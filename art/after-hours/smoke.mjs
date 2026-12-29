// Required smoke scenarios, run in contexts of their own. usage: node smoke.mjs <url or port> [part of a test's name]
import { mkdirSync } from 'fs'
import { loadavg } from 'os'
import { chromium } from 'playwright-core'
import { baseUrl } from './target.mjs'
const base = baseUrl(process.argv[2]), lab = base + '/after-hours/lab'
const args = ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=user-gesture-required']
const b = await chromium.launch({ channel: 'chrome', headless: true, args })
const noGl = await chromium.launch({ channel: 'chrome', headless: true, args: ['--disable-gpu', '--disable-3d-apis'] })
const results = []
const must = (ok, msg) => { if (!ok) throw new Error(msg) }
const jobs = []
const only = process.argv[3] // optional: part of a test's name
const test = (name, ...a) => { if (!only || name.includes(only)) jobs.push(() => run(name, ...a)) }
async function run(name, fn, { browser = b, ...ctx } = {}) {
  const c = await browser.newContext({ viewport: { width: 1000, height: 640 }, ...ctx }), p = await c.newPage(), errs = []
  p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => m.type() === 'error' && errs.push(`${m.text()} ${m.location().url}`))
  // count every audio element the page makes, so overlap is measured rather than assumed
  // every effect that really starts, and every audio context, for the same reason
  await p.addInitScript(() => { window.__fx = []; const s = AudioBufferSourceNode.prototype.start; AudioBufferSourceNode.prototype.start = function (...x) { window.__fx.push(performance.now()); return s.apply(this, x) }; window.__ctx = 0; const C = window.AudioContext; window.AudioContext = class extends C { constructor(...x) { super(...x); window.__ctx++ } } })
  await p.addInitScript(() => { window.__a = []; const A = window.Audio; window.Audio = function (...x) { const e = new A(...x); window.__a.push(e); return e } })
  const t = Date.now()
  try { const note = await fn(p); results.push([true, name, note ?? '', errs, Date.now() - t]) } catch (e) { results.push([false, name, e.message.split('\n')[0], errs, Date.now() - t]) }
  await c.close()
}
const ready = (p) => p.waitForSelector('[data-ready=true]', { timeout: 45000 })
const status = (p, s) => p.waitForSelector(`[data-status=${s}]`, { timeout: 15000 })
const sounding = (p) => p.evaluate(() => window.__a.filter((a) => !a.paused).length)
const btn = (p, n) => p.getByRole('button', { name: n, exact: true })

/** Adds a silent clip that exists only in this page: green moving picture, red poster. `gone` gives it a file that is not there. */
const standIn = (p, gone = false) => p.evaluate(async (gone) => {
  const c = Object.assign(document.createElement('canvas'), { width: 320, height: 240 }), g = c.getContext('2d'); g.fillStyle = '#e01010'; g.fillRect(0, 0, 320, 240); const poster = c.toDataURL()
  const rec = new MediaRecorder(c.captureStream(20), { mimeType: 'video/webm' }), parts = []; rec.ondataavailable = (e) => parts.push(e.data)
  const over = new Promise((f) => { rec.onstop = f }); rec.start(); for (let i = 0; i < 24; i++) { g.fillStyle = i % 2 ? '#10d020' : '#10c820'; g.fillRect(0, 0, 320, 240); await new Promise((f) => setTimeout(f, 50)) } rec.stop(); await over
  window.__afterHoursStations.push({ kind: 'clip', title: 'Stand-in', clearance: 'test only', silent: true, poster, src: gone ? '/after-hours/video/not-there.mp4' : URL.createObjectURL(new Blob(parts, { type: 'video/webm' })) })
}, gone)
/** Average colour in the middle of the television's screen. */
async function screen(p) {
  const [x, y] = await p.evaluate(() => window.__afterHoursPoint('tv_screen')), shot = (await p.screenshot({ clip: { x: x - 25, y: y - 20, width: 50, height: 40 } })).toString('base64')
  return p.evaluate(async (b) => { const i = new Image(); i.src = 'data:image/png;base64,' + b; await i.decode(); const c = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }), g = c.getContext('2d'); g.drawImage(i, 0, 0, 1, 1); return [...g.getImageData(0, 0, 1, 1).data].slice(0, 3) }, shot)
}
const isRed = ([r, g]) => r > g * 1.6, isGreen = ([r, g]) => g > r * 1.6

// ---- ?move=free
const free = async (p, q = '') => { await p.goto(lab + '?move=free&stay&stats=1' + q); await ready(p); await p.waitForFunction(() => window.__afterHoursFree && !window.__afterHoursFree.map.gated, null, { timeout: 30000 }) }
test('free: the visitor is brought to the records without a click, and Back leaves them standing in the room', async (p) => {
  await p.goto(lab + '?move=free&stats=1'); must(await p.locator('[data-loader]').isVisible(), 'no loader'); must((await p.locator('nav:visible').count()) === 0 || await p.locator('[data-loader]').count(), 'buttons before the room')
  await p.waitForSelector('[data-mode=focus][data-thing=records]', { timeout: 60000 }); await btn(p, 'Back').waitFor(); await p.locator('[data-loader]').waitFor({ state: 'detached' })
  const a = await pose(p); await btn(p, 'Back').click(); await inMode(p, 'free'); await btn(p, 'Go to the records').waitFor(); const b = await pose(p); must(apart(a, b) > 1, 'did not step back into the room')
})
const pose = (p) => p.evaluate(() => window.__afterHoursFree.pose(true))
const place = (p, ...a) => p.evaluate((a) => window.__afterHoursFree.place(...a), a).then(() => p.waitForTimeout(120))
const spot = (p, at) => p.evaluate((a) => window.__afterHoursSpot(a), at)
const inMode = (p, m, t = 15000) => p.waitForSelector(`[data-mode=${m}]`, { timeout: t })
const apart = (a, b) => Math.hypot(a.x - b.x, a.z - b.z)
const wheel = async (p, steps, gap = 16) => { for (const d of steps) { await p.mouse.wheel(0, d); await p.waitForTimeout(gap) } }
/** A trackpad flick with its long tail, over the room at x, y. Each event carries the time it was made, as from real hardware, however late a busy machine hands it over. */
const flick = (p, x, y) => p.evaluate(([x, y]) => new Promise((done) => {
  const c = document.querySelector('canvas[data-engine]'), t0 = performance.now(); let i = 0
  const next = () => { const e = new WheelEvent('wheel', { deltaY: Math.round(90 * Math.exp(-i / 18)) + 1, clientX: x, clientY: y, bubbles: true, cancelable: true }); Object.defineProperty(e, 'timeStamp', { value: t0 + i * 16 }); c.dispatchEvent(e); ++i < 70 ? setTimeout(next, 16) : done() }
  next()
}), [x, y])
/** Waits for something to become true instead of for a time: a busy machine draws few frames. */
const soon = async (what, fn, ms = 12000) => { const t = Date.now(); while (!(await fn())) { if (Date.now() - t > ms) throw new Error(what); await new Promise((f) => setTimeout(f, 60)) } }

{
  test('front page: 15 releases, the door leads to /room, nothing of the room is loaded', async (p) => {
    const urls = []; p.on('request', (r) => urls.push(r.url()))
    await p.goto(base, { waitUntil: 'load' }); await p.waitForSelector('.list li'); await p.waitForTimeout(1500)
    const n = await p.locator('.list li').count(); must(n === 15, `${n} releases`); must((await p.locator('.door a').getAttribute('href')) === '/room', 'the door leads elsewhere')
    must(!urls.some((u) => /\/after-hours\/|\.hdr/.test(u)), 'the front page asked for files of the room')
  })
  test('the loading picture is wide enough: in any window up to 12:5 it is as high as the room, so nothing jumps', async (p) => {
    await p.goto(lab); const [w, h] = await p.evaluate(async () => { const i = new Image(); i.src = '/after-hours/poster.webp'; await i.decode(); return [i.naturalWidth, i.naturalHeight] }); must(w / h >= 2.399, `${w} x ${h}`)
  })
  test('overview -> cabinet -> deck -> back with Escape', async (p) => {
    await p.goto(lab); await ready(p); await btn(p, 'Go to the records').click(); await p.waitForSelector('[data-view=cabinet]')
    await p.waitForTimeout(2300); await p.mouse.click(409, 470); await p.waitForSelector('[data-view=deck]', { timeout: 4000 })
    await p.keyboard.press('Escape'); await p.waitForSelector('[data-view=cabinet]'); await p.keyboard.press('Escape'); await p.waitForSelector('[data-view=overview]')
    await btn(p, 'Go to the records').click(); await btn(p, 'Turntable').click(); await p.waitForSelector('[data-view=deck]')
  })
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
  })
  test('missing file gives an error state, then retry works', async (p) => {
    await p.route('**/audio/*.m4a', (r) => r.abort()); await p.goto(lab + '?simple=1'); await btn(p, 'Play').click()
    await p.getByText('could not be played').waitFor({ timeout: 8000 }); await p.unroute('**/audio/*.m4a')
    await btn(p, 'Try again').click(); await btn(p, 'Pause').waitFor({ timeout: 8000 }); return 'network errors here are deliberate'
  })
  test('narrow touch viewport: tap controls, no sideways scroll', async (p) => {
    await p.goto(lab); await ready(p); await btn(p, 'Go to the records').tap(); await p.getByRole('button', { name: /^Push That/ }).tap(); await status(p, 'unavailable')
    must(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'overflow')
    const off = await p.evaluate(() => [...document.querySelectorAll('header button, section button, section a')].filter((e) => { const r = e.getBoundingClientRect(); return r.left < 0 || r.right > innerWidth || r.bottom > innerHeight }).map((e) => e.textContent))
    must(!off.length, 'off screen: ' + off)
  }, { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 })
  test('keyboard only: reach the records, choose, play', async (p) => {
    await p.goto(lab); await ready(p)
    const to = async (re) => { for (let i = 0; i < 25; i++) { await p.keyboard.press('Tab'); if (re.test(await p.evaluate(() => document.activeElement?.getAttribute('aria-label') ?? document.activeElement?.textContent ?? ''))) return } throw new Error('cannot tab to ' + re) }
    await to(/Go to the records/); await p.keyboard.press('Enter'); await to(/side B/); await p.keyboard.press('Enter'); await to(/^Play$/); await p.keyboard.press('Enter'); await status(p, 'playing')
  })
  test('no WebGL: simple view plays', async (p) => {
    await p.goto(lab); await p.getByRole('alert').first().waitFor({ timeout: 15000 }); await btn(p, 'Play').click(); await btn(p, 'Pause').waitFor({ timeout: 8000 })
  }, { browser: noGl })
  test('reduced motion: camera cuts', async (p) => {
    await p.goto(lab); await ready(p); await p.addStyleTag({ content: '.grain-overlay{display:none}*{transition:none!important}' }); await p.waitForTimeout(900) // the site-wide grain animates over everything
    await btn(p, 'Go to the records').click(); await p.waitForTimeout(350)
    const a = await p.screenshot(); await p.waitForTimeout(500); const c = await p.screenshot(); must(a.equals(c), 'view still moving 350 ms after the cut')
  }, { reducedMotion: 'reduce' })
  test('pool: touch drag, fine aim, hint and second shot', async (p) => {
    await p.goto(lab + '?view=pool'); await ready(p)
    await p.getByText('Tap the table to aim').waitFor()
    const cdp = await p.context().newCDPSession(p)
    const drag = (type, x) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: x ? [{ x, y: 380, id: 0 }] : [] })
    await drag('touchStart', 160)
    for (let i = 1; i <= 8; i++) await drag('touchMove', 160 + i * 9)
    await drag('touchEnd')
    const angle = async () => +(await p.getByRole('slider', { name: /^Aim/ }).inputValue())
    await soon('touch drag stopped early', async () => await angle() > 0)
    const start = await angle()
    await btn(p, 'Fine').tap()
    const aim = p.getByRole('slider', { name: /^Aim/ }), rect = await aim.boundingBox()
    await p.touchscreen.tap(rect.x + rect.width * 0.8, rect.y + rect.height / 2)
    const change = async () => parseFloat(await aim.getAttribute('aria-valuetext')) - start
    await soon('fine aim failed to adjust and recenter', async () => {
      const delta = await change()
      return delta > 1.5 && delta < 2.5 && await angle() === 0
    })
    await btn(p, 'Center').tap(); await btn(p, 'Shoot').tap()
    await p.getByText(/Nice shot/).waitFor({ timeout: 40000 })
    await btn(p, 'Hint').tap(); await p.getByText('Try this line.').waitFor()
    await btn(p, 'Shoot').tap(); await p.getByText(/Nice shot/).waitFor({ timeout: 40000 })
  }, { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true })
  test('pool: walk over, aim by click and slider, shoot, rack again', async (p) => {
    await p.goto(lab + '?stats=1'); await ready(p); const t0 = Date.now(); await btn(p, 'Pool table').click(); await p.waitForSelector('[data-walking=true]')
    await p.waitForSelector('[data-walking=false]', { timeout: 15000 }); const s = (Date.now() - t0) / 1000; must(s > 2.3, `arrived after ${s} s`)
    const angle = () => p.getByRole('slider', { name: /^Aim/ }).inputValue()
    await p.waitForFunction(() => window.__afterHoursZones.states().pool === 'ready'); await p.mouse.click(560, 300); must((await angle()) > 0, 'a click on the cloth did not aim')
    await p.getByRole('slider', { name: /^Aim/ }).fill('0'); await btn(p, 'Shoot').click(); await p.getByText('Shot in play').waitFor()
    await p.getByText('Tap the table to aim').waitFor({ timeout: 40000 }); await btn(p, 'Rack again').click(); await p.keyboard.press('Escape'); await p.waitForSelector('[data-view=overview]')
    return `walk ${s.toFixed(1)} s`
  })
  test('skip ends the walk at once; changing direction on the way works', async (p) => {
    await p.goto(lab + '?stats=1'); await ready(p); await btn(p, 'Pool table').click(); await p.waitForTimeout(500); await btn(p, 'Skip walk').click(); await p.waitForSelector('[data-walking=false]', { timeout: 1000 })
    const at = () => p.evaluate(() => window.__afterHoursCamera()); must(Math.abs((await at())[2] + 3.55) < 0.05, `not at the table: ${await at()}`)
    await p.waitForFunction(() => window.__afterHoursZones.states().lounge === 'ready')
    await btn(p, 'Television').click(); await p.waitForTimeout(900); await btn(p, 'Back').click(); await p.waitForSelector('[data-walking=false]', { timeout: 15000 }); must((await at())[2] > 2.8, `not back at the start: ${await at()}`)
  })
  test('Skip walk is there on the way back to the records too, and has the focus', async (p) => {
    for (const from of ['pool', 'lounge']) {
      await p.goto(lab + '?view=' + from); await ready(p); await btn(p, 'Go to the records').focus(); await p.keyboard.press('Enter')
      await btn(p, 'Skip walk').waitFor({ timeout: 1500 }); must(await p.evaluate(() => document.activeElement?.textContent === 'Skip walk'), 'the focus is nowhere')
      await p.keyboard.press('Enter'); await p.waitForSelector('[data-walking=false][data-view=cabinet]', { timeout: 1500 }); must(!(await btn(p, 'Skip walk').count()), 'still offered after arriving')
    }
  })
  test('television: dials in the room and buttons move the same set', async (p) => {
    await p.goto(lab + '?view=lounge&stats=1'); await ready(p); await p.getByText('TV off').waitFor()
    const knob = await p.evaluate(() => window.__afterHoursPoint('tv_knob_power')); await p.mouse.click(...knob); await p.getByText(/CH 01/).waitFor({ timeout: 4000 })
    await btn(p, 'Previous channel').click(); await p.getByText(/CH 06 · Static/).waitFor(); await p.getByRole('slider', { name: 'Volume' }).fill('80'); await p.getByText('80%').waitFor()
    await btn(p, 'Simple view').click(); await p.getByText(/CH 06/).waitFor(); await btn(p, 'Power').click(); await p.getByText('TV off').waitFor()
  })
  test('effects are muted apart from the music, in both views', async (p) => {
    await p.goto(lab + '?view=cabinet'); await ready(p); await btn(p, 'Play').click(); await status(p, 'playing'); await btn(p, 'Effects on').click(); await btn(p, 'Effects off').waitFor()
    must(await p.evaluate(() => !window.__a.at(-1).muted), 'the music was muted too'); await btn(p, 'Mute').click(); await btn(p, 'Simple view').click(); await btn(p, 'Effects off').click(); await btn(p, 'Effects on').waitFor()
    must(await p.evaluate(() => window.__a.at(-1).muted), 'the music was unmuted too')
  })
  test('simple view on purpose: no alarm, not even when the old canvas goes; a real loss of the room does raise one', async (p) => {
    await p.goto(lab); await ready(p); const alarms = () => p.locator('p[role=alert]').count()
    await btn(p, 'Simple view').click(); await p.waitForTimeout(1300); must((await alarms()) === 0, 'alarm after leaving on purpose')
    await btn(p, 'Open the 3D room').click(); await ready(p); await btn(p, 'Simple view').click(); await btn(p, 'Open the 3D room').click(); await p.waitForTimeout(1300)
    must((await alarms()) === 0 && (await p.locator('canvas[data-engine]').count()) === 1, 'thrown out of the reopened room'); await ready(p)
    await p.evaluate(() => document.querySelector('canvas[data-engine]').getContext('webgl2').getExtension('WEBGL_lose_context').loseContext()); await p.locator('p[role=alert]').waitFor({ timeout: 4000 })
  })
  test('simple view: pool and television without 3D', async (p) => {
    await p.goto(lab + '?simple=1'); await btn(p, 'Shoot').scrollIntoViewIfNeeded(); await btn(p, 'Shoot').click(); await p.getByText('Shot in play').waitFor(); await p.getByText('Tap the table to aim').waitFor({ timeout: 40000 })
    await btn(p, 'Power').click(); await p.getByText(/CH 01/).waitFor(); must((await p.locator('section[aria-label=Television] video').count()) === 1, 'no picture')
  }, { browser: noGl })
  test('phone: the menu reaches the back room, with every control on screen', async (p) => {
    await p.goto(lab); await ready(p)
    for (const [name, at] of [['Pool table', 'pool'], ['Television', 'lounge'], ['Go to the records', 'cabinet']]) {
      await btn(p, name).tap(); await p.waitForSelector(`[data-view=${at}]`); await p.waitForSelector('[data-walking=false]', { timeout: 20000 })
      const off = await p.evaluate(() => [...document.querySelectorAll('button, input')].filter((e) => { const r = e.getBoundingClientRect(); return !e.closest('ul') && r.width && (r.left < 0 || r.right > innerWidth || r.top < 0 || r.bottom > innerHeight) }).map((e) => e.textContent || e.type)); must(!off.length, `${at}, off screen: ${off}`)
    }
  }, { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 })
  test('reduced motion: a cut to the pool table, and the shot is decided at once', async (p) => {
    await p.goto(lab + '?stats=1'); await ready(p); await btn(p, 'Pool table').click(); await p.waitForTimeout(300); must(Math.abs((await p.evaluate(() => window.__afterHoursCamera()))[2] + 3.55) < 0.05, 'did not cut')
    await btn(p, 'Shoot').click(); await p.waitForTimeout(300); must((await p.getByText('Shot in play').count()) === 0, 'still rolling')
  }, { reducedMotion: 'reduce' })
  test('silent clip: starts by itself, the record plays on, rests when out of view', async (p) => {
    await p.goto(lab + '?view=cabinet&stats=1'); await ready(p); await standIn(p); await btn(p, 'Play').click(); await status(p, 'playing')
    await btn(p, 'Back').click(); await btn(p, 'Television').click(); await btn(p, 'Skip walk').click(); await p.waitForSelector('[data-walking=false]', { timeout: 20000 })
    await btn(p, 'Power').click(); await btn(p, 'Previous channel').click(); await p.getByText('Stand-in · Silent').waitFor(); await btn(p, 'Pause TV').waitFor({ timeout: 8000 }); await p.waitForTimeout(1500)
    const seen = await screen(p); must(isGreen(seen), `no moving picture on the screen: ${seen}`); must((await p.getByRole('slider', { name: 'Volume' }).count()) === 0, 'volume offered for a silent clip'); must((await p.getByText('Placeholder').count()) === 0, 'labelled as a placeholder')
    must((await sounding(p)) === 1 && (await p.locator('[data-status=playing]').count()) === 1, 'the record stopped')
    await btn(p, 'Pause music').waitFor(); await btn(p, 'Pool table').click(); await btn(p, 'Skip walk').click(); await btn(p, 'Television').click(); await btn(p, 'Pause TV').waitFor({ timeout: 8000 })
    await btn(p, 'Simple view').click(); await p.getByText('Stand-in · Silent').scrollIntoViewIfNeeded(); await btn(p, 'Pause TV').waitFor({ timeout: 8000 }); must((await sounding(p)) === 1, 'the record stopped in the simple view')
  })
  test('Shoot is the first sound: heard at once, and nothing else starts', async (p) => {
    await p.goto(lab + '?view=pool'); await ready(p); await p.waitForTimeout(800); await p.getByRole('slider', { name: /^Power/ }).fill('100'); await p.getByRole('slider', { name: /^Aim/ }).fill('0'); await btn(p, 'Rack again').click()
    must((await p.evaluate(() => window.__ctx)) === 0, 'sound unlocked before Shoot')
    await p.evaluate(() => window.addEventListener('click', () => { window.__t = performance.now() }, { capture: true }))
    await btn(p, 'Shoot').click(); await p.getByText('Tap the table to aim').waitFor({ timeout: 40000 }); const { fx, ctx, t0, records } = await p.evaluate(() => ({ fx: window.__fx, ctx: window.__ctx, t0: window.__t, records: window.__a.length }))
    must(ctx === 1 && fx.length > 6, `${fx.length} sounds`); const first = Math.round(fx[0] - t0); must(first > 300 && first < 900, `first sound ${first} ms after the press`); must(records === 0 && (await p.locator('[data-status=playing]').count()) === 0, 'a record started')
    await btn(p, 'Television').click(); await btn(p, 'Skip walk').click(); await p.getByText('TV off').waitFor({ timeout: 15000 }); return `first sound ${first} ms after the press, ${fx.length} in all`
  })
  test('Shoot with effects off is silent; turned on, the next shot is heard', async (p) => {
    await p.goto(lab + '?view=pool'); await ready(p); await btn(p, 'Effects on').click(); const heard = () => p.evaluate(() => window.__fx.length), settled = () => p.getByText('Tap the table to aim').waitFor({ timeout: 40000 })
    await btn(p, 'Shoot').click(); await p.waitForTimeout(1500); must((await heard()) === 0, 'heard with effects off'); await settled(); await btn(p, 'Effects off').click(); await btn(p, 'Rack again').click(); await btn(p, 'Shoot').click(); await p.waitForTimeout(1500); must((await heard()) > 3, 'still silent')
  })
  test('Shoot while a record plays: both are heard, the record is left alone', async (p) => {
    await p.goto(lab + '?view=cabinet'); await ready(p); await btn(p, 'Play').click(); await status(p, 'playing'); await btn(p, 'Back').click(); await btn(p, 'Pool table').click(); await btn(p, 'Skip walk').click(); const n = await p.evaluate(() => window.__a.length), t = await p.evaluate(() => window.__a.at(-1).currentTime), fx = await p.evaluate(() => window.__fx.length)
    await btn(p, 'Shoot').click(); await p.waitForTimeout(2000); must((await p.evaluate(() => window.__fx.length)) > fx + 3, 'the shot is silent'); must((await sounding(p)) === 1 && (await p.evaluate(() => window.__a.length)) === n && (await p.evaluate(() => window.__a.at(-1).currentTime)) !== t && (await p.evaluate(() => window.__ctx)) === 1, 'the record was touched')
  })
  test('controls wait for arrival, and the keyboard can go on from where it is', async (p) => {
    await p.goto(lab); await ready(p)
    for (const [name, control] of [['Pool table', 'Shoot'], ['Television', 'Power']]) {
      await btn(p, name).focus(); await p.keyboard.press('Enter'); await btn(p, 'Skip walk').waitFor(); must((await btn(p, control).count()) === 0, `${control} shown on the way`)
      const at = () => p.evaluate(() => document.activeElement?.textContent ?? ''); must((await at()) === 'Skip walk', `focus on "${await at()}" during the walk`); await p.keyboard.press('Enter'); await btn(p, control).waitFor({ timeout: 15000 })
      must(await btn(p, control).evaluate((b) => document.activeElement !== document.body && document.activeElement.contains(b)), 'focus lost on arrival'); await p.keyboard.press('Tab'); must(await p.evaluate(() => !!document.activeElement.closest('section')), 'Tab does not reach the controls')
    }
  })
  test('real clip: no Play button while it loads, then it runs', async (p) => {
    let arrive; const held = new Promise((f) => { arrive = f }); await p.route('**/video/*.mp4', async (r) => { await held; await r.continue() })
    const urls = []; p.on('request', (r) => urls.push(r.url())); await p.goto(lab + '?view=lounge'); await ready(p); await p.waitForTimeout(800); must(!urls.some((u) => /\/video\//.test(u)), 'clip or poster loaded for a set that is off')
    await btn(p, 'Power').click(); await p.getByText('CH 01 · ClubView Records, Wurstkuche Venice · Silent').waitFor()
    await p.waitForTimeout(1200); must((await btn(p, 'Play TV').count()) === 0 && (await btn(p, 'Pause TV').count()) === 0, 'a button while loading'); arrive(); await btn(p, 'Pause TV').waitFor({ timeout: 10000 }); await btn(p, 'Pause TV').click(); await btn(p, 'Play TV').waitFor()
  })
  test('silent clip with reduced motion: poster until Play', async (p) => {
    await p.goto(lab + '?view=lounge&stats=1'); await ready(p); await standIn(p); await btn(p, 'Power').click(); await btn(p, 'Previous channel').click(); await btn(p, 'Play TV').waitFor(); await p.waitForTimeout(700)
    const still = await screen(p); must(isRed(still), `no poster on the screen: ${still}`); await btn(p, 'Play TV').click(); await btn(p, 'Pause TV').waitFor({ timeout: 8000 }); await p.waitForTimeout(700); const moving = await screen(p); must(isGreen(moving), `Play did not start it: ${moving}`)
  }, { reducedMotion: 'reduce' })
  test('clip whose file is missing: poster and a word about it, in both views', async (p) => {
    await p.goto(lab + '?view=lounge&stats=1'); await ready(p); await standIn(p, true); await btn(p, 'Power').click(); await btn(p, 'Previous channel').click(); await p.getByText('Stand-in · Unavailable').waitFor({ timeout: 8000 }); await p.waitForTimeout(1500)
    const still = await screen(p); must(isRed(still), `no poster on the screen: ${still}`); must((await btn(p, 'Play TV').count()) === 0, 'Play offered'); await btn(p, 'Simple view').click(); await p.getByText('Stand-in').scrollIntoViewIfNeeded(); await p.getByText('Stand-in · Unavailable').waitFor({ timeout: 8000 }); return 'the 404 is deliberate'
  })
  test('free: drag looks, keys walk and turn, a click on the floor walks there', async (p) => {
    await free(p); const a = await pose(p)
    await p.mouse.move(500, 300); await p.mouse.down(); await p.mouse.move(650, 320, { steps: 8 }); await p.mouse.up(); await p.waitForTimeout(400); const b = await pose(p); must(b.yaw < a.yaw - 0.1 && b.pitch < a.pitch && apart(a, b) < 0.01, 'dragging right and down did not look right and down')
    await p.keyboard.down('KeyW'); await p.waitForTimeout(900); await p.keyboard.up('KeyW'); await p.waitForTimeout(500); const c = await pose(p); must(apart(b, c) > 0.6 && apart(b, c) < 1.9, `walked ${apart(b, c)} m`); await p.waitForTimeout(300); must(apart(c, await pose(p)) < 0.02, 'did not stop')
    await p.keyboard.down('ArrowRight'); await p.waitForTimeout(500); await p.keyboard.up('ArrowRight'); await p.waitForTimeout(400); must((await pose(p)).yaw < c.yaw - 0.4, 'arrow right did not turn')
    await place(p, 2.3, 1.5, 0, -0.7); const [x, y] = await spot(p, [2.2, 0]); await p.mouse.click(x, y); await p.waitForTimeout(300); must((await p.locator('[data-mode=travel]').count()) === 1, 'the click did nothing'); await inMode(p, 'free'); must(apart(await pose(p), { x: 2.2, z: 0 }) < 0.12, `ended at ${JSON.stringify(await pose(p))}`)
  })
  test('free: records, turntable, pool, television and a poster: walk up, use, and be back where you were', async (p) => {
    await free(p)
    const each = [['records', [-0.4, 1.0, 0, -0.1], 'cabinet', async () => { await p.getByRole('button', { name: /^Annie/ }).click(); await status(p, 'unavailable') }], ['turntable', [-0.6, 1.0, 0, -0.2], 'deck', null],
      ['pool', [2.3, -2.4, 0, -0.2], 'pool', async () => { await btn(p, 'Shoot').click(); await p.getByText('Shot in play').waitFor() }], ['tv', [-1.2, -4.9, 2.9, -0.2], 'lounge', async () => { await btn(p, 'Power').click(); await p.getByText(/CH 01/).waitFor() }], ['poster-pinnacle', [3.7, -6.9, 0, -0.1], 'overview', async () => must((await p.getByRole('dialog', { name: /Pinnacle/ }).count()) === 1, 'no panel')]]
    for (const [id, at, view, use] of each) {
      await place(p, ...at); const home = await pose(p), [x, y] = await spot(p, id); await p.mouse.click(x, y); await inMode(p, 'focus'); must((await p.locator(`[data-thing=${id}][data-view=${view}]`).count()) === 1, `${id}: wrong thing`)
      if (use) await use(); await p.keyboard.press('Escape'); await inMode(p, 'free'); const back = await pose(p); must(apart(home, back) < 0.01 && Math.abs(home.yaw - back.yaw) < 0.01, `${id}: back at ${JSON.stringify(back)}, was ${JSON.stringify(home)}`)
    }
  })
  test('free: keyboard alone: come near, hear the label, Enter, step back; no trap, and sliders keep their keys', async (p) => {
    await free(p); await place(p, -2.08, -4.6, 3.0, -0.3); await p.waitForTimeout(300); const cue = p.locator('[data-cue]'); must(/Television/.test(await cue.getAttribute('aria-label') ?? ''), 'no label')
    await p.keyboard.press('Enter'); await inMode(p, 'focus'); await btn(p, 'Power').focus(); await p.keyboard.press('Enter'); await p.getByText(/CH 01/).waitFor(); must((await p.locator('[data-mode=focus]').count()) === 1, 'Enter on a button did something else')
    await p.keyboard.press('KeyS'); await inMode(p, 'free'); await btn(p, 'Pool table').click(); await inMode(p, 'focus'); const power = p.getByRole('slider', { name: /^Power/ }), v = +(await power.inputValue()); await power.focus(); await p.keyboard.press('ArrowDown'); await p.keyboard.press('KeyS')
    must(+(await power.inputValue()) === v - 1 && (await p.locator('[data-mode=focus]').count()) === 1, 'the slider lost its keys'); const seen = new Set(); for (let i = 0; i < 14; i++) { await p.keyboard.press('Tab'); seen.add(await p.evaluate(() => document.activeElement?.textContent ?? '')) } must(seen.size > 6 && seen.has('Back') && seen.has('Shoot'), `Tab reaches only ${[...seen]}`)
  })
  test('free: the buttons are quick travel; leaving steps back; skip works', async (p) => {
    await free(p); await btn(p, 'Television').click(); await btn(p, 'Skip walk').click(); await inMode(p, 'focus', 1500); const a = await pose(p); await btn(p, 'Back').click(); await inMode(p, 'free'); const b = await pose(p); must(apart(a, b) > 0.3 && apart(a, b) < 1.1 && b.eye > 1.5, JSON.stringify(b))
    await btn(p, 'Go to the records').click(); await inMode(p, 'focus', 20000); await btn(p, 'Turntable').click(); await p.waitForSelector('[data-view=deck]')
  })
  // ---- the record change with one's own hands
  const HANDS = /\/after-hours\/hands\//, change = (p) => p.evaluate(() => { const c = window.__afterHoursChange; return { active: c.active, kind: c.kind, time: c.time, duration: c.duration, eyes: !!c.eyes, left: !!c.now?.left, right: !!c.now?.right, down: c.needleDown } })
  const pick = (p, n) => p.getByRole('button', { name: n }).first().click(), reach = async (p, t) => { await p.waitForFunction((t) => window.__afterHoursChange.time >= t, t, { timeout: 30000, polling: 16 }) }
  const deck = async (p, q = '') => { await p.goto(lab + '?move=free&stats=1&view=deck' + q); await ready(p); await p.waitForFunction(() => window.__afterHoursChange?.ready, null, { timeout: 15000 }) }
  /** One record on the platter, all sleeves on the shelf, no hand, nothing under way: read from the scene itself. */
  const clean = async (p, id) => { await p.waitForFunction(() => !window.__afterHoursChange.active, null, { timeout: 2000 }); await p.waitForTimeout(80); const { goal, nodes } = await p.evaluate(() => { const t = window.__afterHoursTimeline.get(); return { goal: t.goal, nodes: window.__afterHoursNodes(Object.keys(t.frame.nodes)) } })
    must(goal === id, `${goal} instead of ${id}`); const up = Object.entries(nodes).filter(([n, v]) => n.startsWith('record_') && v.visible); must(up.length === 1 && up[0][0] === `record_${id}` && Math.hypot(...up[0][1].at) < 1e-3, `in sight: ${JSON.stringify(up)}`)
    const off = Object.entries(nodes).filter(([n, v]) => n.startsWith('sleeve_') && (Math.abs(v.at[1] - 1.212) > 0.002 || Math.abs(v.at[2] + 1.937) > 0.002)); must(!off.length, `not on the shelf: ${JSON.stringify(off)}`) }
  test('hands: a record chosen at the turntable: hands fetched there only, one change, clean at the end, no sound by itself', async (p) => {
    const urls = []; p.on('request', (r) => HANDS.test(r.url()) && urls.push(r.url())); await free(p); must(!urls.length, 'hands in the first view'); await place(p, -0.6, 1.0, 0, -0.2); await p.waitForTimeout(500); must(!urls.length, 'hands before the turntable')
    await btn(p, 'Go to the records').click(); await inMode(p, 'focus', 20000); await btn(p, 'Turntable').click(); await p.waitForSelector('[data-view=deck]'); await p.waitForFunction(() => window.__afterHoursChange.ready); await p.waitForTimeout(800); must(urls.length === 5, `${urls.length} hand files`)
    await pick(p, /^Annie/); await reach(p, 1.0); let c = await change(p); must(c.kind === 'change' && c.left && c.right && c.eyes, JSON.stringify(c)); await reach(p, 9); await p.waitForFunction(() => !window.__afterHoursChange.active, null, { timeout: 20000 }); await clean(p, 'annie'); must((await sounding(p)) === 0, 'sound without Play')
  })
  test('hands: their files are missing: the change is the same without them', async (p) => {
    await p.route(HANDS, (r) => r.abort()); await deck(p); await pick(p, /^Annie/); await reach(p, 1.0); const c = await change(p); must(c.kind === 'change' && !c.left && !c.right && c.eyes, JSON.stringify(c)); await btn(p, 'Skip change').click(); await clean(p, 'annie'); return 'the failed requests are deliberate'
  })
  test('hands: Escape, Back, scrolling away and the simple view in the middle: at rest at once, never a record in the air', async (p) => {
    for (const [id, name, at, leave, view] of [['annie', /^Annie/, 1.6, () => p.keyboard.press('Escape'), 'overview'], ['yesu', /^Yesu/, 4.2, () => btn(p, 'Back').click(), 'overview'], ['push-that', /^Push That/, 6.5, async () => { await p.mouse.move(500, 250); await wheel(p, Array(6).fill(100)) }, 'overview']]) {
      await deck(p); await pick(p, name); await reach(p, at); await leave(); await p.waitForSelector(`[data-view=${view}]`, { timeout: 3000 }); await clean(p, id); must(!(await btn(p, 'Skip change').isVisible()), 'Skip change is still offered')
    }
    await deck(p); await pick(p, /^Annie/); await reach(p, 4.2); await btn(p, 'Simple view').click(); await p.getByRole('heading', { name: 'Records', exact: true }).waitFor(); await btn(p, 'Open the 3D room').click(); await ready(p); await clean(p, 'annie')
  })
  test('hands: other records in the middle, quickly and slowly: one change at a time, the last one wins', async (p) => {
    await deck(p); await pick(p, /^Annie/); await reach(p, 4.2); await pick(p, /^Yesu/); await p.waitForFunction(() => window.__afterHoursChange.kind === 'change' && window.__afterHoursChange.time < 1, null, { timeout: 1000 }); await reach(p, 1.8)
    for (const n of [/^Annie/, /^Kilimanjaro/, /^Push That/, /^Yesu/, /^Seeking Pleasure/]) await pick(p, n); await reach(p, 3); await p.waitForFunction(() => !window.__afterHoursChange.active, null, { timeout: 25000 }); await clean(p, 'seeking-pleasure')
  })
  test('hands: the music starts only from Play, and only when the needle is down; the platter turns with it', async (p) => {
    await deck(p); await pick(p, /side B/); await reach(p, 2); must((await sounding(p)) === 0, 'sound without Play'); await btn(p, 'Play').click(); await reach(p, 4); must((await sounding(p)) === 0 && (await change(p)).kind === 'change', 'music during the change')
    const seen = await p.evaluate(() => new Promise((done) => { let last = null; const look = () => { const c = window.__afterHoursChange, on = window.__a.some((a) => !a.paused); if (on) return done({ down: c.needleDown || c.arm === null, last }); last = c.kind; requestAnimationFrame(look) }; look() })); must(seen.down && seen.last === 'needle', JSON.stringify(seen))
    await status(p, 'playing'); await p.waitForFunction(() => !window.__afterHoursChange.active && window.__afterHoursChange.arm === null); const [a, b] = [await p.evaluate(() => window.__afterHoursNodes(['tt_platter', 'tt_tonearm'])), await p.waitForTimeout(600).then(() => p.evaluate(() => window.__afterHoursNodes(['tt_platter', 'tt_tonearm'])))]
    must(Math.abs(a.tt_platter.yaw - b.tt_platter.yaw) > 0.2, 'the platter stands still'); must(b.tt_tonearm.yaw < -0.55, `needle at ${b.tt_tonearm.yaw}`)
    // pause and go on: no hand, but the needle first
    await btn(p, 'Pause').click(); await status(p, 'paused'); await p.waitForTimeout(500); await btn(p, 'Play').click(); await status(p, 'playing'); must((await sounding(p)) === 1, 'not going on')
    // another record while it plays: silence at once, the needle comes off first
    await pick(p, /^Annie/); must((await sounding(p)) === 0, 'the old record plays on'); await reach(p, 0.5); must((await p.evaluate(() => window.__afterHoursChange.arm.y)) < -0.5, 'the needle is not where it was'); await btn(p, 'Skip change').click(); await clean(p, 'annie')
  })
  test('hands: Play and then Skip, or Play and then away: needle down and music, nothing left over', async (p) => {
    for (const end of [() => btn(p, 'Skip change').click(), () => p.keyboard.press('Escape')]) { await deck(p); await pick(p, /side B/); await reach(p, 3); await btn(p, 'Play').click(); await end(); await status(p, 'playing'); await clean(p, 'test-loop-b'); must((await sounding(p)) === 1, 'not one sound') }
  })
  test('hands: at the records it is the same change, and the visitor is back at the records after it', async (p) => {
    await p.goto(lab + '?move=free&stats=1&view=cabinet'); await ready(p); await p.waitForFunction(() => window.__afterHoursChange?.ready, null, { timeout: 15000 }); const a = await p.evaluate(() => window.__afterHoursCamera()); await pick(p, /^Yesu/); await reach(p, 1.0); const c = await change(p); must(c.kind === 'change' && c.eyes, JSON.stringify(c))
    const m = await p.evaluate(() => window.__afterHoursCamera()); must(Math.hypot(m[0] - a[0], m[2] - a[2]) > 0.5, 'the eyes stayed'); await btn(p, 'Skip change').click(); await clean(p, 'yesu'); await soon('not back at the records', async () => { const z = await p.evaluate(() => window.__afterHoursCamera()); return Math.hypot(z[0] - a[0], z[1] - a[1], z[2] - a[2]) < 0.01 }); must((await p.locator('[data-view=cabinet]').count()) === 1, 'another view')
  })
  test('hands: leaving in the middle of a change leads back to exactly where somebody stood', async (p) => {
    await free(p); const home = await pose(p); await p.mouse.click(...(await spot(p, 'turntable'))); await inMode(p, 'focus', 20000); await p.waitForFunction(() => window.__afterHoursChange.ready); await pick(p, /^Annie/); await reach(p, 4.6); await p.keyboard.press('Escape'); await inMode(p, 'free', 20000)
    const now = await pose(p), cam = await p.evaluate(() => window.__afterHoursCamera()); must(apart(home, now) < 0.02 && Math.abs(home.yaw - now.yaw) < 0.01 && Math.abs(home.pitch - now.pitch) < 0.01 && Math.hypot(cam[0] - now.x, cam[2] - now.z) < 0.02, JSON.stringify({ home, now, cam }))
  })
  for (const [what, viewport] of [['on a phone', { width: 390, height: 844 }], ['on a phone held sideways', { width: 844, height: 390 }]]) test(`hands: ${what} the controls fold to one line, and focus, scroll and Mute survive it`, async (p) => {
    await deck(p); const list = p.getByRole('list', { name: 'Records' }), annie = p.getByRole('button', { name: /^Annie/ }), focused = () => p.evaluate(() => document.activeElement?.getAttribute('aria-label') ?? document.activeElement?.textContent), mute = p.getByRole('button', { name: /^(Mute|Unmute)$/ })
    await annie.focus(); await p.keyboard.press('Enter'); await reach(p, 0.7); must(!(await list.isVisible()) && !(await btn(p, 'Stoley on Spotify').count()), 'the list is still there'); must((await btn(p, 'Skip change').count()) === 1, 'not exactly one Skip change'); must((await focused()) === 'Skip change', `focus on ${await focused()}`)
    const top = await p.evaluate(() => Math.min(...[...document.querySelectorAll('[aria-label="Changing the record"] *')].map((e) => e.getBoundingClientRect().top))); must(top > viewport.height - 80, `the line begins at ${top}`); must((await p.getByRole('status').allTextContents()).some((t) => /Changing the record to Annie/.test(t)), 'nothing said')
    await mute.click(); must((await mute.textContent()) === 'Unmute', 'Mute does not work'); await btn(p, 'Skip change').focus(); await p.keyboard.press('Enter'); await clean(p, 'annie'); await list.waitFor(); must(/^Annie/.test(await focused()), `focus on ${await focused()} afterwards`); must((await mute.textContent()) === 'Unmute', 'Mute was forgotten'); must(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'sideways scroll')
  }, { viewport, hasTouch: true, isMobile: true, deviceScaleFactor: 2 })
  test('hands: less motion shows the end at once, fetches no hands, and Play works', async (p) => {
    const urls = []; p.on('request', (r) => HANDS.test(r.url()) && urls.push(r.url())); await deck(p); await pick(p, /side B/); await clean(p, 'test-loop-b'); await btn(p, 'Play').click(); await status(p, 'playing'); must(!urls.length && !(await change(p)).active, 'moved or fetched')
  }, { reducedMotion: 'reduce' })
  test('hands: without ?move=free nothing of it is there, and the record changes as before', async (p) => {
    const urls = []; p.on('request', (r) => HANDS.test(r.url()) && urls.push(r.url())); await p.goto(lab + '?stats=1&view=deck'); await ready(p); await pick(p, /^Annie/); await p.waitForFunction(() => window.__afterHoursTimeline.get().status === 'playing'); must(await p.evaluate(() => !window.__afterHoursChange), 'the first-person change is there'); const d = await p.evaluate(() => window.__afterHoursTimeline.duration); must(d < 4.01, `${d} s`); await p.waitForFunction(() => window.__afterHoursTimeline.get().status === 'idle'); must(!urls.length, 'hands fetched')
  })
  // ---- pictures of the sleeves: every moment frozen and saved under .review/. SLEEVES_TO names the folder, SLEEVES_AT keeps only these times, SLEEVES_BARE leaves the cloth away
  const every = (from, to, by) => Array.from({ length: Math.round((to - from) / by) + 1 }, (_, i) => +(from + i * by).toFixed(3)), to = process.env.SLEEVES_TO ?? '.review/frames', asked = process.env.SLEEVES_AT?.split(',').map(Number)
  const whole = [...new Set([...every(0, 9.8, 0.2), ...every(2.3, 2.6, 0.05), ...every(3.5, 4.2, 0.05), ...every(5.6, 7.4, 0.1)])].sort((a, b) => a - b), shelf = [...every(1.8, 3.0, 0.1), ...every(8.4, 9.8, 0.2)]
  const table = async (p) => { if (process.env.SLEEVES_BARE) await p.route('**/hands/sleeve.bin', (r) => r.abort()); await deck(p); await p.waitForTimeout(1500) }
  const freeze = async (p, folder, times) => {
    mkdirSync(folder, { recursive: true }); await p.addStyleTag({ content: 'body *{visibility:hidden!important} canvas{visibility:visible!important}' }); let held = 0
    for (const t of asked ?? times) {
      const c = await p.evaluate((t) => { const c = window.__afterHoursChange; if (!c.active || t > c.duration) return null; c.seek(t); return { left: !!c.now.left, right: !!c.now.right } }, t); if (!c) continue
      await p.waitForTimeout(held++ ? 60 : 1200); await p.evaluate(() => new Promise((f) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(f))))); await p.screenshot({ path: `${folder}/${t.toFixed(2).padStart(5, '0')}.png` })
    }
    must(held > 0, 'nothing was saved'); return `${held} pictures in ${folder}`
  }
  for (const [device, ctx] of [['desktop', { viewport: { width: 1440, height: 900 } }], ['phone', { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 }]]) {
    for (const [name, times] of [['Push That', whole], ['Kilimanjaro', shelf], ['Yesu', shelf]]) test(`sleeves: frames, ${device}, ${name}`, async (p) => {
      await table(p); await pick(p, new RegExp('^' + name)); await p.waitForFunction(() => window.__afterHoursChange.active); return freeze(p, `${to}/${device}-${name.toLowerCase().replace(' ', '-')}`, times)
    }, ctx)
    test(`sleeves: frames, ${device}, tonearm`, async (p) => {
      await table(p); await pick(p, /side B/); await btn(p, 'Skip change').click(); await clean(p, 'test-loop-b'); await btn(p, 'Play').click(); await p.waitForFunction(() => window.__afterHoursChange.kind === 'needle'); const on = await freeze(p, `${to}/${device}-tonearm-on`, every(0, 2, 0.1))
      await p.evaluate(() => window.__afterHoursChange.resume()); await p.waitForFunction(() => window.__a.some((a) => !a.paused) && !window.__afterHoursChange.active, null, { timeout: 15000 }); await p.evaluate(() => { document.querySelectorAll('style').forEach((e) => e.textContent.startsWith('body *{') && e.remove()) })
      await pick(p, /^Push That/); await p.waitForFunction(() => window.__afterHoursChange.kind === 'change'); return on + ', ' + (await freeze(p, `${to}/${device}-tonearm-off`, every(0, 2.2, 0.1)))
    }, ctx)
  }
  test('free: scrolling back a little settles again, further lets go, and the momentum walks nobody', async (p) => {
    await free(p); await place(p, 1.3, -7.0, 0, -0.05); const home = await pose(p), [x, y] = await spot(p, 'poster-london'); await p.mouse.click(x, y); await inMode(p, 'focus'); await p.waitForTimeout(400); const at = await pose(p)
    await wheel(p, [100]); await soon('did not follow', async () => apart(at, await pose(p)) > 0.03, 4000); await soon('did not settle', async () => apart(at, await pose(p)) < 0.01); must((await p.locator('[data-mode=focus]').count()) === 1, 'let go too early')
    await flick(p, x, y); await inMode(p, 'free'); await p.waitForTimeout(300); must(apart(home, await pose(p)) < 0.02, `flick ended at ${JSON.stringify(await pose(p))}`)
    await p.waitForTimeout(1600); await wheel(p, Array(12).fill(-100), 60); await soon('scrolling did not walk', async () => (await pose(p)).z < home.z - 0.5); const near = await pose(p); must(near.z < home.z - 0.5 && (await p.locator('[data-mode=free]').count()) === 1, 'scrolling did not walk, or grabbed the poster')
    must(await p.evaluate(() => scrollY === 0 && (visualViewport?.scale ?? 1) === 1), 'the page moved')
  })
  test('free: the mouse alone moves nothing, in the room or while using something; cursors say what a press would do', async (p) => {
    await free(p); await place(p, 1.4, -6.6, 0, -0.1); const still = async (what) => { const a = await p.evaluate(() => { const q = window.__afterHoursFree.pose(); return [q.x, q.z, q.eye, q.yaw, q.pitch, q.fov] }); for (const [x, y] of [[20, 20], [980, 300], [500, 620], [15, 600], [500, 320]]) await p.mouse.move(x, y, { steps: 6 }); await p.waitForTimeout(400); must(JSON.stringify(a) === JSON.stringify(await p.evaluate(() => { const q = window.__afterHoursFree.pose(); return [q.x, q.z, q.eye, q.yaw, q.pitch, q.fov] })), what) }
    await still('the mouse moved the view'); const cursor = () => p.evaluate(() => document.querySelector('canvas[data-engine]').style.cursor)
    const [x, y] = await spot(p, 'poster-london'); await p.mouse.move(x, y); await soon('no pointer over a poster', async () => (await cursor()) === 'pointer'); await p.mouse.move(500, 60); await soon('no grab over the wall', async () => (await cursor()) === 'grab')
    await p.mouse.move(x, y); await p.mouse.down(); await p.mouse.move(x + 14, y + 3, { steps: 3 }); await soon('not grabbing', async () => (await cursor()) === 'grabbing'); await p.mouse.up(); await p.waitForTimeout(400); must((await p.locator('[data-mode=free]').count()) === 1, 'a small drag counted as a click')
    await p.mouse.click(...(await spot(p, 'poster-london'))); await inMode(p, 'focus'); await p.waitForTimeout(500); await still('the mouse moved the view of a poster')
  })
  test('free: poster panel: beside the poster, scrolls itself, and every way out is the same', async (p) => {
    const urls = []; p.on('request', (r) => urls.push(r.url())); await free(p); must(!urls.some((u) => u.includes('/after-hours/posters/')), 'panel pictures loaded before anybody asked'); const panel = p.getByRole('dialog')
    await place(p, 3.7, -6.9, 0, -0.1); const home = await pose(p), open = async () => { await p.mouse.click(...(await spot(p, 'poster-pinnacle'))); await inMode(p, 'focus'); await panel.waitFor() }
    const gone = async (how) => { await inMode(p, 'free'); must((await panel.count()) === 0 && apart(home, await pose(p)) < 0.02, `${how}: ${JSON.stringify(await pose(p))}`) }
    await open(); const box = await panel.boundingBox(), mid = await spot(p, 'poster-pinnacle'); must(mid[0] < box.x && Math.abs(mid[0] - box.x / 2) < 40, `poster at ${mid}, panel from ${box.x}`); must((await btn(p, 'Shoot').count()) === 0 && (await btn(p, 'Pool table').count()) === 0, 'other controls in the way')
    const at = await pose(p); await p.mouse.move(box.x + 120, box.y + box.height - 60); await wheel(p, Array(8).fill(90)); must(await panel.evaluate((d) => [...d.querySelectorAll('div')].some((x) => x.scrollTop > 20)), 'the panel did not scroll'); must(apart(at, await pose(p)) < 0.001 && (await panel.count()) === 1, 'the room moved instead')
    await p.keyboard.press('KeyW'); await p.keyboard.press('ArrowDown'); must((await panel.count()) === 1, 'a key in the panel walked away'); await p.keyboard.press('Escape'); await gone('Escape')
    await open(); await p.getByRole('button', { name: /^Close/ }).click(); await gone('the cross'); await open(); await btn(p, 'Back').click(); await gone('Back'); await open(); await flick(p, mid[0], mid[1]); await gone('scrolling out')
  }, { viewport: { width: 1280, height: 720 } })
  test('free: poster panel on a phone: the poster stays in sight above the sheet', async (p) => {
    await free(p); await place(p, 1.2, -7.0, 0.1, -0.2); await p.touchscreen.tap(...(await spot(p, 'poster-london'))); const panel = p.getByRole('dialog'); await panel.waitFor({ timeout: 15000 }); await p.waitForTimeout(600); const box = await panel.boundingBox(), y = (await spot(p, 'poster-london'))[1]
    must(box.y > 844 * 0.43 && y > 80 && y < box.y - 60, `poster at ${y}, sheet from ${box.y}`); must(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'sideways scroll'); await p.getByRole('button', { name: /^Close/ }).tap(); await inMode(p, 'free')
  }, { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 })
  test('simple view: the posters in words and pictures, loaded one at a time', async (p) => {
    const urls = []; p.on('request', (r) => urls.push(r.url())); await p.goto(lab + '?simple=1'); await p.getByRole('heading', { name: 'Posters' }).scrollIntoViewIfNeeded(); must(!urls.some((u) => u.includes('/after-hours/posters/')), 'pictures loaded early')
    const row = p.getByRole('button', { name: /Gunnersbury Park/ }); await row.click(); must((await row.getAttribute('aria-expanded')) === 'true', 'not open'); await p.waitForTimeout(500); must(urls.some((u) => u.includes('poster-london')) && !urls.some((u) => u.includes('poster-sound')), 'wrong pictures')
  })
  test('free: over a panel, list or slider the wheel leaves the room alone', async (p) => {
    await free(p, '&view=pool'); await inMode(p, 'focus'); const at = await pose(p)
    for (const l of [p.getByRole('slider', { name: /^Power/ }), p.getByText('Tap the table to aim')]) { await l.hover(); await wheel(p, Array(8).fill(100)); await p.waitForTimeout(150) } must(apart(at, await pose(p)) < 0.001 && (await p.locator('[data-mode=focus]').count()) === 1, 'the room moved')
    await btn(p, 'Go to the records').click(); await p.waitForSelector('[data-view=cabinet]', { timeout: 20000 }); const b = await pose(p); await p.getByRole('button', { name: /^Annie/ }).hover(); await wheel(p, Array(8).fill(100)); must(apart(b, await pose(p)) < 0.001 && (await p.locator('[data-mode=focus]').count()) === 1, 'the list moved the room')
  })
  test('free: touch: drag looks, a tap on the floor walks nowhere, a tap uses, a pinch lets go', async (p) => {
    await free(p); const cdp = await p.context().newCDPSession(p), touch = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y], id) => ({ x: Math.round(x), y: Math.round(y), id })) })
    const a = await pose(p); await touch('touchStart', [[200, 300]]); for (let i = 1; i < 9; i++) await touch('touchMove', [[200 - i * 12, 300]]); await touch('touchEnd', []); await p.waitForTimeout(400); must((await pose(p)).yaw > a.yaw + 0.05, 'dragging left did not turn left')
    await place(p, 2.3, 1.5, 0, -0.4); const floor = await spot(p, [2.3, 0.1]); await p.touchscreen.tap(...floor); await p.waitForTimeout(900); must(Math.abs((await pose(p)).z - 1.5) < 0.01, 'the tap walked')
    await p.mouse.click(...floor); await soon('a mouse on the same spot does not walk, so the tap proves nothing', async () => (await pose(p)).z < 0.4)
    await place(p, 3.7, -6.9, 0, -0.2); await p.touchscreen.tap(...(await spot(p, 'poster-pinnacle'))); await inMode(p, 'focus'); await p.waitForTimeout(300)
    await touch('touchStart', [[80, 210], [310, 210]]); for (let i = 1; i <= 10; i++) { await touch('touchMove', [[80 + i * 10, 210], [310 - i * 10, 210]]); await p.waitForTimeout(16) } await touch('touchEnd', []); await inMode(p, 'free'); must(await p.evaluate(() => (visualViewport?.scale ?? 1) === 1), 'the page zoomed')
  }, { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 })
  test('free: reduced motion: cuts, and a direct step out', async (p) => {
    await free(p); const modes = () => p.evaluate(() => window.__modes); await p.evaluate(() => { const w = window.__afterHoursFree; window.__modes = []; w.subscribe(() => window.__modes.push(w.get().mode)) }); await btn(p, 'Pool table').click(); await inMode(p, 'focus'); await p.mouse.move(500, 250); const at = await pose(p); await wheel(p, [100]); await p.waitForTimeout(150); must(apart(at, await pose(p)) < 0.001, 'eased with reduced motion'); await wheel(p, [100, 100, 100]); await inMode(p, 'free'); must(!(await modes()).some((m) => m === 'travel' || m === 'settle'), `walked instead of cutting: ${await modes()}`)
    await place(p, 2.3, 1.5, 0, -0.7); await p.mouse.click(...(await spot(p, [2.2, 0]))); await p.waitForTimeout(150); must(apart(await pose(p), { x: 2.2, z: 0 }) < 0.12, 'did not cut')
  }, { reducedMotion: 'reduce' })
  test('free: the back room loads before it can be seen; without the switch nothing is different', async (p) => {
    let arrive; const held = new Promise((f) => { arrive = f }), urls = []; p.on('request', (r) => urls.push(r.url())); await p.route('**/zones/lounge/model.glb', async (r) => { await held; await r.continue() })
    await p.goto(lab + '?move=free&stay&stats=1'); await ready(p); await btn(p, 'Television').click(); await p.getByText('Opening the back room').waitFor({ timeout: 15000 }); await p.waitForTimeout(4000); const at = await pose(p); must(at.z > -1.9, `went in: ${at.z}`)
    arrive(); await inMode(p, 'focus', 25000); must((await pose(p)).z < -4, 'did not go on')
    await p.goto(lab + '?stats=1'); await ready(p); must(await p.evaluate(() => !window.__afterHoursFree && !document.querySelector('[data-cue]') && !document.querySelector('[data-mode]')), 'free walking without the switch')
  })
}
// four rooms at a time: more and Chrome starts to drop graphics contexts
const rooms = loadavg()[0] > 40 ? 2 : 4
await Promise.all(Array.from({ length: rooms }, async () => { for (let j; (j = jobs.shift()); ) await j() }))
await Promise.all([b.close(), noGl.close()])
for (const [ok, n, note, errs, ms] of results) console.log(ok ? 'PASS' : 'FAIL', n, `(${(ms / 1000).toFixed(1)}s)`, note, errs.length ? '\n     console: ' + [...new Set(errs)].join(' | ').slice(0, 400) : '')
process.exit(results.every((r) => r[0]) ? 0 : 1)

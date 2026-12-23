// Required smoke scenarios, run in contexts of their own. usage: node smoke.mjs <url or port> [part of a test's name]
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

{
  test('homepage opens with 13 covers, does not load 3D files', async (p) => {
    const urls = []; p.on('request', (r) => urls.push(r.url()))
    await p.goto(base, { waitUntil: 'load' }); await p.waitForSelector('#releases')
    const n = await p.locator('#releases img').count(); must(n === 13, `${n} covers`)
    must(!urls.some((u) => /after-hours|\.glb|\.hdr/.test(u)), 'homepage requested lab files')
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
}
// four rooms at a time: more and Chrome starts to drop graphics contexts
await Promise.all(Array.from({ length: 4 }, async () => { for (let j; (j = jobs.shift()); ) await j() }))
await Promise.all([b.close(), noGl.close()])
for (const [ok, n, note, errs, ms] of results) console.log(ok ? 'PASS' : 'FAIL', n, `(${(ms / 1000).toFixed(1)}s)`, note, errs.length ? '\n     console: ' + [...new Set(errs)].join(' | ').slice(0, 400) : '')
process.exit(results.every((r) => r[0]) ? 0 : 1)

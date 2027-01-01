// Production browser proof. Pass the local origin and a fresh capture folder.
// The two provider APIs below are silent event sources. No streams, live
// sign-ins, form submissions or requests outside this build.
import { chromium } from 'playwright-core'
import { mkdirSync, writeFileSync } from 'node:fs'
import assert from 'node:assert/strict'

const [base, out, size] = process.argv.slice(2)
assert.ok(!size || ['desktop', 'phone'].includes(size))
assert.ok(out && ['localhost', '127.0.0.1'].includes(new URL(base).hostname))
mkdirSync(out, { recursive: true })
const spotify = `window.onSpotifyIframeApiReady({createController(el, opts, done) {
  const events = {}
  done({
    addListener(name, cb) { events[name] = cb },
    play() {
      window.record = true
      window.needles = [...window.needles ?? [], window.__studioChange?.needleDown]
      events.playback_update({ data: { position: 3000, duration: 180000, isPaused: false } })
    },
    destroy() { window.record = false }
  })
  events.ready()
}})`
const cloud = `window.SC = {
  Widget: Object.assign(() => {
    let progress
    return {
      bind(event, fn) { if (event === 'progress') progress = fn; if (event === 'ready') fn() },
      play() { progress({ relativePosition: .2 }) }
    }
  }, { Events: { READY: 'ready', PLAY_PROGRESS: 'progress', PAUSE: 'pause', FINISH: 'finish' } })
}`

async function visit(browser, width, height) {
  const phone = width < 900
  const id = phone ? 'phone' : 'desktop'
  const page = await browser.newPage({ viewport: { width, height }, hasTouch: phone })
  page.setDefaultTimeout(20000)
  const errors = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', message => {
    if (/GL_INVALID_(VALUE|OPERATION)/.test(message.text())) errors.push(message.text())
  })
  await page.addInitScript(() => {
    performance.setResourceTimingBufferSize(1000)
    const webgl = WebGL2RenderingContext.prototype
    const source = webgl.shaderSource
    webgl.shaderSource = function (shader, code) {
      if (code.includes('return CustomToneMapping( color );') && code.includes('vec3( 2.40 )')) window.studioTone = true
      if (code.includes('rimStrength * spill')) window.studioRim = true
      return source.call(this, shader, code)
    }
    window.contexts = []
    const C = window.AudioContext
    window.AudioContext = class extends C {
      constructor(...args) { super(...args); window.contexts.push(this) }
    }
    if (location.search.includes('flat')) {
      const get = HTMLCanvasElement.prototype.getContext
      HTMLCanvasElement.prototype.getContext = function (type, ...args) {
        return type.startsWith('webgl') ? null : get.call(this, type, ...args)
      }
    }
  })
  await page.route('**/*', route => {
    const url = new URL(route.request().url())
    if (url.origin === base) return route.continue()
    if (url.hostname === 'open.spotify.com') return route.fulfill({ contentType: 'application/javascript', body: spotify })
    if (url.hostname === 'w.soundcloud.com') return url.pathname.endsWith('.js')
      ? route.fulfill({ contentType: 'application/javascript', body: cloud })
      : route.fulfill({ contentType: 'text/html', body: '<p>Silent provider check</p>' })
    return route.abort()
  })
  // The panels follow a scroll in the next frame: a click before that would
  // look for them where they were and scroll the page itself.
  const go = name => page.evaluate(async name => {
    document.getElementById(name).scrollIntoView({ behavior: 'instant' })
    for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame)
  }, name)
  const scroll = n => page.evaluate(n => scrollTo(0, innerHeight * n), n)
  const shot = async name => {
    await page.waitForTimeout(400)
    await page.screenshot({ path: out + '/' + id + '-' + name + '.jpg', quality: 94 })
  }
  const sizes = {}
  const sample = async name => {
    await page.waitForTimeout(350)
    const rows = await page.evaluate(() => {
      const rows = performance.getEntriesByType('resource').map(e => [e.name.replace(location.origin, ''), e.encodedBodySize])
      performance.clearResourceTimings()
      return rows
    })
    sizes[name] = { bytes: rows.reduce((sum, [, n]) => sum + n, 0), rows }
    console.log(id, name, sizes[name].bytes)
    return rows
  }
  const play = page.locator('#make button').filter({ hasText: 'Play' }).first()
  const record = page.locator('.catalog .act')
  const quiet = () => page.waitForFunction(() => !window.record && window.contexts.every(c => c.state !== 'running'))
  const beat = () => page.waitForFunction(() => !window.record && window.contexts.some(c => c.state === 'running'))
  const sounding = () => page.waitForFunction(() => window.record && window.contexts.every(c => c.state !== 'running'))
  const response = await page.goto(base + '/studio/lab?stats=1&scroll=free', { waitUntil: 'networkidle' })
  assert.equal((await response.text()).match(/data-pad="/g)?.length, 64, 'all pads in initial HTML')
  assert.equal(await page.locator('#make [data-pad]').count(), 64)
  assert.match(await page.locator('meta[name=robots]').getAttribute('content'), /noindex/)
  await shot('stage')
  // The room loads by itself, but only after the clip.
  await page.waitForSelector('.studio-film[data-ready=true]')
  const first = await sample('stage'), nth = part => first.findIndex(([url]) => url.includes(part))
  assert.ok(nth('.glb') > nth('/open/name-') || nth('/open/name-') < 0)
  assert.equal(await page.locator('.tuning').count(), 0)
  await page.keyboard.press('Tab')
  assert.equal(await page.evaluate(() => document.activeElement.className), 'skip')
  await shot('keyboard')
  await page.evaluate(() => document.activeElement.blur())
  await scroll(.6)
  await shot('pull')
  await scroll(1.13)
  await page.waitForSelector('[data-ready=true]')
  await shot('crt')
  assert.ok(await page.evaluate(() => window.studioTone && window.studioRim), 'custom AgX and CRT rim shaders')
  await scroll(1.17)
  await shot('seat')
  await page.locator('nav a[href="#music"]').click()
  await page.waitForFunction(() => !!window.__studioChange?.data)
  await shot('listen')
  const listen = await sample('listen')
  assert.ok(!listen.some(([url]) => /-day\./.test(url)))
  assert.equal(await page.locator('canvas').count(), 1)
  // The middle physical sleeve, then both ways to leave its animation.
  if (phone) await page.touchscreen.tap(214, 105)
  else await page.mouse.click(527, 202)
  await page.waitForFunction(() => window.__studioChange?.kind === 'change')
  assert.equal(await page.evaluate(() => window.contexts.length), 0)
  // A record that is chosen plays by itself, once it lies there and the needle is down.
  assert.equal(await page.locator('.player').count(), 1)
  for (const [time, name] of [[.83, 'grab'], [2.7, 'out'], [3.7, 'carry'], [5.9, 'lay']]) {
    await page.evaluate(time => window.__studioChange.seek(time), time)
    await shot(name)
  }
  assert.ok(!await page.evaluate(() => window.record))
  await page.evaluate(() => { const c = window.__studioChange; c.seek(c.duration - .05); c.resume() })
  await page.waitForFunction(() => window.__studioChange?.kind === 'needle')
  await page.evaluate(() => window.__studioChange.seek(1.25))
  await shot('needle')
  await page.getByText('Skip change').click()
  await sounding()
  await shot('playing')
  assert.deepEqual(await page.evaluate(() => window.needles), [true], 'music before the needle')
  // Stop: his hand lifts the needle, and only then the music ends.
  await record.click()
  assert.deepEqual(await page.evaluate(() => [window.__studioChange.kind, window.record]), ['lift', true])
  await page.evaluate(() => window.__studioChange.seek(.4))
  await shot('stop')
  assert.ok(await page.evaluate(() => window.record))
  await page.evaluate(() => window.__studioChange.resume())
  await quiet()
  await page.waitForFunction(() => !window.__studioChange.active && !window.__studioChange.arm)
  await record.click()
  await page.waitForFunction(() => window.__studioChange.active)
  await page.keyboard.press('Escape')
  await sounding()
  assert.ok(Math.abs(await page.locator('#music').evaluate(el => el.getBoundingClientRect().top)) < 1,
    'focus and player reflow must leave the deck camera on its mark')
  // The piano takes over from the record, and chords come from its panel.
  await go('keys')
  await shot('keys')
  const chord = page.getByRole('button', { name: 'Am9' })
  await chord.focus()
  await page.keyboard.down('Enter')
  await beat()
  await shot('chord')
  await page.keyboard.up('Enter')
  // He plays until someone else wants to.
  await page.getByRole('button', { name: 'Watch him play' }).click()
  await beat()
  await page.waitForTimeout(2500)
  await shot('piece')
  await page.getByRole('button', { name: 'Let me try' }).click()
  await page.getByRole('button', { name: 'Watch him play' }).waitFor()
  // The letters play, with his fingers, and shift by an octave.
  if (!phone) {
    await page.locator('#keys h2').click()
    for (const k of ['a', 'd', 'g']) await page.keyboard.down(k)
    await beat()
    assert.equal(await page.locator('.letters [data-down]').count(), 3)
    await shot('typed')
    for (const k of ['a', 'd', 'g']) await page.keyboard.up(k)
    assert.equal(await page.locator('.letters [data-down]').count(), 0)
    await page.keyboard.press('x')
    await page.keyboard.press('x')
    assert.ok(await page.getByRole('button', { name: 'One octave up' }).isDisabled())
    await page.keyboard.press('z')
    await page.waitForTimeout(700)
  }
  // A real key in the room, by mouse or finger.
  await page.keyboard.press('Escape')
  await quiet()
  const key = phone ? [200, 280] : [760, 470]
  await page.mouse.move(...key)
  await page.waitForTimeout(500)
  await page.mouse.down()
  await beat()
  await shot('key')
  await page.mouse.up()
  await page.keyboard.press('Escape')
  await quiet()
  await go('make')
  await shot('make')
  await sample('make')
  const kick = page.locator('#make [data-pad="0"]')
  const tapPad = () => phone ? page.touchscreen.tap(115, 153) : page.mouse.click(269, 404)
  assert.equal(await kick.getAttribute('aria-pressed'), 'true')
  await tapPad()
  await page.waitForSelector('#make [data-pad="0"][aria-pressed=false]')
  await tapPad()
  await page.waitForSelector('#make [data-pad="0"][aria-pressed=true]')
  // Hold the tempo knob through a scroll that would normally move the camera
  // away from Make. Stay below the incoming phone catalog and clear of LEDs.
  const clip = phone ? { x: 3, y: 200, width: 16, height: 40 } : { x: 12, y: 240, width: 165, height: 78 }
  const face = name => page.screenshot({ clip, path: out + '/' + id + '-drag-' + name + '.png' })
  await page.waitForTimeout(2800) // His hand stays a moment, then goes home.
  // The graphics chip may round one pixel differently. The largest step
  // between two pictures, of 255.
  const apart = (...pair) => page.evaluate(async pair => {
    const [a, b] = await Promise.all(pair.map(async data => {
      const image = await createImageBitmap(await (await fetch('data:image/png;base64,' + data)).blob())
      const c = new OffscreenCanvas(image.width, image.height).getContext('2d')
      c.drawImage(image, 0, 0)
      return c.getImageData(0, 0, image.width, image.height).data
    }))
    return a.reduce((most, n, i) => Math.max(most, Math.abs(n - b[i])), 0)
  }, pair.map(p => p.toString('base64')))
  const before = await face('before')
  const [x, y] = phone ? [220, 232] : [425, 522]
  const tempo = page.locator('input[aria-label="Tempo"]')
  await page.mouse.move(x, y)
  await page.mouse.down()
  await page.evaluate(() => scrollBy(0, -innerHeight * .23))
  await page.waitForTimeout(200)
  await page.mouse.move(x, y - 25)
  await page.waitForFunction(() => document.querySelector('input[aria-label="Tempo"]').value === '148')
  assert.equal(await page.evaluate(({ x, y }) => document.elementFromPoint(x, y).tagName, clip), 'CANVAS')
  assert.ok(await apart(before, await face('held')) < 3, 'camera moved during a knob drag')
  await page.mouse.move(x, y)
  await page.mouse.up()
  await page.waitForTimeout(200)
  assert.equal(await tempo.inputValue(), '128')
  assert.ok(await apart(before, await face('released')) > 8, 'camera stayed locked after release')
  await go('make')
  await play.click()
  await beat()
  await shot('groove')
  await page.keyboard.press('Space')
  await quiet()
  await page.getByRole('button', { name: 'Watch him build a beat' }).click()
  await page.waitForSelector('#make [data-pad="0"][aria-pressed=false]')
  await page.waitForSelector('#make [data-pad="0"][aria-pressed=true]')
  await shot('build')
  await page.getByRole('button', { name: 'Let me try' }).click()
  await page.getByRole('button', { name: 'Watch him build a beat' }).waitFor()
  if (await play.getAttribute('aria-pressed') === 'true') await play.click()
  await quiet()
  // Out into the room: a thing brings its card, Escape leads back.
  await go('look')
  await page.waitForSelector('.look[data-on=true]')
  await page.waitForTimeout(700)
  await shot('look')
  const mark = page.locator('[data-spot=notebook]')
  const hangs = () => mark.evaluate(el => el.style.transform)
  await mark.click()
  await page.waitForTimeout(1500)
  await shot('notebook')
  assert.equal(await page.getByRole('link', { name: 'Write to him' }).getAttribute('href'), '#book')
  await page.keyboard.press('Escape')
  await page.waitForSelector('.look[data-visit=false]')
  await page.waitForTimeout(1500)
  if (!phone) {
    const was = await hangs()
    await page.mouse.move(640, 660)
    await page.waitForTimeout(300)
    assert.equal(await hangs(), was, 'the view follows a mouse that only passes')
    await page.mouse.down()
    await page.mouse.move(560, 660, { steps: 6 })
    await page.mouse.up()
    await page.waitForTimeout(500)
    assert.notEqual(await hangs(), was, 'dragging does not turn the view')
  }
  // Clips as sharp as the originals: at least 1080 across, in the page and in a night's window.
  const sharp = (where, name) => page.waitForFunction(([where, name]) => {
    const v = document.querySelector(where + ' video')
    return v?.currentSrc.includes('/studio/shows/' + name) && v.videoWidth >= 1080 && !v.paused && v.currentTime > 0
  }, [where, name])
  await go('shows')
  await page.locator('.tour .loop').scrollIntoViewIfNeeded()
  await sharp('.tour', 'brooklyn')
  await go('shows')
  await shot('road')
  await page.locator('.stops button', { hasText: 'Echostage' }).click()
  await page.locator('.tour .loop').scrollIntoViewIfNeeded()
  await sharp('.tour', 'echostage')
  await page.getByRole('button', { name: 'The Pinnacle', exact: true }).click()
  await page.waitForSelector('dialog[open]')
  await page.locator('dialog .loop').first().scrollIntoViewIfNeeded()
  await sharp('dialog', 'pinnacle-full')
  await page.keyboard.press('Escape')
  await page.waitForSelector('dialog[open]', { state: 'detached' })
  await go('press')
  await shot('press')
  await go('book')
  await shot('book')
  await sample('road')
  writeFileSync(out + '/' + id + '-bytes.json', JSON.stringify(sizes, null, 2))
  await scroll(1.17)
  // Night only: no switch, and none of the day files are fetched.
  assert.equal(await page.locator('.light').count(), 0)
  assert.ok(!(await page.evaluate(() => performance.getEntriesByType('resource').map(r => r.name))).some(u => /\/studio\/.*day/.test(u)))
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await go('music')
  await page.getByRole('button', { name: /Annie/ }).click()
  await sounding()
  await shot('reduced')
  assert.equal(await page.evaluate(() => window.__studioChange.active), false)
  await go('make')
  await play.click()
  await go('music')
  await record.click()
  await sounding()
  await page.keyboard.press('Escape')
  await quiet()
  await page.getByRole('button', { name: /Two Times/ }).click()
  await page.waitForSelector('iframe[title*="SoundCloud"]')
  await go('make')
  await play.click()
  await beat()
  assert.equal(await page.locator('iframe').count(), 0)
  await page.goto(base + '/studio/lab?flat=1#music', { waitUntil: 'networkidle' })
  await shot('no-webgl')
  assert.equal(await page.locator('canvas').count(), 0)
  await go('make')
  await shot('flat')
  await play.click()
  await beat()
  await page.evaluate(() => dispatchEvent(new PageTransitionEvent('pagehide')))
  await quiet()
  if (phone) await swipes(page)
  else await pushes(page)
  assert.deepEqual(errors, [])
  await page.close()
}
// One swipe, one scene. A record tapped right after a swipe must start its
// change, and a swipe during the change must not end it.
async function swipes(page) {
  const touch = await page.context().newCDPSession(page)
  const swipe = async (way = 1) => {
    const send = (type, y) => touch.send('Input.dispatchTouchEvent', { type, touchPoints: y ? [{ x: 195, y }] : [] })
    await send('touchStart', 400)
    for (let i = 1; i < 7; i++) await send('touchMove', 400 - way * i * 20)
    await send('touchEnd')
    await page.waitForTimeout(2050)
  }
  const at = async query => assert.ok(Math.abs(await page.locator(query).first().evaluate(el => el.getBoundingClientRect().top)) < 2, 'not at ' + query)
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.goto(base + '/studio/lab?stats=1', { waitUntil: 'networkidle' })
  await swipe()
  await at('.stop')
  await page.waitForSelector('[data-ready=true]')
  for (const query of ['#music', '#keys', '#make', '#look', '.road']) { await swipe(); await at(query) }
  // A finger that goes sideways looks round and stays in the room.
  await swipe(-1)
  await at('#look')
  const hangs = () => page.locator('[data-spot=tv]').evaluate(el => el.style.transform)
  const was = await hangs()
  const finger = (type, x) => touch.send('Input.dispatchTouchEvent', { type, touchPoints: x ? [{ x, y: 520 }] : [] })
  await finger('touchStart', 120)
  for (let x = 130; x < 260; x += 10) await finger('touchMove', x)
  await finger('touchEnd')
  await page.waitForTimeout(500)
  assert.notEqual(await hangs(), was, 'a finger does not turn the view')
  await at('#look')
  for (const query of ['#make', '#keys', '#music']) { await swipe(-1); await at(query) }
  await page.getByRole('button', { name: /Annie/ }).tap()
  await page.waitForFunction(() => window.__studioChange?.kind === 'change' && window.__studioChange.active)
  await swipe()
  await at('#music')
  assert.ok(await page.evaluate(() => window.__studioChange.active), 'a swipe ended the record change')
}
// The same with a wheel, whose push runs on for a while, and with the keys.
// Shows and what follows scroll freely.
async function pushes(page) {
  const top = query => page.locator(query).first().evaluate(el => el.getBoundingClientRect().top)
  const at = async query => assert.ok(Math.abs(await top(query)) < 2, 'not at ' + query)
  const push = async (way = 1) => {
    for (let n = 120; n > 2; n *= .93) { await page.mouse.wheel(0, way * n); await page.waitForTimeout(16) }
    await page.waitForTimeout(1300)
  }
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.goto(base + '/studio/lab?stats=1', { waitUntil: 'networkidle' })
  await page.waitForSelector('[data-ready=true]')
  await page.mouse.move(700, 450)
  for (const query of ['.stop', '#music', '#keys', '#make', '#look', '.road']) { await push(); await at(query) }
  for (const far of [130, 260, 390]) {
    await page.mouse.wheel(0, 130)
    await page.waitForTimeout(700)
    assert.ok(Math.abs(await top('.road') + far) < 2, 'Shows does not scroll freely')
  }
  // A push back up through Shows ends at its top. The next one leads back.
  await push(-1)
  await at('.road')
  for (const query of ['#look', '#make']) { await push(-1); await at(query) }
  for (const [key, query] of [['ArrowUp', '#keys'], ['PageDown', '#make'], ['Space', '#look'], ['ArrowDown', '.road']]) {
    await page.keyboard.press(key)
    await page.waitForTimeout(2000)
    await at(query)
  }
}
const browser = await chromium.launch({ channel: 'chrome', headless: true,
  args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=user-gesture-required'] })
try {
  if (size !== 'phone') await visit(browser, 1440, 900)
  if (size !== 'desktop') await visit(browser, 390, 844)
} finally { await browser.close() }

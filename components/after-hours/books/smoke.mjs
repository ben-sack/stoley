// node components/after-hours/books/smoke.mjs <url or port> [new capture directory]
import assert from 'node:assert/strict'
import { mkdir } from 'node:fs/promises'
import { chromium } from 'playwright-core'

const target = process.argv[2], out = process.argv[3]
assert(target, 'Pass a URL or port')
const base = /^\d+$/.test(target) ? 'http://localhost:' + target : target.replace(/\/$/, '')
const lab = base + '/after-hours/lab'
if (out) await mkdir(out, { recursive: true })
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=user-gesture-required'] })
const button = (p, name) => p.getByRole('button', { name, exact: true })
const settled = async (p) => {
  await p.locator('[data-book]').waitFor()
  await p.evaluate(async () => {
    const root = document.querySelector('[data-book]')
    await Promise.all([...root.querySelectorAll('img')].map(i => i.decode()))
    await Promise.all(root.getAnimations({ subtree: true }).map(a => a.finished))
  })
}
const capture = async (p, name) => {
  if (out) await p.screenshot({ path: `${out}/${name}.png` })
}
const first = p => p.locator('article[data-page]').first().getAttribute('data-page')
async function swipe(p, x0, x1) {
  const session = await p.context().newCDPSession(p)
  const touch = (type, x) => session.send('Input.dispatchTouchEvent', {
    type, touchPoints: x ? [{ x, y: 390 }] : [],
  })
  await touch('touchStart', x0)
  await touch('touchMove', x1)
  await touch('touchEnd')
  await session.detach()
}
async function clicks() {
  const p = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  await p.goto(lab + '?move=free&stay&stats=1')
  await p.waitForSelector('[data-ready=true]', { timeout: 45000 })
  await p.waitForFunction(() => window.__afterHoursFree && !window.__afterHoursFree.map.gated)
  await p.evaluate(() => window.__afterHoursFree.place(-0.25, 1.2, 0, -0.82))
  await p.waitForTimeout(250)
  for (const book of ['green', 'brown']) {
    const [x, y] = await p.evaluate(id => window.__afterHoursSpot('book-' + id), book)
    await p.mouse.click(x, y)
    await p.waitForSelector(`[data-book=${book}]`, { timeout: 12000 })
    await settled(p)
    await p.mouse.move(800, 420)
    for (let i = 0; i < 3; i++) {
      await p.mouse.wheel(0, 110)
      await p.waitForTimeout(50)
    }
    await p.waitForSelector('[data-mode=free]', { timeout: 6000 })
    await p.waitForTimeout(300)
  }
  await p.close()
  console.log('picked both in the room and scrolled back')
}
async function room(phone) {
  const viewport = phone ? { width: 390, height: 844 } : { width: 1440, height: 900 }
  const size = phone ? 'phone' : 'wide'
  const p = await browser.newPage({ viewport, hasTouch: phone, isMobile: phone })
  const errors = [], requests = []
  p.on('pageerror', e => errors.push(e.message))
  p.on('request', r => requests.push(new URL(r.url()).pathname))
  await p.goto(lab + '?move=free&stay')
  await p.waitForSelector('[data-ready=true]', { timeout: 45000 })
  await p.waitForTimeout(800)
  const status = () => p.locator('[data-ready]').getAttribute('data-status')
  const initial = await status()
  // The five sleeves already on the record shelf load independently of the books.
  const shelf = ['kilimanjaro', 'annie', 'seeking-pleasure', 'push-that', 'yesu'].map(id => '/covers/' + id + '.jpg')
  const early = () => requests.filter(u => /^\/after-hours\/(books|posters)\//.test(u) || (u.startsWith('/covers/') && !shelf.includes(u)))
  assert.deepEqual(early(), [])
  await capture(p, 'arrival-' + size)
  for (const book of ['green', 'brown']) {
    const shortcut = button(p, book === 'green' ? 'Green book · On the road' : 'Brown book · The records')
    if (phone) await shortcut.tap()
    else { await shortcut.focus(); await p.keyboard.press('Enter') }
    await p.waitForSelector(`[data-book=${book}]`, { timeout: 12000 })
    await settled(p)
    await capture(p, book + '-' + size)
    assert.equal(await p.locator('[data-book] article').count(), phone ? 1 : 2)
    if (book === 'green') assert.equal(early().length, phone ? 1 : 2)
    else assert.equal(await p.locator('article img').first().getAttribute('src'), '/after-hours/books/twilight-zone.webp')
    if (phone) await swipe(p, 310, 75)
    else await p.keyboard.press('ArrowRight')
    await settled(p)
    assert.equal(await first(p), phone ? '2' : '3')
    await capture(p, book + '-next-' + size)
    if (phone) await swipe(p, 75, 310)
    else await p.keyboard.press('ArrowLeft')
    await settled(p)
    assert.equal(await first(p), '1')
    const article = p.locator('article').last()
    await article.click({ position: { x: 180, y: 65 } })
    await settled(p)
    assert.equal(await first(p), phone ? '2' : '3')
    if (phone) {
      await p.touchscreen.tap(300, 320)
      await p.waitForSelector('article[data-page="3"]', { timeout: 2500 })
      await settled(p)
      assert.equal(await first(p), '3')
    }
    if (book === 'green') {
      if (!phone) {
        for (let n = 5; n <= 13; n += 2) {
          await p.keyboard.press('ArrowRight')
          await settled(p)
          assert.equal(await first(p), String(n))
          assert.equal(new Set(early()).size, n + 1)
          if (n === 5 || n === 13) await capture(p, 'green-' + n)
        }
        await p.locator('article[data-page="14"]').getByText('[Photo credits to come]', { exact: true }).waitFor()
      }
      await p.keyboard.press('Escape')
    } else await button(p, 'Back').click()
    await p.waitForSelector('[data-mode=free]')
    assert.equal(await p.locator('[data-book]').count(), 0)
    assert.equal(await status(), initial)
    assert.equal(await p.evaluate(() => [...document.querySelectorAll('audio,video')].filter(a => !a.paused && !a.muted).length), 0)
    console.log(size, book, 'passed')
  }
  assert.deepEqual(errors, [])
  await p.close()
}
async function reduced() {
  const p = await browser.newPage({ reducedMotion: 'reduce', viewport: { width: 390, height: 844 } })
  await p.goto(lab + '?move=free&stay')
  await p.waitForSelector('[data-ready=true]', { timeout: 45000 })
  await button(p, 'Brown book · The records').click()
  await settled(p)
  for (let n = 1; n <= 15; n++) {
    assert.equal(await first(p), String(n))
    assert.equal(await p.locator('[data-book]').evaluate(e => e.getAnimations({ subtree: true }).length), 0)
    assert.equal(await p.locator('article a[target=_blank]').count(), 1)
    if (n === 5) {
      await capture(p, 'ep-phone')
      for (const [width,height] of [[320,568], [844,390], [1280,720]]) {
        await p.setViewportSize({ width, height })
        await p.waitForSelector(`[data-width="${width === 1280 ? 2 : 1}"]`)
        await settled(p)
        await capture(p, 'ep-' + width)
        assert.equal(await first(p), '5')
      }
      await p.setViewportSize({ width: 390, height: 844 })
      await p.waitForSelector('[data-width="1"]')
    }
    if (n === 15) await p.keyboard.press('ArrowRight')
    else await button(p, 'Next page').click()
    await settled(p)
  }
  assert.equal(await first(p), '15')
  await p.keyboard.press('Escape')
  await p.waitForSelector('[data-mode=free]')
  await p.close()
  console.log('reduced motion, 15 release pages, bounds and resizing passed')
}
async function simple() {
  const p = await browser.newPage({ viewport: { width: 360, height: 740 } })
  const requests = []
  p.on('request', r => requests.push(r.url()))
  await p.goto(lab + '?simple=1')
  const green = button(p, 'On the road')
  await green.waitFor()
  assert(!requests.some(u => u.includes('/after-hours/books/')))
  await green.focus()
  await p.keyboard.press('Enter')
  assert.equal(await p.locator('ol a[href^="/after-hours/books/"]').count(), 6)
  assert.equal(await p.locator('ol a[href^="/after-hours/posters/"]').count(), 8)
  await p.getByText('[Photo credits to come]', { exact: true }).waitFor()
  await button(p, 'The records').click()
  assert.equal(await p.locator('ol li a[href^="https://"]').count(), 15)
  assert.equal(await p.locator('ol img[src^="/covers/"]').count(), 13)
  assert.equal(await p.locator('ol img[src$="/twilight-zone.webp"]').count(), 1)
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
  await p.close()
  console.log('simple lists passed')
}
try {
  await room(true)
  await room(false)
  await reduced()
  await simple()
  await clicks()
} finally { await browser.close() }

// Shared by the harness checks: opens the lab with the hand, starts Annie -> Yesu, and can hold any moment of it.
import { createRequire } from 'module'
import path from 'path'
const { chromium } = createRequire(path.join(process.cwd(), 'x.js'))('playwright-core')

export async function open({ base, view = 'deck', w = 1440, h = 900, dpr = 1, hand = true, quality = 'high' }) {
  const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: dpr }), log = []
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && log.push(m.text().slice(0, 300)))
  page.on('pageerror', (e) => log.push('PAGEERROR ' + e.message.slice(0, 600)))
  await page.goto(`${base}/after-hours/lab?view=${view}&stats=1&bare=1&quality=${quality}${hand ? '&hand=1' : ''}`)
  await page.waitForSelector('[data-ready=true]', { timeout: 60000 })
  if (hand) await page.waitForFunction(() => window.__hand?.ready, null, { timeout: 30000 })
  await page.addStyleTag({ content: 'pre{display:none!important} nextjs-portal{display:none!important}' })
  await page.waitForTimeout(900)
  const start = () => page.evaluate(async () => {
    const p = window.__afterHoursTimeline
    p.interrupt(p.get().goal === 'yesu' ? 'annie' : 'yesu'); p.seek(0)
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))
    const h = window.__hand?.state.hand, b = p.beats.find((x) => x.name === 'record-down')
    return { down: b.start, len: b.duration, total: p.duration, ...(h && { start: h.start, grab: h.grab, drop: h.drop, end: h.end }) }
  })
  const seek = (t) => page.evaluate(async (t) => {
    window.__afterHoursTimeline.seek(t)
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))
  }, t)
  return { browser, page, log, start, seek }
}

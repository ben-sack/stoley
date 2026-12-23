// Shared by the checks: opens the lab at the turntable with the first-person layer, and can hold any moment.
import { createRequire } from 'module'
import path from 'path'
export const { chromium } = createRequire(path.join(process.cwd(), 'x.js'))('playwright-core')
export async function open({ base, w = 1440, h = 900, dpr = 1, quality = 'high', step = process.env.STEP ?? 'record-down', args = [] }) {
  const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', ...args] })
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: dpr }), log = [], bytes = {}
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && log.push(m.text().slice(0, 300)))
  page.on('pageerror', (e) => log.push('PAGEERROR ' + e.message.slice(0, 600)))
  page.on('response', async (r) => { if (r.url().includes('/hands-pov/')) bytes[r.url().split('/').pop()] = +(r.headers()['content-length'] ?? 0); if (r.status() >= 400) log.push(`${r.status()} ${r.url()}`) })
  await page.goto(`${base}/after-hours/lab?view=deck&stats=1&bare=1&quality=${quality}&pov=1&step=${step}&${process.env.QUERY ?? ''}`)
  await page.waitForSelector('[data-ready=true]', { timeout: 90000 }); await page.waitForFunction(() => window.__pov?.ready, null, { timeout: 30000 })
  await page.addStyleTag({ content: 'pre{display:none!important} nextjs-portal{display:none!important}' }); await page.waitForTimeout(900)
  const seek = (t) => page.evaluate(async (t) => { window.__pov.seek(t); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))) }, t)
  return { browser, page, log, bytes, seek, duration: await page.evaluate(() => window.__pov.duration) }
}

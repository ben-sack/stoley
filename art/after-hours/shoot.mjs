// Real browser captures. usage: node shoot.mjs <url or port> <out dir> name=query@WxH ...
import { chromium } from 'playwright-core'
import { baseUrl } from './target.mjs'
const [target, out, ...jobs] = process.argv.slice(2), base = baseUrl(target)
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
await Promise.all(jobs.map(async (j) => {
  const [, name, query, w, h] = j.match(/^(.+?)=(.*)@(\d+)x(\d+)$/)
  const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1.5 })
  const log = []
  p.on('console', (m) => ['error', 'warning'].includes(m.type()) && log.push(m.text().slice(0, 600)))
  p.on('pageerror', (e) => log.push('PAGEERROR ' + e.message.slice(0, 600)))
  await p.goto(`${base}/after-hours/lab?${query}`)
  const ok = await p.waitForSelector('[data-ready=true]', { timeout: 40000 }).then(() => true, () => false)
  await p.waitForTimeout(1800)
  await p.screenshot({ path: `${out}/${name}.png` })
  console.log(name, 'ready', ok, log.length ? [...new Set(log)].join('\n  ') : 'no console errors')
}))
await b.close()

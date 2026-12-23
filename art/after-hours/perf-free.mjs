// Frame times over a walk through the whole room with ?move=free, under the GPU lock. usage: node perf-free.mjs <url or port> [high|low]
// The person is steered by real key presses and clicks; every frame interval counts, including turning and arriving.
import { loadavg } from 'os'
import { chromium } from 'playwright-core'
import { baseUrl, underGpuLock } from './target.mjs'
const base = baseUrl(process.argv[2]), tiers = process.argv[3] ? [process.argv[3]] : ['high', 'low']
underGpuLock('free walk frame rate ' + base)
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
console.log('load average before', loadavg().map((v) => v.toFixed(1)).join(' '))
for (const tier of tiers) {
  const c = await b.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 }), p = await c.newPage()
  await p.goto(`${base}/after-hours/lab?move=free&stats=1&quality=${tier}`); await p.waitForSelector('[data-ready=true]', { timeout: 60000 }); await p.waitForFunction(() => window.__afterHoursFree && !window.__afterHoursFree.map.gated, null, { timeout: 60000 })
  await p.evaluate(() => { window.__f = []; let last = performance.now(); const tick = (t) => { window.__f.push([t - last, window.__leg]); last = t; requestAnimationFrame(tick) }; requestAnimationFrame(tick) })
  const leg = (n) => p.evaluate((n) => { window.__leg = n }, n), idle = () => p.waitForFunction(() => window.__afterHoursFree.get().mode === 'free', null, { timeout: 60000 })
  const go = async (x, z) => { await p.evaluate(([x, z]) => window.__afterHoursFree.walkTo([x, z]), [x, z]); await idle() }
  const turn = async (key, ms) => { await p.keyboard.down(key); await p.waitForTimeout(ms); await p.keyboard.up(key); await p.waitForTimeout(150) }
  await leg('corner'); await go(-0.9, 0.9); await turn('ArrowRight', 900); await go(2.3, 0.8); await turn('ArrowLeft', 500)
  await leg('through the opening'); await go(2.35, -2.9); await turn('ArrowLeft', 1500)
  await leg('lounge and bar'); await go(-0.6, -4.6); await turn('ArrowLeft', 1800); await go(-0.2, -6.6); await turn('ArrowRight', 1800)
  await leg('round the pool table'); await go(1.0, -7.9); await go(3.7, -7.6); await turn('ArrowLeft', 1900); await go(3.6, -4.2); await turn('ArrowLeft', 900)
  await leg(null)
  const f = await p.evaluate(() => window.__f.slice(5)), show = (x) => { const s = x.map((v) => v[0]).sort((a, b) => a - b), at = (q) => +(1000 / s[Math.min(s.length - 1, Math.floor(s.length * q))]).toFixed(1); return { frames: s.length, medianFps: at(0.5), low1Fps: at(0.99), longestMs: Math.round(s.at(-1)), over50ms: s.filter((v) => v > 50).length } }
  console.log(tier, 'whole walk', JSON.stringify(show(f)))
  for (const n of new Set(f.map((v) => v[1]).filter(Boolean))) console.log('  ', n, JSON.stringify(show(f.filter((v) => v[1] === n))))
  await c.close()
}
console.log('load average after', loadavg().map((v) => v.toFixed(1)).join(' '))
await b.close()

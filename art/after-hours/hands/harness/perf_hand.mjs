// Frame times with and without the hand, alternating in one page, only while the hand is or would be in the picture.
// node perf_hand.mjs <port of a production build> <out.json> [changes per condition]        Run from the harness folder.
// Measured twice: as a visitor sees it, held to the display's rate, and with that limit off, which shows the real cost.
import { createRequire } from 'module'
import fs from 'fs'
import path from 'path'
const { chromium } = createRequire(path.join(process.cwd(), 'x.js'))('playwright-core')
const [port, out, reps = 8] = process.argv.slice(2), result = {}
const flags = ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist']
for (const [mode, extra] of [['display rate', []], ['no limit', ['--disable-gpu-vsync', '--disable-frame-rate-limit']]]) {
  const b = await chromium.launch({ channel: 'chrome', headless: true, args: [...flags, ...extra] })
  const p = await b.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 })
  await p.goto(`http://localhost:${port}/after-hours/lab?view=deck&stats=1&bare=1&quality=high&hand=1`)
  await p.waitForSelector('[data-ready=true]', { timeout: 60000 }); await p.waitForFunction(() => window.__hand?.ready); await p.waitForTimeout(2500)
  const times = { with: [], without: [] }, first = []
  for (let i = 0; i < reps * 2; i++) {
    const on = i % 2 === 0
    const r = await p.evaluate((on) => new Promise((done) => {
      window.__handOff = !on
      const pl = window.__afterHoursTimeline; pl.interrupt(pl.get().goal === 'yesu' ? 'annie' : 'yesu')
      const dt = []; let last = performance.now(), seen = 0
      const tick = (now) => {
        const t = pl.get().frame.time
        if (t > 1.93 && t < 3.97) { dt.push(now - last); if (window.__hand.rig.root.visible) seen++ }
        last = now
        if (pl.get().status === 'idle') setTimeout(() => done({ dt: dt.slice(1), seen }), 150); else requestAnimationFrame(tick)
      }
      requestAnimationFrame(tick)
    }), on)
    if (on ? r.seen === 0 : r.seen > 0) throw new Error('the hand was not switched as asked')
    times[on ? 'with' : 'without'].push(...r.dt); if (i < 2) first.push(Math.max(...r.dt))
  }
  const sum = (a) => { const s = [...a].sort((x, y) => x - y), q = (k) => +s[Math.min(s.length - 1, Math.floor(s.length * k))].toFixed(2); return { frames: s.length, medianMs: q(0.5), p99Ms: q(0.99), worstMs: q(1), medianFps: +(1000 / q(0.5)).toFixed(1), over20ms: s.filter((x) => x > 20).length } }
  result[mode] = { with: sum(times.with), without: sum(times.without), worstOfFirstChangeMs: { with: +first[0].toFixed(1), without: +first[1].toFixed(1) } }
  if (mode === 'display rate') result.draw = await p.evaluate(() => ({ ...window.__afterHoursStats, gpu: (() => { const g = document.createElement('canvas').getContext('webgl2'), e = g.getExtension('WEBGL_debug_renderer_info'); return e && g.getParameter(e.UNMASKED_RENDERER_WEBGL) })() }))
  await b.close()
}
fs.writeFileSync(out, JSON.stringify(result, null, 1)); console.log(JSON.stringify(result, null, 1))

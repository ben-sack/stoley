// Frame times with and without the hands, alternating in one page, and what fetching them on demand does to a running room.
// node perf_pov.mjs <port of a production build> <out.json> [rounds] [extra query, such as shadows=1]        From the harness folder. "Without" still moves record and camera.
import fs from 'fs'
import { chromium } from './pov_browser.mjs'
const [port, out, rounds = 8, extraQuery = ''] = process.argv.slice(2), result = {}, flags = ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist']
const sum = (a) => { const s = [...a].sort((x, y) => x - y), q = (k) => +s[Math.min(s.length - 1, Math.floor(s.length * k))].toFixed(2); return { frames: s.length, medianMs: q(0.5), p99Ms: q(0.99), worstMs: q(1), meanFps: +(1000 * a.length / a.reduce((x, y) => x + y, 0)).toFixed(1), over20ms: s.filter((x) => x > 20).length } }
for (const [mode, extra] of [['display rate', []], ['no limit', ['--disable-gpu-vsync', '--disable-frame-rate-limit']]]) {
  const b = await chromium.launch({ channel: 'chrome', headless: true, args: [...flags, ...extra] }), p = await b.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 })
  await p.goto(`http://localhost:${port}/after-hours/lab?view=deck&stats=1&bare=1&quality=high&pov=later&${extraQuery}`); await p.waitForSelector('[data-ready=true]', { timeout: 90000 }); await p.waitForTimeout(3000)
  const record = (what) => p.evaluate((what) => new Promise((done) => {
    const dt = []; let last = performance.now(), began = false; const t0 = last
    const tick = (now) => { dt.push(now - last); last = now; const w = window.__pov, over = what === 'idle' ? now - t0 > 1500 : what === 'load' ? w?.ready && now - t0 > 1500 : began && !w.st.playing; if (over) done({ dt: dt.slice(1), loadMs: w?.rig.loadMs }); else requestAnimationFrame(tick) }
    if (what === 'load') window.__povLoad(); if (what === 'with' || what === 'without') { window.__pov.st.hands = what === 'with'; window.__pov.play(); began = true }
    requestAnimationFrame(tick)
  }), what)
  const idle = await record('idle'), load = await record('load'), first = await record('with'), times = { with: [], without: [] }
  for (let i = 0; i < rounds * 2; i++) { const k = i % 2 ? 'with' : 'without'; times[k].push(...(await record(k)).dt); if (i === 1) result[mode + ' triangles with hands'] = await p.evaluate(() => window.__afterHoursStats) }
  result[mode] = { roomBefore: sum(idle.dt), whileTheHandsLoad: { ...sum(load.dt), loadMs: Math.round(load.loadMs) }, firstTimeWithHands: sum(first.dt), with: sum(times.with), without: sum(times.without) }
  if (mode === 'display rate') result.gpu = await p.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'), e = g.getExtension('WEBGL_debug_renderer_info'); return e && g.getParameter(e.UNMASKED_RENDERER_WEBGL) })
  await b.close()
}
fs.writeFileSync(out, JSON.stringify(result, null, 1)); console.log(JSON.stringify(result, null, 1))

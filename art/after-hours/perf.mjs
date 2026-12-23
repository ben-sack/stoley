// Frame-rate and transfer sample per quality tier, sequential so tiers don't share the GPU, and under the machine-wide GPU lock.
// usage: node perf.mjs [url or port of a production build]
import { chromium } from 'playwright-core'
import { baseUrl, underGpuLock } from './target.mjs'
const base = baseUrl(process.argv[2])
underGpuLock('frame-rate run ' + base)
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
console.log('Chrome', b.version())
for (const [tier, w, h, dpr] of [['high', 1440, 900, 2], ['low', 1440, 900, 2]]) {
  const c = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: dpr }), p = await c.newPage()
  const cdp = await c.newCDPSession(p); await cdp.send('Network.enable')
  let bytes = 0; cdp.on('Network.loadingFinished', (e) => { bytes += e.encodedDataLength })
  const t = Date.now(); await p.goto(`${base}/after-hours/lab?stats=1&quality=${tier}`); await p.waitForSelector('[data-ready=true]', { timeout: 45000 })
  const load = Date.now() - t, mb = bytes / 1e6
  const gpu = await p.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'), e = g.getExtension('WEBGL_debug_renderer_info'); return e && g.getParameter(e.UNMASKED_RENDERER_WEBGL) })
  const button = (name) => p.getByRole('button', { name, exact: true }), stats = () => p.evaluate(() => { const { medianFps, low1Fps, calls, triangles } = window.__afterHoursStats; return { medianFps, low1Fps, calls, triangles } })
  const fresh = 12000 // ms: the 600-frame window then holds only the last ~10 s
  console.log(tier, `${w}x${h}@${dpr}`, JSON.stringify({ coldReadyMs: load, transferMB: +mb.toFixed(2), gpu }))
  await p.waitForTimeout(fresh); console.log(' ', tier, 'overview', JSON.stringify(await stats()))
  await button('Go to the records').click(); await button('Play').click(); await p.waitForTimeout(fresh); console.log(' ', tier, 'cabinet, music playing', JSON.stringify(await stats()))
  if (await button('Back').count()) await button('Back').click()
  if (await button('Pool table').count()) { // the back room, where a build has one
    const b0 = bytes; await button('Pool table').click(); await p.waitForSelector('[data-walking=false]', { timeout: 30000 }); await p.waitForTimeout(6000); const pool = (bytes - b0) / 1e6
    for (let i = 0; i < 3; i++) { await button('Shoot').click(); await p.waitForTimeout(5200); if (await button('Rack again').count()) await button('Rack again').click() }
    console.log(' ', tier, 'pool, breaks and music', JSON.stringify({ ...(await stats()), addedMB: +pool.toFixed(2) }))
    await button('Television').click(); await p.waitForSelector('[data-walking=false]', { timeout: 30000 }); await button('Power').click(); await p.waitForTimeout(fresh); console.log(' ', tier, 'television on, music', JSON.stringify(await stats()))
  }
  await c.close()
}
await b.close()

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
  await p.getByRole('button', { name: 'Go to the records' }).click(); await p.getByRole('button', { name: 'Play', exact: true }).click()
  await p.waitForTimeout(12000)   // the 600-frame window now holds only the last ~10 s
  console.log(tier, `${w}x${h}@${dpr}`, JSON.stringify({ coldReadyMs: load, transferMB: +mb.toFixed(1), ...(await p.evaluate(() => window.__afterHoursStats)), gpu }))
  await c.close()
}
await b.close()

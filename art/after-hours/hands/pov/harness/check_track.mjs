// The record with the hands, and with their model refused by the network: it has to be in the same place every time. node check_track.mjs <port>
import { chromium } from './pov_browser.mjs'
const [port] = process.argv.slice(2), runs = {}
for (const hands of [true, false]) {
  const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 640, height: 400 } })
  if (!hands) await p.route('**/hands-pov/arm.glb', (r) => r.abort())
  await p.goto(`http://localhost:${port}/after-hours/lab?view=deck&stats=1&bare=1&quality=high&pov=1`); await p.waitForSelector('[data-ready=true]', { timeout: 90000 }); await p.waitForFunction(() => window.__povRecord?.disc, null, { timeout: 30000 })
  if (hands) await p.waitForFunction(() => window.__pov?.ready, null, { timeout: 30000 }); else await p.waitForTimeout(3000)
  runs[hands] = await p.evaluate(async () => {
    const st = window.__povRecord, out = []; st.playing = false
    for (let i = 0; i <= 254; i++) { st.time = Math.min(4.23, i / 60); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); st.disc.updateWorldMatrix(true, false); out.push(st.disc.matrixWorld.toArray()) }
    return { hands: !!window.__pov?.ready, out }
  })
  await b.close()
}
const a = runs[true], b = runs[false], most = Math.max(...a.out.flatMap((m, i) => m.map((v, k) => Math.abs(v - b.out[i][k]))))
console.log('hands loaded:', a.hands, 'then', b.hands, '| frames', a.out.length, '| largest difference in the record\'s matrix', most, '| last position', b.out.at(-1).slice(12, 15).map((v) => +v.toFixed(5)))
if (!a.hands || b.hands || most > 1e-9) process.exit(1)

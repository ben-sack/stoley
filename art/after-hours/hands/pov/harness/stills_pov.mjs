// The storyboard. node stills_pov.mjs <port> <beats.json> <new folder>        From the harness folder.
import fs from 'fs'
import { open } from './pov_browser.mjs'
const [port, file, out] = process.argv.slice(2), beats = JSON.parse(fs.readFileSync(file)); fs.mkdirSync(out)
const s = await open({ base: `http://localhost:${port}`, w: 1200, h: 800, dpr: 1.5 })
for (const [name, x] of Object.entries(beats)) {
  await s.page.evaluate(async (x) => { window.__pov.still(x); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(r)))) }, x)
  await s.page.screenshot({ path: `${out}/${name}.jpg`, type: 'jpeg', quality: 93 })
}
await s.browser.close(); console.log(Object.keys(beats), 'console:', [...new Set(s.log)])

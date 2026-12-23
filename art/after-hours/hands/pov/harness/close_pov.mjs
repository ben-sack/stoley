// Close stills of both hands at retina size, for judging fingers. node close_pov.mjs <port> <new folder> <t,t,...>        From the harness folder.
import fs from 'fs'
import { open } from './pov_browser.mjs'
const [port, out, ts] = process.argv.slice(2); fs.mkdirSync(out); const s = await open({ base: `http://localhost:${port}`, dpr: 3 })
for (const t of ts.split(',').map(Number)) { await s.seek(t); await s.page.waitForTimeout(150); await s.page.screenshot({ path: `${out}/${t.toFixed(2)}.png`, clip: { x: 230, y: 230, width: 960, height: 420 } }) }
await s.browser.close(); console.log([...new Set(s.log)])

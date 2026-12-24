// Exact frames, one browser frame per film frame. node capture_pov.mjs <port> <new folder> <WxH> <dpr> <frames per second | t,t,...>      From the harness folder.
import fs from 'fs'
import { open } from './pov_browser.mjs'
const [port, out, size, dpr, what] = process.argv.slice(2), [w, h] = size.split('x').map(Number); fs.mkdirSync(out)
const s = await open({ base: `http://localhost:${port}`, w, h, dpr: +dpr }), film = !what.includes(',') && !what.includes('.'), fps = film ? +what : 0
const times = film ? Array.from({ length: Math.round(s.duration * fps) + 1 }, (_, i) => i / fps) : what.split(',').map(Number)
for (const [i, t] of times.entries()) { await s.seek(t); await s.page.screenshot({ path: `${out}/${film ? String(i).padStart(4, '0') : t.toFixed(2)}.jpg`, type: 'jpeg', quality: 93 }) }
await s.browser.close(); fs.writeFileSync(`${out}/times.json`, JSON.stringify({ fps, times })); console.log(times.length, 'frames; bytes', s.bytes, 'console:', [...new Set(s.log)])

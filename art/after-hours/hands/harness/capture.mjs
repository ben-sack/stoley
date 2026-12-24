// Exact frames of the movement, one browser frame per film frame. node capture.mjs <port> <new folder> <view> <WxH> <dpr> <from> <to> <frames per second> [nohand]
// Times are seconds in the ritual; "a" and "b" stand for just before the hand appears and just after it has gone. Run from the harness folder.
import fs from 'fs'
import { open } from './browser.mjs'
const [port, out, view, size, dpr, from, to, fps, no] = process.argv.slice(2), [w, h] = size.split('x').map(Number)
fs.mkdirSync(out)
const s = await open({ base: `http://localhost:${port}`, view, w, h, dpr: +dpr, hand: no !== 'nohand' }), T = await s.start()
const a = from === 'a' ? T.start - 0.1 : +from, b = to === 'b' ? T.end + 0.1 : +to
let n = 0
for (let t = a; t <= b + 1e-6; t += 1 / fps) { await s.seek(t); await s.page.screenshot({ path: `${out}/${String(n++).padStart(4, '0')}.jpg`, type: 'jpeg', quality: 93 }) }
await s.browser.close()
fs.writeFileSync(`${out}/times.json`, JSON.stringify({ view, a, fps: +fps, n, T }))
console.log(n, 'frames from', a.toFixed(3), 'every', (1 / fps).toFixed(4), 'console:', [...new Set(s.log)])

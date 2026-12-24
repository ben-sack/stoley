// The main 3D moments as a row of pictures: node art/proto-a/moments.mjs <out dir> <desk|phone>
import { mkdirSync } from 'node:fs'
import { open, PAGE, to } from './site.mjs'
const [out, kind] = process.argv.slice(2), { b, p, log } = await open(kind), desk = kind === 'desk'; mkdirSync(out, { recursive: true }); let n = 0
const shot = (name) => p.screenshot({ path: `${out}/${kind}-${String(++n).padStart(2, '0')}-${name}.jpg`, quality: 86, type: 'jpeg' }), wait = (s) => p.waitForTimeout(s * 1000)
await p.goto(PAGE); await to(p, '.music', desk ? -52 : 0); await p.waitForSelector('.music-stage.is-ready', { timeout: 30000 }).catch(async (e) => { console.log(kind, 'not ready', log, await p.evaluate(() => [scrollY, document.querySelector('.music').getBoundingClientRect().top, document.querySelector('.music-stage').className, document.querySelectorAll('canvas').length])); throw e }); await p.waitForFunction(() => document.querySelector('.list [data-deck]'), null, { timeout: 30000 })
// flip through the crate with the pointer
const box = await p.locator('.music-stage').boundingBox(), x = box.x + box.width * (desk ? 0.24 : 0.45), y = box.y + box.height * (desk ? 0.45 : 0.3)
await p.mouse.move(x, y); await p.mouse.down(); for (let i = 1; i <= 20; i++) { await p.mouse.move(x - i * 7.5, y); await wait(0.02) } await p.mouse.up(); await wait(0.7); await shot('flip')
await p.evaluate(() => document.querySelectorAll('.list li button')[7].click()); for (const [k, s] of [['out', 0.45], ['slide', 0.3], ['fly', 0.3], ['down', 0.4], ['on', 1.6]]) { await wait(s); await shot(k) }
await to(p, '.shows', desk ? -52 : 0); await p.waitForSelector('.prints.is-ready'); await wait(1)
if (desk) { const r = await p.locator('[data-id=bridge]').boundingBox(); await p.mouse.move(r.x + r.width * 0.8, r.y + r.height * 0.75); await p.mouse.move(r.x + r.width * 0.86, r.y + r.height * 0.8); await wait(0.9); await shot('print-up') }
await p.locator('[data-id=pinnacle]').click({ position: { x: 60, y: 60 } }); await wait(0.25); await shot('print-opens'); await wait(1.2); await shot('print-open'); await p.keyboard.press('Escape'); await wait(0.5)
await to(p, '.clips', desk ? -52 : 0); await p.waitForSelector('.tv.is-ready'); await wait(2.2); await shot('tv'); const i = await p.locator('.channels ol button').evaluateAll((a) => a.findIndex((e) => /Würst|DayTrip/i.test(e.textContent)))
for (let k = i; k < i + 3; k++) { await p.evaluate((k) => document.querySelectorAll('.channels ol button')[k].click(), k); if (k === i) { await wait(0.5); await shot('tv-tips') } await wait(1.6); await shot(`tv-${k}`) }
console.log(kind, log.length ? [...new Set(log)].slice(0, 6) : 'clean'); await b.close()

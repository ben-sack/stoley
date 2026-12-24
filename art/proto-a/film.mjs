// Films of the page: node art/proto-a/film.mjs <out dir> <desk|phone> <scroll|moments>. Writes numbered frames at 30 a second; film.py makes the mp4.
import { mkdirSync, writeFileSync } from 'node:fs'
import { open, PAGE, to } from './site.mjs'
const [out, kind, what] = process.argv.slice(2), desk = kind === 'desk', dir = `${out}/${kind}-${what}`, { b, p, c, log } = await open(kind); mkdirSync(dir, { recursive: true })
const wait = (s) => p.waitForTimeout(s * 1000), frames = []
await p.goto(PAGE); await wait(1); const s = await c.newCDPSession(p)
s.on('Page.screencastFrame', (f) => { frames.push([f.metadata.timestamp, f.data]); s.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {}) })
// a drawn pointer or finger, so that the film shows what is being done
await p.evaluate((desk) => { const e = document.createElement('div'); e.id = 'hand'; e.style.cssText = `position:fixed;z-index:9999;left:0;top:0;pointer-events:none;width:${desk ? 18 : 34}px;height:${desk ? 18 : 34}px;margin:-${desk ? 9 : 17}px;border-radius:50%;background:rgb(255 255 255/.55);border:2px solid rgb(0 0 0/.7);opacity:0`; document.body.append(e); addEventListener('mousemove', (v) => { e.style.transform = `translate(${v.clientX}px,${v.clientY}px)`; e.style.opacity = 1 }, true) }, desk)
const roll = (y, sec) => p.evaluate(([y, sec]) => new Promise((ok) => { document.documentElement.style.scrollBehavior = 'auto'; const a = scrollY, t0 = performance.now(), f = (n) => { const t = Math.min(1, (n - t0) / sec / 1000), e = t < .5 ? 2 * t * t : 1 - 2 * (1 - t) ** 2; scrollTo(0, a + (y - a) * e); t < 1 ? requestAnimationFrame(f) : ok() }; requestAnimationFrame(f) }), [y, sec])
const top = (sel, dy = 0) => p.evaluate(([s, d]) => document.querySelector(s).getBoundingClientRect().top + scrollY + d, [sel, dy]), go = async (sel, dy, sec) => roll(await top(sel, dy), sec)
let hx = 300, hy = 500; const hand = async (x, y, sec) => { const n = Math.max(2, Math.round(sec * 60)), a = hx, d = hy; for (let i = 1; i <= n; i++) { const t = i / n, e = t * t * (3 - 2 * t); hx = a + (x - a) * e; hy = d + (y - d) * e; await p.mouse.move(hx, hy); await wait(sec / n / 1.6) } }
const at = async (sel, fx = 0.5, fy = 0.5) => { const r = await p.locator(sel).first().boundingBox(); return [r.x + r.width * fx, r.y + r.height * fy] }, off = desk ? -52 : 0
if (what === 'moments') await to(p, '.music', off - 200)
await s.send('Page.startScreencast', { format: 'jpeg', quality: 88, maxWidth: desk ? 1440 : 780, maxHeight: desk ? 900 : 1688 })
if (what === 'scroll') {
  await wait(1)
  for (const [sel, sec, stop] of [['.proof', 1.6, 0.8], ['.music', 1.6, 3], ['.shows', 1.8, 1.2], ['.shows-sub', 1.3, 0.7], ['.clips', 1.4, 2.2], ['.club', 1.4, 1], ['.press', 1.6, 1], ['.press-photos', 1.2, 0.6], ['.book', 1.4, 1.1], ['.door', 1.5, 1.8]]) { await go(sel, off, sec); await wait(stop) }
  await roll(1e6, 1); await wait(0.8)
} else {
  await go('.music', off, 0.8); await wait(3.6)
  let [x, y] = await at('.music-stage', desk ? 0.26 : 0.55, desk ? 0.42 : 0.28); await hand(x, y, 0.5); await p.mouse.down(); await hand(x - 170, y, 1.5); await p.mouse.up(); await wait(0.4)
  ;[x, y] = await at('.music-stage', desk ? 0.24 : 0.5, desk ? 0.36 : 0.26); await hand(x, y, 0.4); await p.mouse.down(); await p.mouse.up(); await wait(3.2)
  if (desk) { [x, y] = await at('.list li:nth-child(11) button', 0.2); await hand(x, y, 0.7); await p.mouse.click(x, y); await wait(3.4) }
  await go('.shows', off, 1.2); await wait(0.8)
  if (desk) for (const id of ['bridge', 'daytrip']) { [x, y] = await at(`[data-id=${id}]`, 0.55, 0.45); await hand(x, y, 0.6); await wait(0.5) }
  ;[x, y] = await at('[data-id=pinnacle]', 0.3, 0.4); await hand(x, y, 0.6); await p.mouse.click(x, y); await wait(2.4); [x, y] = await at('.night-close'); await hand(x, y, 0.5); await p.mouse.click(x, y); await wait(0.6)
  await go('.clips', off, 1.4); await wait(2.4)
  for (const n of [3, 4]) { [x, y] = await at(`.channels li:nth-child(${n}) button`, 0.3); if (y > (desk ? 880 : 780)) { await go('.tv', off, 0.5); [x, y] = await at(`.channels li:nth-child(${n}) button`, 0.3) } await hand(x, y, 0.5); await p.mouse.click(x, y); await wait(2.6) }
  await go('.book', off, 1); await wait(0.6); [x, y] = await at('.book-switch', 0.5, 0.3); await hand(x, y, 0.5); await p.mouse.click(x, y); await wait(0.9); await p.mouse.click(x, y); await wait(0.9)
}
await s.send('Page.stopScreencast'); const t0 = frames[0][0], n = Math.floor((frames.at(-1)[0] - t0) * 30); let j = 0
for (let i = 0; i <= n; i++) { while (j + 1 < frames.length && frames[j + 1][0] - t0 <= i / 30) j++; writeFileSync(`${dir}/${String(i).padStart(4, '0')}.jpg`, Buffer.from(frames[j][1], 'base64')) }
console.log(kind, what, `${n + 1} frames from ${frames.length} pictures`, log.length ? [...new Set(log)].slice(0, 5) : 'clean'); await b.close()

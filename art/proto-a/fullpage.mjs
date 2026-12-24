// The whole page as one picture, section by section so that every 3D stage is alive: node art/proto-a/fullpage.mjs <out dir> <desk|phone>
import sharp from 'sharp'
import { mkdirSync } from 'node:fs'
import { open, PAGE, to } from './site.mjs'
const [out, kind] = process.argv.slice(2), { b, p, log } = await open(kind), desk = kind === 'desk', parts = []; mkdirSync(out, { recursive: true })
await p.goto(PAGE); await p.waitForTimeout(800); await p.addStyleTag({ content: `.skip{display:none}${desk ? '' : '.bar{visibility:hidden}'}` })
await p.evaluate(() => Promise.all([...document.images].map((i) => { i.loading = 'eager'; return i.decode().catch(() => {}) })))
for (const s of ['.open', '.proof', '.music', '.sets', '.shows', '.clips', '.club', '.press', '.book', '.door', '.foot']) {
  await to(p, s, desk && s !== '.open' ? -52 : 0); const stage = { '.music': '.music-stage', '.shows': '.prints', '.clips': '.tv' }[s]
  if (stage) { await p.waitForSelector(`${stage}.is-ready`, { timeout: 40000 }); await p.waitForTimeout(s === '.music' ? 4200 : s === '.clips' ? 2500 : 900) } else await p.waitForTimeout(500)
  const r = await p.evaluate((s) => { const r = document.querySelector(s).getBoundingClientRect(); return { x: 0, y: Math.round(r.top + scrollY), width: innerWidth, height: Math.round(r.height) } }, s); parts.push(await p.screenshot({ type: 'png', fullPage: true, clip: r })); if (s === '.open' && desk) await p.addStyleTag({ content: '.bar{visibility:hidden}' })
}
const m = await Promise.all(parts.map((x) => sharp(x).metadata())), W = m[0].width; let y = 0; const at = m.map((x) => (y += x.height) - x.height)
await sharp({ create: { width: W, height: y, channels: 3, background: '#000' } }).composite(parts.map((input, i) => ({ input, top: at[i], left: 0 }))).jpeg({ quality: 84 }).toFile(`${out}/full-${kind}.jpg`)
console.log(kind, W, y, log.length ? [...new Set(log)].slice(0, 5) : 'clean'); await b.close()

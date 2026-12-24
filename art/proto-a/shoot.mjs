// Single screens: node art/proto-a/shoot.mjs <out dir> <desk|phone> [selector:dy:seconds:name ...]
import { mkdirSync } from 'node:fs'
import { open, PAGE, to } from './site.mjs'
const flat = process.env.FLAT === '1'
const [out, kind, ...shots] = process.argv.slice(2); mkdirSync(out, { recursive: true })
const { b, p, log } = await open(kind, { gl: !flat }); await p.goto(PAGE); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500)
for (const s of shots) { const [sel, dy, sec, name] = s.split(':'); await to(p, sel, +dy); await p.waitForTimeout(+sec * 1000); await p.screenshot({ path: `${out}/${kind}-${name}.jpg`, quality: 88, type: 'jpeg' }) }
console.log(kind, log.length ? [...new Set(log)] : 'clean'); await b.close()

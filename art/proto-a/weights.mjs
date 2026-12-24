// What each part of the page loads, in KB as it goes over the wire. Text files are counted with Brotli, as the host sends them.
//   node art/proto-a/weights.mjs <desk|phone>      needs the graphics card
import { brotliCompressSync } from 'node:zlib'
import { existsSync, readFileSync } from 'node:fs'
import { open, PAGE, to } from './site.mjs'
const kind = process.argv[2] ?? 'desk', { b, p, sent, log } = await open(kind), kb = (a) => { const seen = new Set(); let n = 0, l = []; for (const [f, size] of a) { if (seen.has(f)) continue; seen.add(f); let s = size; if (/\.(js|css|glb)$|proto-a$/.test(f)) { const q = f === '/proto-a' ? '.next/server/app/proto-a.html' : f.startsWith('/_next/') ? f.replace('/_next/', '.next/') : 'public' + f; if (existsSync(q)) s = brotliCompressSync(readFileSync(q)).length } n += s; l.push([f.split('/').pop(), Math.round(s / 1024)]) } return [Math.round(n / 1024), l.sort((x, y) => y[1] - x[1]).slice(0, 7).map((x) => x.join(' ')).join(', ')] }
await p.goto(PAGE); await p.waitForTimeout(1500); const done = new Set(); const part = (name) => { const mine = sent.filter(([f]) => !done.has(f)); mine.forEach(([f]) => done.add(f)); console.log(kind, name, ...kb(mine)) }
part('first screen')
for (const s of ['.proof', '.music', '.shows', '.clips', '.club', '.press', '.press-photos', '.book', '.door']) { await to(p, s); await p.waitForTimeout(1800); part(s) }
console.log(kind, 'whole page', kb(sent)[0], log.length ? [...new Set(log)] : ''); await b.close()

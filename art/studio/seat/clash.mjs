// Do his two hands ever run into each other? Plays "Watch him build a beat" without a browser: node art/studio/seat/clash.mjs [demo|all]
// Each hand is the 16 tapered pieces of shade.mjs. `gap`: the smallest distance between the two hands' skins, mm; less than 0: inside each other.
import { data } from './arm.mjs'
import { box } from './box.mjs'
const { createSeat, targetOf, gapOf: gap } = await import('./seat.mjs')
const target = (name) => targetOf(box.getObjectByName(name)), pad = (row, step) => target(`pad_${row}_${String(step).padStart(2, '0')}`)
/** Presses as [seconds, control]; each is aimed at a little before, as the page does. */
function play(list, name) {
  const seat = createSeat(); seat.setHands(data); seat.show('desk', true); const run = (s) => { for (let i = 0; i < s * 60; i++) seat.advance(1 / 60) }; run(1)
  let bad = 0, worst = [9], late = [], fast = 0, jerky = 0, was = null; const todo = list.flatMap(([t, c, before = .35]) => [{ t: t - before, c }, { t, c, press: true }]).sort((a, b) => a.t - b.t), waits = new Map(), end = todo.at(-1).t + 1.5
  for (let i = 0; i < end * 60; i++) {
    const t = i / 60; while (todo.length && todo[0].t <= t) { const o = todo.shift(); if (o.press) { seat.down(o.c); seat.up(o.c); waits.set(o.c.name, t) } else seat.hover(o.c) }
    seat.advance(1 / 60); for (const p of seat.now.press) if (waits.has(p.name)) { late.push(t - waits.get(p.name)); waits.delete(p.name) }
    const p = ['left', 'right'].map((k) => seat.now[k].bones.cuff.p.toArray()), v = was && p.map((q, h) => q.map((x, n) => (x - was.p[h][n]) * 60)); if (v) for (const q of v) fast = Math.max(fast, Math.hypot(...q)); if (was?.v) v.forEach((q, h) => { jerky = Math.max(jerky, Math.hypot(...q.map((x, n) => (x - was.v[h][n]) * 60))) }); was = { p, v }
    const g = gap(seat.now.solid); if (g[0] < 0) bad++; if (g[0] < worst[0]) worst = [...g, t]
    if (process.env.WHY && g[0] < 0.002 && i % 6 === 0) console.log(t.toFixed(2), (g[0] * 1000).toFixed(1), g[1], g[2], seat.now.press.map((p) => p.name + p.hand[0] + p.finger).join())
  }
  console.log(name, 'gap', (worst[0] * 1000).toFixed(1), 'mm at', worst[3]?.toFixed(2), 's, pieces', worst[1], worst[2], '| frames inside', bad, '| presses', late.length, 'of', list.length, 'latest', (Math.max(0, ...late) * 1000).toFixed(0), 'ms | fastest wrist', fast.toFixed(2), 'm/s, hardest change', jerky.toFixed(0), 'm/s2'); return worst[0]
}
const show = (await import('node:module')).createRequire(import.meta.url)
show('sucrase/register/ts'); const demo = show('../../../lib/studio/groove/show.ts').presses()
let t = 1.3, row = 0; const beat = 60 / 128 < .42 ? .42 : 60 / 128, list = []
for (const p of demo) { if (p.row !== row) { row = p.row; t += beat } list.push([t, pad(p.row, p.step), beat * .8]); t += beat }
play(list, 'the beat he builds')
if (process.argv[2] === 'all') { let seed = 5; const rnd = (n) => (seed = (seed * 16807) % 2147483647) % n; for (const every of [.47, .3, .2]) play(Array.from({ length: 80 }, (_, i) => [1 + i * every, pad(rnd(4), rnd(16)), every * .8]), 'any pads, one every ' + every + ' s') }

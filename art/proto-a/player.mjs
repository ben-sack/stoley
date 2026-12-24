// Does "Play it here" bring in the service's own player? Needs the network; no account. node art/proto-a/player.mjs
import { open, PAGE, to } from './site.mjs'
await Promise.all([[0, 'Spotify'], [4, 'SoundCloud']].map(async ([n, name]) => {
  const { b, p } = await open('desk', { gl: false }), outside = new Set(); p.on('request', (r) => { const h = new URL(r.url()).host; if (h !== 'localhost:9' && h) outside.add(h) })
  await p.goto(PAGE); await to(p, '.music', -52); await p.waitForTimeout(600); const before = outside.size
  await p.locator('.list li button').nth(n).click(); await p.locator('.now .act').first().click(); await p.waitForTimeout(9000)
  console.log(name, 'outside requests before Play:', before, '| player:', await p.locator('.now-player iframe').count(), await p.locator('.now-player iframe').first().getAttribute('src').then((s) => s?.split('?')[0]).catch(() => 'none'), '| button:', await p.locator('.now .act').first().innerText(), '| hosts:', [...outside].slice(0, 4).join(' '))
  await p.screenshot({ path: `.review/player-${name}.png` }); await b.close()
}))

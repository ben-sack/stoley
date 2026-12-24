// The picture that stands in for the music stage before and without 3D, taken from the stage itself: node art/proto-a/music-still.mjs
import sharp from 'sharp'
import { open, PAGE, to } from './site.mjs'
await Promise.all([['desk', 'wide', 1600], ['phone', 'tall', 900]].map(async ([kind, name, w]) => {
  const { b, p } = await open(kind, { deviceScaleFactor: 2 }); await p.addInitScript(() => { const s = window.setTimeout; window.setTimeout = (f, t, ...a) => (t === 700 ? 0 : s(f, t, ...a)) }) // the first record stays in its sleeve
  await p.goto(PAGE); await to(p, '.music'); await p.waitForSelector('.music-stage.is-ready', { timeout: 60000 }); await p.waitForTimeout(2500)
  await p.addStyleTag({ content: 'html, body, .pa, .pa .music { background: transparent !important } .pa .music h2, .bar, .stage-still { visibility: hidden !important }' })
  const png = await p.locator('.music-stage').screenshot({ omitBackground: true }), f = `public/proto-a/stills/music-${name}.webp`, i = await sharp(png).resize({ width: w }).webp({ quality: 80, alphaQuality: 100 }).toFile(f); console.log(f, i.width, i.height, `${Math.round(i.size / 1024)} KB`); await b.close()
}))

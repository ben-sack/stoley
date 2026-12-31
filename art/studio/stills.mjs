// The stills, photographed from the page itself so that nothing jumps when the live room takes over: node art/studio/stills.mjs <address> <png folder>, then encode.mjs.
// PLAYWRIGHT=<package.json of a checkout with playwright-core>
import { createRequire } from 'module'
const { chromium } = createRequire(process.env.PLAYWRIGHT)('playwright-core'), [base, out] = process.argv.slice(2)
const browser = await chromium.launch({ headless: true, channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--mute-audio'] })
for (const [shape, width, height, scale] of [['wide', 1440, 900, 2], ['tall', 390, 844, 3]]) {
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: scale }); await page.goto(base + '/studio/lab?scroll=free')
  await page.evaluate(() => scrollTo({ top: 300, behavior: 'instant' })); await page.waitForSelector('[data-ready=true]', { timeout: 60000 })
  await page.addStyleTag({ content: 'body * { visibility: hidden !important } body .world canvas { visibility: visible !important; opacity: 1 !important }' })
  for (const [name, id, share] of [['start', '#music', .5301], ['room', '#look', 1]]) {
    await page.evaluate(([id, s]) => scrollTo({ top: document.querySelector(id).offsetTop * s, behavior: 'instant' }), [id, share]); await page.waitForTimeout(3000)
    await page.screenshot({ path: `${out}/${name}-${shape}.png` })
  }
  await page.close()
}
await browser.close()

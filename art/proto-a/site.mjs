// The front page in Chrome, straight from the production build, or from a real address with BASE=https://... SOFT=1 draws the 3D on the processor, slowly, while the graphics card is busy. No server: requests are answered from .next and public.
import { chromium } from 'playwright-core'
import { existsSync, readFileSync, statSync } from 'node:fs'
import { extname, join } from 'node:path'
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.woff2': 'font/woff2', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.mp4': 'video/mp4', '.glb': 'model/gltf-binary', '.pdf': 'application/pdf', '.json': 'application/json' }
export const PAGE = (process.env.BASE ?? 'http://localhost:9') + '/'
export const sizes = { desk: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 }, phone: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true } }
export async function open(kind = 'desk', { gl = true, ...more } = {}) {
  const b = await chromium.launch({ channel: 'chrome', headless: true, args: process.env.SOFT ? ['--disable-gpu', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] : gl ? ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] : ['--disable-gpu', '--disable-3d-apis'] })
  const c = await b.newContext({ ...sizes[kind], ...more }), log = [], sent = []
  await c.route('http://localhost:9/**', async (route) => {
    const u = new URL(route.request().url()), p = decodeURIComponent(u.pathname)
    const f = p === '/icon.png' ? 'app/icon.png' : p === '/' ? '.next/server/app/index.html' : p.startsWith('/_next/') ? p.replace('/_next/', '.next/') : join('public', p)
    if (!existsSync(f) || !statSync(f).isFile()) { log.push(`404 ${p}`); return route.fulfill({ status: 404, body: '' }) }
    const body = readFileSync(f), type = types[extname(f)] ?? 'application/octet-stream', range = /bytes=(\d+)-(\d*)/.exec(route.request().headers().range ?? '')
    sent.push([p, body.length])
    if (range) { const a = +range[1], z = range[2] ? +range[2] : body.length - 1; return route.fulfill({ status: 206, headers: { 'content-type': type, 'accept-ranges': 'bytes', 'content-range': `bytes ${a}-${z}/${body.length}` }, body: body.subarray(a, z + 1) }) }
    return route.fulfill({ status: 200, headers: { 'content-type': type, 'accept-ranges': 'bytes' }, body })
  })
  const p = await c.newPage()
  p.on('console', (m) => { if (['error', 'warning'].includes(m.type())) log.push(`${m.type()} ${m.text().slice(0, 300)}`) }); p.on('pageerror', (e) => log.push(`page ${e.message.slice(0, 300)}`))
  return { b, c, p, log, sent }
}
export const to = async (p, sel, dy = 0) => { await p.evaluate(([s, d]) => { document.documentElement.style.scrollBehavior = 'auto'; const e = document.querySelector(s); scrollTo(0, e.getBoundingClientRect().top + scrollY + d) }, [sel, dy]) }

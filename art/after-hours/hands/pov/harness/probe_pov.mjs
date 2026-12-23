// Looks at one moment with and without moving shadows, and lists what the shadow patch reached. node probe_pov.mjs <port> <new folder> <time>
import fs from 'fs'
import { open } from './pov_browser.mjs'
const [port, out, t] = process.argv.slice(2); fs.mkdirSync(out); const s = await open({ base: `http://localhost:${port}` }); await s.seek(+t)
console.log(await s.page.evaluate(() => { const { rig, THREE } = window.__pov; let top = rig.root; while (top.parent) top = top.parent; const l = [], g = {}
  top.traverse((o) => { if (o.isMesh && /static/.test(o.name + (o.parent?.name ?? ''))) { const k = (o.parent?.name ?? '') + '/' + o.name.replace(/_\d+$/, '') + ' ' + o.receiveShadow; g[k] = (g[k] ?? 0) + 1 } if (o.isLight) l.push([o.type, o.position.toArray().map((x) => +x.toFixed(2)), o.intensity, o.castShadow]) })
  return JSON.stringify({ patched: window.__povShadows, g, l }) }))
await s.page.screenshot({ path: `${out}/with.png` })
await s.page.evaluate(() => { for (const a of ['left', 'right']) window.__pov.rig[a].mesh.castShadow = false }); await s.seek(+t); await s.page.screenshot({ path: `${out}/without.png` }); await s.browser.close(); console.log([...new Set(s.log)])

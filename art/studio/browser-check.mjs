// Loads the packed models of art/studio/export in a headless browser, as the site would, and photographs them.
//   MODULES=<node_modules with three and playwright-core> node art/studio/browser-check.mjs <out dir> [piece ...]
import { createServer } from 'http'; import { readFile, mkdir, writeFile, readdir } from 'fs/promises'; import { createRequire } from 'module'; import path from 'path'
const M = process.env.MODULES, HERE = path.dirname(new URL(import.meta.url).pathname), OUT = path.resolve(process.argv[2]); await mkdir(OUT, { recursive: true })
const names = process.argv.slice(3).length ? process.argv.slice(3) : (await readdir(HERE + '/export')).filter((f) => f.endsWith('.glb')).map((f) => f.slice(0, -4))
const page = `<!doctype html><body style="margin:0"><script type="importmap">{"imports":{"three":"/m/three/build/three.module.js","three/addons/":"/m/three/examples/jsm/"}}</script><script type="module">
import * as T from 'three'; import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'; import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'; import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
const r = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.setSize(1000, 700); r.toneMapping = T.ACESFilmicToneMapping; document.body.append(r.domElement)
const s = new T.Scene(); s.background = new T.Color('#b9bab8'); s.environment = new T.PMREMGenerator(r).fromScene(new RoomEnvironment(), .04).texture; s.environmentIntensity = .7
const sun = new T.DirectionalLight('#fff', 2); sun.position.set(-2, 3, 2.5); s.add(sun); const cam = new T.PerspectiveCamera(28, 1000 / 700, .01, 50); let root
window.load = async (n) => { if (root) s.remove(root); const g = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/export/' + n + '.glb'); root = g.scene; root.traverse((o) => { if (/^record_/.test(o.name) && o.name !== 'record_test-loop-a') o.visible = false }); s.add(root); root.updateWorldMatrix(true, true)
  const nodes = []; root.traverse((o) => { if (o.name) nodes.push(o.name) }); window.box = new T.Box3().setFromObject(root); return nodes }
window.shot = (dir, zoom = 1) => { const c = box.getCenter(new T.Vector3()), l = box.getSize(new T.Vector3()).length(); cam.position.copy(c).addScaledVector(new T.Vector3(...dir).normalize(), l * 2.1 / zoom); cam.lookAt(c); r.render(s, cam); return { triangles: r.info.render.triangles, calls: r.info.render.calls } }
// optional close look: aim at a node, d metres away, under another tone mapping or in the dark
window.near = (node, dir, d, tone, dark) => { const o = root.getObjectByName(node), c = new T.Box3().setFromObject(o).getCenter(new T.Vector3()); r.toneMapping = T[tone]; s.background = new T.Color(dark ? '#17120f' : '#b9bab8'); s.environmentIntensity = dark ? .08 : .7; sun.intensity = dark ? .15 : 2; cam.near = d / 20; cam.updateProjectionMatrix(); cam.position.copy(c).addScaledVector(new T.Vector3(...dir).normalize(), d); cam.lookAt(c); r.render(s, cam) }
window.looks = (steps) => { const L = root.getObjectByName('stoley01').userData.looks; root.traverse((o) => { const m = o.isMesh && /^pad_([0-3])_([0-9]+)/.exec(o.name || o.parent.name); if (!m) return; const k = steps[+m[1]].includes(+m[2]) ? (+m[2] === 4 ? 'playing' : 'on') : 'off'; o.material = o.material.clone(); o.material.color.setRGB(...L[k].color); o.material.emissive.setRGB(...L[k].emissive); o.material.emissiveIntensity = L[k].intensity }) }
window.ready = true</script>`
const type = { '.js': 'text/javascript', '.glb': 'model/gltf-binary' }
const server = createServer(async (q, a) => { try { const u = q.url.split('?')[0]; if (u === '/favicon.ico') return a.writeHead(204).end(); if (u === '/') return a.setHeader('content-type', 'text/html').end(page); const f = u.startsWith('/m/') ? path.join(M, u.slice(3)) : path.join(HERE, u); a.setHeader('content-type', type[path.extname(f)] || 'application/octet-stream').end(await readFile(f)) } catch { a.writeHead(404).end() } })
await new Promise((ok) => server.listen(3155, '127.0.0.1', ok))
const { chromium } = createRequire(M + '/x.js')('playwright-core'), b = await chromium.launch({ headless: true, channel: 'chrome' }), report = {}, errors = []
try {
  const p = await b.newPage({ viewport: { width: 1000, height: 700 } }); p.on('pageerror', (e) => errors.push(String(e))); p.on('console', (m) => ['error', 'warning'].includes(m.type()) && errors.push(m.text()))
  await p.goto('http://127.0.0.1:3155/'); await p.waitForFunction('window.ready', null, { timeout: 20000 })
  for (const n of names) { const nodes = await p.evaluate((n) => load(n), n); let c; for (const [k, d] of Object.entries({ quarter: [-.7, .75, 1], front: [0, .12, 1] })) { c = await p.evaluate((d) => shot(d), d); await p.screenshot({ path: `${OUT}/${n}-${k}.png` }) } report[n] = { ...c, nodes: nodes.length, names: nodes } }
  const look = async (n, file, ...a) => { if (!names.includes(n)) return; await p.evaluate((n) => load(n), n); if (n === 'stoley01') await p.evaluate(() => looks([[0, 4, 8, 12], [2, 6, 10, 14, 15], [4, 12], [0, 3, 7, 10, 14]])); await p.evaluate((a) => near(...a), a); await p.screenshot({ path: `${OUT}/${file}.png` }) }
  for (const t of ['ACESFilmicToneMapping', 'AgXToneMapping', 'NeutralToneMapping']) await look('neon', 'neon-dark-' + t.slice(0, 3), 'neon_glass_mesh', [-.2, .05, 1], 2.4, t, true)
  await look('deck', 'deck-near', 'tt_platter', [.2, .9, 1], .75, 'AgXToneMapping', false); await look('stoley01', 'stoley01-near', 'stoley01', [-.5, .75, 1], 1.0, 'AgXToneMapping', false); await look('stoley01', 'stoley01-dark', 'stoley01', [-.5, .75, 1], 1.0, 'AgXToneMapping', true)
} finally { await b.close(); server.close() }
await writeFile(OUT + '/browser.json', JSON.stringify({ report, errors }, null, 1)); for (const n in report) console.log(n, report[n].triangles, 'triangles', report[n].calls, 'calls', report[n].nodes, 'nodes'); console.log('errors:', errors)

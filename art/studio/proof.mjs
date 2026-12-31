// The exported room in a real browser, without a window or a server: every file comes from disk. For looking at beside the still from the same camera.
//   STUDIO_NODE=<a checkout with node_modules> node art/studio/proof.mjs <scene.json> <folder that stands for /studio> <out folder> <night|day|dark>:<view>:<wide|tall>[,...] [width] [contrast] [exposure factor]
// `dark` is the night with the neon switched off. The light is applied by the live site's own useBakedLight and pureGlow, taken from the source as it is.
import { createRequire, stripTypeScriptTypes } from 'module'
import { pathToFileURL } from 'url'
import fs from 'fs'
import path from 'path'
const base = path.resolve(process.env.STUDIO_NODE || '.'), need = createRequire(path.join(base, 'package.json')), { chromium } = (await import(pathToFileURL(need.resolve('playwright-core')).href)).default
const [sceneFile, folder, out, shots, W = '1600', contrast = '1', gain = '1'] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true })
const repo = path.resolve(import.meta.dirname, '../..'), type = { '.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.webp': 'image/webp', '.avif': 'image/avif', '.glb': 'model/gltf-binary', '.jpg': 'image/jpeg' }

const PAGE = `<!doctype html><style>body{margin:0;background:#000}</style><script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/":"/three/"}}</script><script type="module">
import * as T from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { useBakedLight, pureGlow } from '/materials.js'
window.shoot = async (mode, view, shape, w, contrast, gain) => {
  const S = await (await fetch('/scene.json')).json(), day = mode === 'day', key = day ? 'day' : 'night', h = Math.round(w / S.aspect[shape]), gl = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true })
  const pars = T.ShaderChunk.tonemapping_pars_fragment, from = pars.indexOf('vec3 AgXToneMapping'), agx = pars.slice(from, pars.indexOf('\\n}', from) + 2), line = 'color = ( color - AgxMinEv ) / ( AgxMaxEv - AgxMinEv );'
  if (!agx.includes(line) || !agx.includes('vec3( 2.2 )')) throw Error('three.js has changed its AgX')
  T.ShaderChunk.tonemapping_pars_fragment = pars.replace('vec3 CustomToneMapping( vec3 color ) { return color; }', () => agx.replace('AgXToneMapping', 'CustomToneMapping').replace(line, line + ' color = ( color - ' + S.tone.pivot.toFixed(5) + ' ) * ' + (S.tone.contrast * contrast).toFixed(4) + ' + ' + S.tone.pivot.toFixed(5) + ';').replace('vec3( 2.2 )', 'vec3( ' + S.tone.gamma.toFixed(2) + ' )'))
  gl.setSize(w, h); gl.toneMapping = T.CustomToneMapping; gl.toneMappingExposure = S.tone.exposure[key] * gain; gl.shadowMap.enabled = true; document.body.replaceChildren(gl.domElement)
  const scene = new T.Scene(), c = S.cameras[view][shape], cam = new T.PerspectiveCamera(c.fov, w / h, .018, 80); cam.position.fromArray(c.position); cam.lookAt(...c.target)
  const env = await new RGBELoader().loadAsync(S.reflections[key].url); env.mapping = T.EquirectangularReflectionMapping; scene.environment = env
  for (const d of S.lamps[key]) {
    if (d.bakedOnly) continue
    const l = d.type === 'directional' ? new T.DirectionalLight(new T.Color(...d.color), d.intensity) : d.type === 'spot' ? new T.SpotLight(new T.Color(...d.color), d.intensity, 0, d.angle, d.penumbra) : new T.PointLight(new T.Color(...d.color), d.intensity)
    l.position.fromArray(d.position); if (d.target) { l.target.position.fromArray(d.target); scene.add(l.target) } scene.add(l)
  }
  const tl = new T.TextureLoader(), map = async (m) => { const t = await tl.loadAsync(m.url); t.flipY = false; t.colorSpace = T.SRGBColorSpace; t.channel = 1; t.generateMipmaps = false; t.minFilter = T.LinearFilter; return t }
  const lit = {}; await Promise.all(Object.entries(S.lightmaps).map(async ([g, e]) => { lit[g] = [await map(e[key]), e[key].scale, mode === 'night' && e.neon ? await map(e.neon) : null, e.neon?.scale] }))
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), root = new T.Group(); scene.add(root)
  await Promise.all(Object.entries(S.files).map(async ([id, f]) => { const model = (await loader.loadAsync(f.url)).scene
    for (const name of id === 'monitor' ? ['monitor_l', 'monitor_r'] : [id]) { const m = name === 'monitor_r' ? model.clone() : model, p = S.placements[name]; if (p) { m.position.fromArray(p.position); m.quaternion.fromArray(p.quaternion) } m.name = 'file_' + name; root.add(m) } }))
  for (const g in lit) { const part = root.getObjectByName({ deck: 'static_deck', crt: 'static_tv' }[g] ?? (g.startsWith('monitor') ? 'file_' + g : 'room_' + g)); if (!part) throw Error('no mesh for ' + g)
    part.traverse((o) => { if (!o.isMesh || !o.geometry.attributes.uv1) return; const m = o.material = o.material.clone(), [a, k, b, kb] = lit[g]; useBakedLight(m, a, k, .28)
      if (b) { const was = m.onBeforeCompile, id = m.customProgramCacheKey(); m.onBeforeCompile = (s, r) => { was.call(m, s, r); s.uniforms.sGlow = { value: b }; s.uniforms.sScale = { value: kb * Math.PI }; s.fragmentShader = 'uniform sampler2D sGlow; uniform float sScale;\\n' + s.fragmentShader.replace('ahLum = dot( lightMapIrradiance', 'lightMapIrradiance += texture2D( sGlow, vLightMapUv ).rgb * sScale; ahLum = dot( lightMapIrradiance') }; m.customProgramCacheKey = () => id + '+glow' } }) }
  const jobs = []
  S.hide?.forEach((n) => { root.getObjectByName(n).visible = false }); root.traverse((o) => { if (!o.isMesh) return; const m = o.material; for (const k of ['map', 'normalMap', 'roughnessMap']) if (m[k] && !m.name.endsWith('_palette')) m[k].anisotropy = 8
    if (m.name === 'neon_glass') mode === 'dark' ? m.emissive.set(0) : pureGlow(m)
    if (m.name === 'room_glass') { m.transparent = true; m.depthWrite = false; m.opacity = .08 }
    if (o.name === 'outside' && day) jobs.push(tl.loadAsync(S.outside.day.url).then((t) => { t.flipY = false; t.colorSpace = T.SRGBColorSpace; m.emissiveMap = t; m.emissiveIntensity = S.outside.day.strength }))
    if (o.name === 'tv_screen') jobs.push(tl.loadAsync('/poster').then((t) => { t.colorSpace = T.SRGBColorSpace; t.flipY = false; o.material = new T.MeshBasicMaterial({ map: t, toneMapped: false }) })) })
  await Promise.all(jobs); gl.info.autoReset = false; gl.render(scene, cam); const info = { calls: gl.info.render.calls, triangles: gl.info.render.triangles, textures: gl.info.memory.textures, w, h }
  window.S = { scene, cam, gl, root, T }; return { info, png: gl.domElement.toDataURL('image/png') }
}
window.ready = true</script>`

const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] })
try {
  await Promise.all(shots.split(',').map(async (shot) => {
    const page = await browser.newPage({ viewport: { width: 800, height: 600 } }), [mode, view, shape] = shot.split(':'), bad = []
    page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) bad.push(m.text().slice(0, 300)) }); page.on('pageerror', (e) => bad.push(String(e).slice(0, 300)))
    await page.route('**/*', async (r) => {
      const p = new URL(r.request().url()).pathname, send = (body, ext) => r.fulfill({ body, contentType: type[ext] || 'application/octet-stream' })
      if (p === '/') return send(PAGE, '.html')
      if (p === '/materials.js') return send(stripTypeScriptTypes(fs.readFileSync(path.join(repo, 'components/after-hours/zones/materials.ts'), 'utf8')), '.js')
      const f = p === '/scene.json' ? path.resolve(sceneFile) : p === '/poster' ? process.env.STUDIO_POSTER || '' : p.startsWith('/three/') ? path.join(base, 'node_modules', p) : p.startsWith('/studio/') ? path.join(path.resolve(folder), p.slice(8)) : ''
      return f && fs.existsSync(f) ? send(fs.readFileSync(f), path.extname(f)) : r.fulfill({ status: 404, body: '' })
    })
    await page.goto('http://studio.test/'); await page.waitForFunction('window.ready', null, { timeout: 30000 })
    const w = shape === 'tall' ? Math.round(+W * .4621) : +W, { info, png } = await page.evaluate((a) => window.shoot(...a), [mode, view, shape, w, +contrast, +gain])
    fs.writeFileSync(path.join(out, `web-${mode}-${view}-${shape}.png`), Buffer.from(png.split(',')[1], 'base64')); console.log(shot, JSON.stringify(info), bad.length ? '\n  ' + [...new Set(bad)].join('\n  ') : ''); await page.close()
  }))
} finally { await browser.close() }

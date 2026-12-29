import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'

export const OBJECTS = '/proto-a/objects/'
export const clamp = THREE.MathUtils.clamp, damp = THREE.MathUtils.damp, lerp = THREE.MathUtils.lerp
export const ease = (t: number, a = 0, b = 1) => { const p = clamp((t - a) / (b - a), 0, 1); return p * p * (3 - 2 * p) }
export const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches

const bitmaps = typeof createImageBitmap === 'function' && !/^((?!chrome|android).)*safari/i.test(navigator.userAgent) // Safari turns some bitmaps the wrong way up
/** A picture as a texture. Unpacked off the main thread where the browser can. */
export async function picture(url: string, { flip = true, srgb = false } = {}) {
  let t: THREE.Texture
  if (bitmaps) { t = new THREE.Texture(await new THREE.ImageBitmapLoader().setOptions({ imageOrientation: flip ? 'flipY' : 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }).loadAsync(url)); t.flipY = false; t.needsUpdate = true }
  else { t = await new THREE.TextureLoader().loadAsync(url); t.flipY = flip }
  if (srgb) t.colorSpace = THREE.SRGBColorSpace
  return t
}
/** Lets the page draw a frame before the next piece of work. */
export const breathe = () => new Promise<void>((ok) => { const go = () => { clearTimeout(late); setTimeout(ok) }, late = setTimeout(ok, 120); requestAnimationFrame(go) })

/** A transparent canvas that lies in the page and scrolls with it. It draws only while it is on screen and something moves. */
export class Stage {
  renderer: THREE.WebGLRenderer
  scene = new THREE.Scene()
  camera = new THREE.PerspectiveCamera(22, 1, 0.05, 50)
  width = 1; height = 1
  private raf = 0; private last = 0; private busy = 0; private seen = false; private ended = false; private live = false
  private offs: (() => void)[] = []
  /** Return true while something still moves. */
  update: (dt: number, time: number) => boolean = () => false
  fit: (w: number, h: number) => void = () => {}

  constructor(public canvas: HTMLCanvasElement, options: { tone?: boolean; dpr?: number } = {}) {
    this.renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' })
    this.renderer.toneMapping = options.tone === false ? THREE.NoToneMapping : THREE.NeutralToneMapping
    this.renderer.setClearColor(0, 0)
    const box = canvas.parentElement!, dpr = Math.min(devicePixelRatio || 1, options.dpr ?? 2)
    const size = (force = false) => {
      if (!this.live) return
      const w = box.clientWidth, h = box.clientHeight
      if (!w || !h || (!force && w === this.width && h === this.height)) return
      this.width = w; this.height = h
      this.renderer.setPixelRatio(dpr); this.renderer.setSize(w, h, false)
      this.camera.aspect = w / h; this.fit(w, h); this.camera.updateProjectionMatrix()
      this.draw()
    }
    const ro = new ResizeObserver(() => size()); ro.observe(box); this.offs.push(() => ro.disconnect())
    const io = new IntersectionObserver(([e]) => { this.seen = e.isIntersecting; if (this.seen) this.wake() }, { rootMargin: '80px' }); io.observe(box); this.offs.push(() => io.disconnect())
    this.resize = () => size(true)
  }
  /** Call once everything is loaded: `fit` was not there yet when the size was first known. */
  resize: () => void
  /** Pictures to the card one by one, then the shaders, each in its own frame, so that scrolling never waits. Then the first drawing. */
  async start() {
    const all = new Set<THREE.Texture>(), note = (v: unknown) => { if (v instanceof THREE.Texture && !(v instanceof THREE.CubeTexture) && v !== this.scene.environment && v.image) all.add(v) }
    this.scene.traverse((o) => { const m = (o as THREE.Mesh).material; for (const x of m ? [m].flat() : []) { Object.values(x).forEach(note); Object.values((x as THREE.ShaderMaterial).uniforms ?? {}).forEach((u) => note(u.value)) } })
    let t = performance.now()
    for (const x of Array.from(all)) { if (this.ended) return; this.renderer.initTexture(x); if (performance.now() - t > 4) { await breathe(); t = performance.now() } }
    await breathe(); await this.renderer.compileAsync(this.scene, this.camera); await breathe()
    if (this.ended) return
    this.live = true; this.resize(); this.wake()
  }
  own(f: () => void) { this.offs.push(f) }
  /** Keep drawing for at least this long. */
  wake = (seconds = 0.4) => {
    this.busy = Math.max(this.busy, seconds)
    if (!this.raf && this.live && this.seen && !this.ended) { const now = performance.now(); if (now - this.last > 100) this.last = now; this.raf = requestAnimationFrame(this.tick) }
  }
  private tick = (now: number) => {
    this.raf = 0
    if (now - this.last < 13) { this.raf = requestAnimationFrame(this.tick); return } // 60 a second is enough on a 120 Hz screen
    const dt = Math.min((now - this.last) / 1000, 0.05); this.last = now
    this.busy -= dt
    const moving = this.update(dt, now / 1000)
    this.renderer.render(this.scene, this.camera)
    if ((moving || this.busy > 0) && this.seen && !this.ended) this.raf = requestAnimationFrame(this.tick)
  }
  draw() { if (this.live && !this.ended && !this.raf) { this.update(0, performance.now() / 1000); this.renderer.render(this.scene, this.camera) } }
  end() {
    this.ended = true; cancelAnimationFrame(this.raf); this.offs.forEach((f) => f())
    this.scene.traverse((o) => { const m = o as THREE.Mesh; m.geometry?.dispose(); for (const x of m.material ? [m.material].flat() : []) { for (const v of Object.values(x)) if (v instanceof THREE.Texture) v.dispose(); x.dispose() } })
    this.scene.environment?.dispose(); this.renderer.dispose(); this.renderer.forceContextLoss()
  }
}

/** The light on every object of the page: one large window up on the left, a weaker one on the right, and the colour of the page from below. Made here, so nothing is downloaded. */
export function daylight(stage: Stage, page: string, level = 1) {
  const s = new THREE.Scene(), pm = new THREE.PMREMGenerator(stage.renderer)
  const card = (w: number, h: number, x: number, y: number, z: number, k: number, c = '#fff') => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m)
  }
  s.background = new THREE.Color('#fff').multiplyScalar(0.34 * level)
  card(7, 4.5, -6, 6.5, 3, 5.2 * level, '#fff6e8'); card(2.2, 6, 7.5, 3, 2.5, 2.4 * level, '#eaf0ff'); card(5, 1.2, 0, 4.5, -7, 3 * level); card(30, 30, 0, -4, 0, 0.55 * level, page)
  stage.scene.environment = pm.fromScene(s, 0.02).texture; pm.dispose()
  const key = new THREE.DirectionalLight('#fff3e2', 2.1 * level); key.position.set(-1.3, 2.6, 1.45)
  return key
}

/** A model whose materials get their pictures by name. */
export async function load(name: string, stage: Stage) {
  const aniso = Math.min(8, stage.renderer.capabilities.getMaxAnisotropy())
  const tex = (n: string, srgb: boolean, repeat = false) => picture(OBJECTS + n, { flip: false, srgb }).then((t) => { t.anisotropy = aniso; if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping; return t })
  const [gltf, ao, wood, woodNor] = await Promise.all([new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(`${OBJECTS}${name}.glb`), tex(`${name}-ao.webp`, false), tex('walnut.webp', true, true), tex('walnut-nor.webp', false, true)])
  ao.channel = 1
  gltf.scene.traverse((o) => {
    const m = o as THREE.Mesh; if (!m.isMesh) return
    const mat = m.material as THREE.MeshStandardMaterial
    if (m.geometry.getAttribute('uv1')) { mat.aoMap = ao; mat.aoMapIntensity = 1 }
    if (mat.name.startsWith('walnut')) { mat.map = wood; mat.normalMap = woodNor; mat.normalScale.set(0.5, 0.5); mat.color.multiplyScalar(1.7); mat.roughness = 0.46 }
    mat.needsUpdate = true
  })
  return gltf.scene
}

/** The shadow an object leaves on the page, from Cycles, `size` metres across. */
export async function pageShadow(name: string, size: number, strength: number) {
  const map = await picture(`${OBJECTS}${name}.webp`)
  const m = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.MeshBasicMaterial({ map, color: '#150800', transparent: true, opacity: strength, depthWrite: false, toneMapped: false }))
  m.rotation.x = -Math.PI / 2; m.position.y = 0.0004; m.renderOrder = -2
  return m
}

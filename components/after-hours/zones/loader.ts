import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { SHARED_TEXTURES } from '@/lib/after-hours/scene-manifest'
import type { LoadedZone, ZoneDef, ZoneId, ZoneState, ZoneStates, ZoneStore } from '@/lib/after-hours/zones/types'
import { behindWall, pureGlow, useBakedLight } from './materials'

/** Written by art/after-hours/externalize.mjs into the glTF material's extras. */
interface SharedMaps { map?: string; normalMap?: string; armMap?: string; normalScale?: number }

const free = (t: THREE.Texture) => { t.dispose(); const i = t.image as { close?: () => void } | undefined; if (typeof i?.close === 'function') i.close() }

/** Textures that several zones use. Each is loaded once and freed when the last zone using it goes. */
class SharedTextures {
  private held = new Map<string, { users: number; texture: Promise<THREE.Texture> }>()
  private loader = new THREE.ImageBitmapLoader().setOptions({ colorSpaceConversion: 'none' })
  constructor(private aniso: number) {}

  acquire(name: string, srgb: boolean): Promise<THREE.Texture> {
    let h = this.held.get(name)
    if (!h) {
      const texture = this.loader.loadAsync(`${SHARED_TEXTURES}${name}.webp`).then((image) => {
        const t = new THREE.Texture(image as unknown as HTMLImageElement)
        t.name = name; t.flipY = false; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = this.aniso
        if (srgb) t.colorSpace = THREE.SRGBColorSpace
        t.needsUpdate = true
        return t
      })
      h = { users: 0, texture }
      this.held.set(name, h)
    }
    h.users++
    return h.texture
  }

  release(name: string) {
    const h = this.held.get(name)
    if (!h || --h.users > 0) return
    this.held.delete(name)
    h.texture.then(free, () => {})
  }
}

/** What one load holds on the graphics card. It can be ended at any moment: what is there is freed at once, and what still arrives as it comes. */
class Held {
  private offs: (() => void)[] = []
  ended = false
  own = (f: () => void) => { if (this.ended) f(); else this.offs.push(f) }
  end = () => { if (this.ended) return; this.ended = true; const o = this.offs; this.offs = []; o.forEach((f) => f()) }
}

/** `alive` is called whenever something of it arrives. */
async function loadZone(def: ZoneDef, shared: SharedTextures, aniso: number, alive: () => void, held: Held): Promise<LoadedZone> {
  const own = held.own, dispose = held.end
  const image = async (url: string) => {
    const t = await new THREE.TextureLoader().loadAsync(url)
    own(() => free(t)); alive()
    t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = aniso; t.needsUpdate = true
    return t
  }
  const images = async (urls: [string, string][]) => Object.fromEntries(await Promise.all(urls.map(async ([k, u]) => [k, await image(u)] as const)))

  try {
    const model = async () => {
      const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(def.data.model, alive)
      const sources = new Set<THREE.MeshStandardMaterial>()
      gltf.scene.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { own(() => m.geometry.dispose()); sources.add(m.material as THREE.MeshStandardMaterial) } })
      const embedded = new Set<THREE.Texture>()
      sources.forEach((s) => { own(() => s.dispose()); Object.values(s).forEach((v) => { if (v instanceof THREE.Texture) embedded.add(v) }) })
      embedded.forEach((t) => own(() => free(t)))
      // Scanned textures live outside the model: put them back on the material they came from.
      await Promise.all(Array.from(sources).map(async (s) => {
        const names = s.userData.sharedMaps as SharedMaps | undefined
        if (!names) return
        const take = (n: string | undefined, srgb = false) => { if (!n) return null; const t = shared.acquire(n, srgb); own(() => shared.release(n)); t.then(alive, () => {}); return t }
        const [map, normal, arm] = await Promise.all([take(names.map, true), take(names.normalMap), take(names.armMap)])
        if (map) s.map = map
        if (normal) { const k = names.normalScale ?? 1; s.normalMap = normal; s.normalScale.set(k, k * Math.sign(s.normalScale.y)) } // the loader has already set the y sign
        if (arm) s.roughnessMap = s.metalnessMap = arm
      }))
      return gltf.scene as THREE.Group
    }
    // The first failure ends it: another part may never answer. own() frees whatever still arrives afterwards.
    const [root, lightmaps, textures] = await Promise.all([model(), images(Object.entries(def.data.lightmaps).map(([g, l]) => [g, l.path])), images(Object.entries(def.textures ?? {}))])
    Object.values(lightmaps).forEach((t) => { t.channel = 1; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter })

    const made = new Map<string, THREE.Material>()
    root.traverse((o) => {
      const m = o as THREE.Mesh
      if (!m.isMesh) return
      const src = m.material as THREE.MeshStandardMaterial
      let group: string | null = null
      for (let p: THREE.Object3D | null = m; p && !group; p = p.parent) group = Object.keys(lightmaps).find((g) => p!.name.startsWith(`static_${g}`)) ?? null
      const key = `${src.name}:${group}:${def.materialKey?.(src, m) ?? ''}`
      let mat = made.get(key)
      if (!mat) {
        mat = def.material?.(src, m, textures) ?? src.clone()
        const c = mat as THREE.MeshStandardMaterial
        if (src.name !== 'vinyl') for (const t of [c.map, c.normalMap, c.roughnessMap]) if (t) t.anisotropy = aniso // vinyl keeps the v0.2 look
        if (group) useBakedLight(c, lightmaps[group], def.data.lightmaps[group].scale, def.gloss?.[src.name])
        if (c.transparent && !def.blend?.includes(src.name)) { c.transparent = false; c.alphaTest = 0.5 }
        if (def.behindWall) behindWall(c)
        if (def.pureGlow?.includes(src.name)) pureGlow(c)
        made.set(key, c); own(() => c.dispose())
      }
      m.material = mat
      if (!group) m.castShadow = m.receiveShadow = true
    })
    const node = (n: string) => { const o = root.getObjectByName(n); if (!o) throw new Error(`Zone ${def.id}: node missing: ${n}`); return o }
    def.nodes?.forEach(node)
    own(() => root.removeFromParent())
    return { id: def.id, root, node, textures, material: (n) => Array.from(made).find(([k]) => k.startsWith(`${n}:`))?.[1], dispose }
  } catch (e) { dispose(); throw e }
}

/** Loads zones on demand and reports their state. One per canvas, because textures belong to its WebGL context. */
export class ZoneManager implements ZoneStore {
  private states: ZoneStates = {}
  private tokens: Partial<Record<ZoneId, number>> = {}
  private listeners = new Set<() => void>()
  private shared: SharedTextures
  private aniso: number
  private loads: Partial<Record<ZoneId, { held: Held; done: Promise<void> }>> = {}
  private counts: Partial<Record<ZoneId, number>> = {}
  /** Go up whenever something arrives, for one zone and for all, so that a dead download can be told from a slow one. */
  arrived = (id: ZoneId) => this.counts[id] ?? 0
  total = 0

  constructor(gl: THREE.WebGLRenderer, private defs: Record<ZoneId, ZoneDef>) {
    this.aniso = Math.min(8, gl.capabilities.getMaxAnisotropy())
    this.shared = new SharedTextures(this.aniso)
  }

  get = () => this.states
  subscribe = (fn: () => void) => { this.listeners.add(fn); return () => { this.listeners.delete(fn) } }
  private set(id: ZoneId, s: ZoneState | undefined) {
    const next = { ...this.states }
    if (s) next[id] = s; else delete next[id]
    this.states = next; this.listeners.forEach((l) => l())
  }

  /** The zone it stands in, and what that one stands in, that has failed. */
  private lost(id: ZoneId): ZoneId | null {
    for (let room = this.defs[id].within; room; room = this.defs[room].within) if (this.states[room]?.status === 'error') return room
    return null
  }

  /** Resolves when the zone is there or has failed, for everybody who asks while it is under way. */
  load = (id: ZoneId): Promise<void> => {
    const now = this.states[id]?.status
    if (now === 'ready') return Promise.resolve()
    if (now === 'loading') return this.loads[id]!.done
    const lost = this.lost(id)
    if (lost) { this.fail(id, new Error(`${lost} is missing`)); return Promise.resolve() }
    const token = (this.tokens[id] = (this.tokens[id] ?? 0) + 1), held = new Held()
    this.counts[id] = 0
    const alive = () => { this.total++; if (!held.ended) this.counts[id]!++ }
    let settle = () => {}
    this.loads[id] = { held, done: new Promise((f) => { settle = f }) }
    held.own(settle) // ended early counts as settled
    this.set(id, { status: 'loading' })
    void loadZone(this.defs[id], this.shared, this.aniso, alive, held).then((zone) => { if (token === this.tokens[id]) this.set(id, { status: 'ready', zone }) },
      (e) => { if (token === this.tokens[id]) this.fail(id, e instanceof Error ? e : new Error(String(e))) }).then(settle)
    return this.loads[id]!.done
  }

  dispose = (id: ZoneId) => this.end(id, undefined)
  fail = (id: ZoneId, error: Error) => {
    console.warn(`Zone ${id} left out:`, error.message)
    this.end(id, { status: 'error', error })
    // what stands in it would hang in the air
    for (const o of Object.keys(this.states) as ZoneId[]) if (this.states[o]?.status !== 'error' && this.lost(o)) this.fail(o, new Error(`${id} is missing`))
  }
  disposeAll = () => (Object.keys(this.states) as ZoneId[]).forEach(this.dispose)

  private end(id: ZoneId, s: ZoneState | undefined) {
    this.tokens[id] = (this.tokens[id] ?? 0) + 1
    this.set(id, s)
    this.loads[id]?.held.end() // the finished zone, or whatever a load under way has brought so far
    delete this.loads[id]
  }
}

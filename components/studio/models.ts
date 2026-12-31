import * as T from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { vinyl } from '@/components/after-hours/zones/materials'
import { SLEEVE_IDS } from '@/lib/after-hours/content'
import type { Session } from '@/lib/studio/session'
import { lighting } from './lighting'
import { weather } from './weather'
import pages from '@/lib/studio/pages.json'

// The tall opening clip has its stage near the top; studio.css crops the same.
const TALL = 70 / 1350

// Deck exports keep the records but omit the five open jackets. The live
// grip expects 315 mm board, with a 3.6 mm slot opening on the right.
function jacket() {
  const panels = [
    ...[-.0021, .0021].map(z => new T.BoxGeometry(.315, .315, .0006).translate(0, .1575, z)),
    ...[.0003, .3147].map(y => new T.BoxGeometry(.315, .0006, .0036).translate(0, y, 0)),
    new T.BoxGeometry(.0006, .3138, .0036).translate(-.1572, .1575, 0),
  ]
  const card = mergeGeometries(panels)
  panels.forEach(g => g.dispose())
  return card
}

// Phones show less of each picture but from closer by. Only one that is
// short of memory, or on a thin line, gets the smaller files.
function modest() {
  const n = navigator as Navigator & { deviceMemory?: number; connection?: { saveData?: boolean; effectiveType?: string } }
  if (n.connection?.saveData || /2g|3g/.test(n.connection?.effectiveType ?? '')) return true
  return innerWidth < 900 && ((n.deviceMemory ?? 8) < 4 || n.hardwareConcurrency < 6)
}

export function loadStudio({ scene, video, progress }: Session) {
  const root = new T.Group()
  const files = new T.LoadingManager()
  files.onProgress = (_, done, all) => progress(done / Math.max(all, 30))
  const loader = new GLTFLoader(files).setMeshoptDecoder(MeshoptDecoder)
  const resources = new Set<{ dispose(): void }>()
  let closed = false
  const free = (r: { dispose(): void }) => {
    r.dispose()
    if (r instanceof T.Texture && r.image?.close) r.image.close()
  }
  const track = <A extends { dispose(): void }>(r: A) => {
    if (closed) free(r)
    else resources.add(r)
    return r
  }
  // A responsive picture's CSS width differs from its decoded pixel width,
  // which can overflow a WebGL texture. Draw the same centred crop as CSS.
  const poster = video.parentElement!.querySelector('img')!
  const tube = document.createElement('canvas')
  tube.width = 1024
  tube.height = 768
  const ctx = tube.getContext('2d')!
  const picture = track(new T.CanvasTexture(tube))
  picture.colorSpace = T.SRGBColorSpace
  picture.minFilter = T.LinearFilter
  picture.generateMipmaps = false
  // The opening's scan lines absorb about a tenth of the screen brightness.
  const screen = track(new T.MeshBasicMaterial({ map: picture, toneMapped: false, color: 0xe8e8e8 }))
  // Only copy a newly decoded frame, and only on visible draws.
  let frame: number | undefined
  let mediaTime = -1
  const listen = () => {
    frame = video.requestVideoFrameCallback((_, info) => {
      mediaTime = info.mediaTime
      if (!closed) listen()
    })
  }
  if ('requestVideoFrameCallback' in video) listen()
  let previous: number | string | undefined
  screen.onBeforeRender = () => {
    const playing = video.readyState >= 2 && !video.error
    const key = playing ? (frame === undefined ? video.currentTime : mediaTime) : poster.currentSrc
    if (previous === key) return
    const w = playing ? video.videoWidth : poster.naturalWidth
    const h = playing ? video.videoHeight : poster.naturalHeight
    if (!w || !h) return
    const scale = Math.max(tube.width / w, tube.height / h)
    ctx.drawImage(playing ? video : poster, (tube.width - w * scale) / 2, h > w ? -h * scale * TALL : (tube.height - h * scale) / 2, w * scale, h * scale)
    picture.needsUpdate = true
    previous = key
  }
  const small = modest()
  const ready = Promise.all(Object.entries(scene.files).map(async ([id, file]) => {
    const model = (await loader.loadAsync((small && file.small || file).url)).scene
    const grooves = new Map<T.MeshStandardMaterial, T.Material>()
    model.traverse(o => {
      if (!(o instanceof T.Mesh)) return
      track(o.geometry)
      const m = o.material
      for (const mat of Array.isArray(m) ? m : [m]) {
        if (resources.has(mat)) continue
        track(mat)
        for (const t of Object.values(mat)) if (t instanceof T.Texture) {
          if (!mat.name.endsWith('_palette')) t.anisotropy = 8
          track(t)
        }
        if (mat.name === 'vinyl') grooves.set(mat, track(vinyl(mat)))
      }
      if (grooves.has(m)) o.material = grooves.get(m)
      if (o.name === 'tv_screen') o.material = screen
      if (m.name === 'room_glass') {
        m.transparent = true
        m.depthWrite = false
        m.opacity = .08
      }
      o.receiveShadow = true
      o.castShadow = id === 'deck'
    })
    for (const name of id === 'monitor' ? ['monitor_l', 'monitor_r'] : [id]) {
      const item = name === 'monitor_r' ? model.clone() : model
      const pose = scene.placements[name]
      if (pose) {
        item.position.fromArray(pose.position)
        item.quaternion.fromArray(pose.quaternion)
      }
      item.name = 'file_' + name
      root.add(item)
    }
  })).then(() => {
    for (const name of scene.hide ?? []) {
      const hidden = root.getObjectByName(name)
      if (hidden) hidden.visible = false
    }
    if (root.getObjectByName('sleeve_' + SLEEVE_IDS[0])) return root
    const board = track(jacket())
    const stock = track(new T.MeshStandardMaterial({ color: '#d6c8b0', roughness: .89 }))
    const plane = track(new T.PlaneGeometry(.314, .314))
    const uv = plane.attributes.uv
    for (let i = 0; i < uv.count; i++) uv.setY(i, 1 - uv.getY(i))
    for (const id of SLEEVE_IDS) {
      const sleeve = new T.Group()
      sleeve.name = 'sleeve_' + id
      const card = new T.Mesh(board, stock)
      card.castShadow = true
      const cover = new T.Mesh(plane, stock)
      cover.receiveShadow = true
      cover.position.set(0, .1575, .00255)
      cover.name = 'cover_' + id
      sleeve.add(card, cover)
      root.add(sleeve)
    }
    return root
  })
  // What he wrote in the notebook. Multiplied over the lit paper, so the
  // baked shadows of the machine and the pencil still fall across the ink.
  const ink = new T.TextureLoader(files).loadAsync('/studio/ink.webp').then(map => {
    track(map)
    map.colorSpace = T.SRGBColorSpace
    map.flipY = false
    map.anisotropy = 8
    const sheet = track(new T.BufferGeometry())
    sheet.setAttribute('position', new T.Float32BufferAttribute(pages.position, 3))
    sheet.setAttribute('uv', new T.Float32BufferAttribute(pages.uv, 2))
    sheet.setIndex(pages.index)
    const writing = new T.Mesh(sheet, track(new T.MeshBasicMaterial({
      map, blending: T.MultiplyBlending, transparent: true, depthWrite: false, toneMapped: false,
      polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2,
    })))
    writing.name = 'notebook_ink'
    return writing
  }).catch(() => null) // plain pages are fine without it
  const outside = Promise.all(['drops', 'street/back', 'street/plants', 'street/move'].map(async name =>
    track(await new T.TextureLoader(files).loadAsync(`/studio/${name}.avif`)))).then(([water, back, plants, move]) => {
    water.wrapS = water.wrapT = T.RepeatWrapping
    water.anisotropy = 4
    return { water, layers: { back, plants, move } }
  })
  const loaded = Promise.all([ready, lighting(scene, video, track, files), ink, outside]).then(([root, light, writing, { water, layers }]) => {
    if (!closed) light.apply(root)
    if (writing) root.getObjectByName('file_gear')?.add(writing)
    return { root, env: light.reflection, glowMaps: light.glowMaps, weather: weather(root, track, water, layers) }
  })
  return { loaded, dispose() {
    closed = true
    if (frame !== undefined) video.cancelVideoFrameCallback(frame)
    resources.forEach(free)
    resources.clear()
  } }
}

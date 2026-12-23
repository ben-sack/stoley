'use client'
import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useLoader, useThree, type ThreeEvent } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import * as THREE from 'three'
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js'
import { SLEEVE_IDS, getItem } from '@/lib/after-hours/content'
import { LIGHTMAPS, LIGHTS, MODEL, PLATTER_RPM, REFLECTION, TONEARM, type ViewName } from '@/lib/after-hours/scene-manifest'
import type { Playback, PlaybackState } from '@/lib/after-hours/playback'
import { useBakedLight, vinyl } from './materials'

const GROUPS = ['shell', 'hifi', 'props'] as const
const COVERS = SLEEVE_IDS.map((id) => getItem(id)!.cover!)
const damp = THREE.MathUtils.damp

interface Props {
  view: ViewName; state: PlaybackState; playback: Playback; reduced: boolean; high: boolean
  onView: (v: ViewName) => void; onSelect: (id: string) => void; onReady: () => void
}

export default function ListeningCorner({ view, state, playback, reduced, high, onView, onSelect, onReady }: Props) {
  const { gl, scene: root } = useThree()
  const gltf = useGLTF(MODEL, false, true)
  const lightmaps = useLoader(THREE.TextureLoader, GROUPS.map((g) => LIGHTMAPS[g].path))
  const covers = useLoader(THREE.TextureLoader, COVERS)
  const hdr = useLoader(RGBELoader, REFLECTION)

  const { model, nodes, label, blank } = useMemo(() => {
    const model = gltf.scene.clone(true)
    const aniso = Math.min(8, gl.capabilities.getMaxAnisotropy())
    for (const t of [...lightmaps, ...covers]) { t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = aniso; t.needsUpdate = true }
    lightmaps.forEach((t) => { t.channel = 1; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter })
    const made = new Map<string, THREE.Material>()
    let label: THREE.MeshStandardMaterial | null = null
    model.traverse((o) => {
      const m = o as THREE.Mesh
      if (!m.isMesh) return
      const src = m.material as THREE.MeshStandardMaterial
      let group = -1
      for (let p: THREE.Object3D | null = m; p; p = p.parent) { const i = GROUPS.findIndex((g) => p!.name.startsWith(`static_${g}`)); if (i >= 0) group = i }
      // Covers are found by their sleeve node: glTF dedup merges the identical blank cover materials.
      const cover = src.name.startsWith('cover_') ? SLEEVE_IDS.findIndex((id) => m.name === `cover_${id}` || m.parent?.name === `sleeve_${id}`) : -1
      const key = `${src.name}:${group}:${cover}`
      let mat = made.get(key)
      if (!mat) {
        if (src.name === 'vinyl') mat = vinyl(src)
        else {
          const c = src.clone(); mat = c
          for (const t of [c.map, c.normalMap, c.roughnessMap]) if (t) t.anisotropy = aniso
          if (cover >= 0) c.map = covers[cover]
          if (src.name === 'record_label') label = c
          if (group >= 0) useBakedLight(c, lightmaps[group], LIGHTMAPS[GROUPS[group]].scale)
          if (c.transparent && src.name !== 'logo_print') { c.transparent = false; c.alphaTest = 0.5 }
        }
        made.set(key, mat)
      }
      m.material = mat
      if (group < 0) { m.castShadow = !src.name.startsWith('cover_'); m.receiveShadow = true }
    })
    const get = (n: string) => { const o = model.getObjectByName(n); if (!o) throw new Error(`Scene node missing: ${n}`); return o }
    const nodes = {
      platter: get('tt_platter'), record: get('tt_record'), arm: get('tt_tonearm'),
      needles: [get('vu_needle_0'), get('vu_needle_1')], sleeves: SLEEVE_IDS.map((id) => get(`sleeve_${id}`)),
    }
    nodes.arm.rotation.order = 'YXZ'
    return { model, nodes, label: label as THREE.MeshStandardMaterial | null, blank: (label as THREE.MeshStandardMaterial | null)?.color.clone() }
  }, [gltf, lightmaps, covers, gl])

  const base = useMemo(() => ({
    recordY: nodes.record.position.y, needle: nodes.needles[0].rotation.z,
    sleeves: nodes.sleeves.map((s) => s.position.clone()),
  }), [nodes])

  useEffect(() => {
    const pm = new THREE.PMREMGenerator(gl)
    const env = pm.fromEquirectangular(hdr)
    root.environment = env.texture
    pm.dispose()
    onReady()
    return () => { root.environment = null; env.dispose() }
  }, [hdr, gl, root, onReady])

  const anim = useRef({ speed: 0, shown: state.id, swap: 1, level: 0 }).current
  const showLabel = (id: string) => {
    if (!label) return
    const i = SLEEVE_IDS.indexOf(id as (typeof SLEEVE_IDS)[number])
    label.map = i >= 0 ? covers[i] : null
    if (i >= 0) label.color.set(0xffffff); else if (blank) label.color.copy(blank)
    label.needsUpdate = true
  }

  useFrame((_, dtRaw) => {
    const dt = Math.min(dtRaw, 0.05)
    const playing = state.status === 'playing'
    if (anim.shown !== state.id && anim.swap >= 1) anim.swap = 0
    if (anim.swap < 1) {
      const before = anim.swap
      anim.swap = reduced ? 1 : Math.min(1, anim.swap + dt / 0.9)
      if (before < 0.5 && anim.swap >= 0.5) { anim.shown = state.id; showLabel(state.id) }
      nodes.record.position.y = base.recordY + Math.sin(Math.PI * anim.swap) * 0.09
    }
    // The platter only turns while the audio element reports that it is playing.
    anim.speed = damp(anim.speed, playing ? 1 : 0, playing ? 3.2 : 2.2, dt)
    if (!reduced || playing) nodes.platter.rotation.y -= anim.speed * ((PLATTER_RPM * Math.PI * 2) / 60) * dt
    const engaged = playing || state.status === 'paused'
    const yaw = engaged ? TONEARM.outer + (TONEARM.inner - TONEARM.outer) * playback.progress() : TONEARM.rest
    const far = Math.abs(nodes.arm.rotation.y - yaw) > 0.02
    nodes.arm.rotation.x = damp(nodes.arm.rotation.x, far || state.status === 'paused' ? TONEARM.lift : 0, 9, dt)
    nodes.arm.rotation.y = reduced ? yaw : damp(nodes.arm.rotation.y, yaw, 2.6, dt)
    anim.level = damp(anim.level, playback.level(), 9, dt)
    nodes.needles.forEach((n, i) => { n.rotation.z = base.needle * (1 - anim.level * (i ? 1.55 : 1.7)) })
    nodes.sleeves.forEach((s, i) => {
      const on = SLEEVE_IDS[i] === state.id ? 1 : 0
      s.position.y = damp(s.position.y, base.sleeves[i].y + on * 0.022, 7, dt)
      s.position.z = damp(s.position.z, base.sleeves[i].z + on * 0.022, 7, dt)
    })
  })

  const hit = (e: ThreeEvent<MouseEvent>) => {
    if (e.delta > 8) return
    e.stopPropagation()
    if (view === 'overview') return onView('cabinet')
    for (let o: THREE.Object3D | null = e.object; o; o = o.parent) if (o.name.startsWith('sleeve_')) return onSelect(o.name.slice(7))
  }
  const cursor = (on: boolean) => () => { document.body.style.cursor = on ? 'pointer' : '' }
  useEffect(() => () => { document.body.style.cursor = '' }, [])

  return (
    <>
      <primitive object={model} />
      <Rig high={high} />
      {/* Invisible, generous targets: easier to tap than the objects themselves, and cheap to raycast. */}
      {view === 'overview' && (
        <mesh position={[-0.5, 0.95, -1.75]} onClick={hit} onPointerOver={cursor(true)} onPointerOut={cursor(false)}>
          <boxGeometry args={[2.9, 1.5, 0.5]} /><meshBasicMaterial transparent opacity={0} depthWrite={false} />
        </mesh>
      )}
      {view !== 'overview' && SLEEVE_IDS.map((id, i) => (
        <mesh key={id} name={`sleeve_${id}`} position={[-0.5 + (i - 2) * 0.345, 1.37, -1.93]} onClick={hit} onPointerOver={cursor(true)} onPointerOut={cursor(false)}>
          <boxGeometry args={[0.33, 0.36, 0.08]} /><meshBasicMaterial transparent opacity={0} depthWrite={false} />
        </mesh>
      ))}
      {view === 'cabinet' && (
        <mesh position={[-0.6, 0.82, -1.7]} onClick={(e) => { e.stopPropagation(); onView('deck') }} onPointerOver={cursor(true)} onPointerOut={cursor(false)}>
          <boxGeometry args={[0.5, 0.2, 0.4]} /><meshBasicMaterial transparent opacity={0} depthWrite={false} />
        </mesh>
      )}
    </>
  )
}

/** Lamps are spots here because their shades block sideways light; the bake uses the true bulbs and shades. */
function Rig({ high }: { high: boolean }) {
  const lights = useMemo(() => {
    const g = new THREE.Group()
    for (const d of LIGHTS.filter((l) => !['L_far', 'L_bar'].includes(l.name))) {
      const lamp = d.type === 'point'
      const s = new THREE.SpotLight(new THREE.Color().setRGB(...d.color), d.intensity, 0, lamp ? 0.95 : d.angle, lamp ? 0.35 : d.penumbra, 2)
      s.position.fromArray(d.position)
      if (d.target) s.target.position.fromArray(d.target); else s.target.position.set(d.position[0], 0, d.position[2])
      if (d.name === 'L_spot_deck' && high) {
        s.castShadow = true; s.shadow.mapSize.set(1024, 1024); s.shadow.bias = -0.0004; s.shadow.normalBias = 0.0015; s.shadow.radius = 3
        s.shadow.camera.near = 0.8; s.shadow.camera.far = 3
      }
      g.add(s, s.target)
    }
    return g
  }, [high])
  useEffect(() => () => lights.traverse((o) => (o as THREE.SpotLight).isSpotLight && (o as THREE.SpotLight).dispose()), [lights])
  return <primitive object={lights} />
}

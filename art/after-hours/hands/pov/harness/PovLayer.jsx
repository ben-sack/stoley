'use client'
// Harness only: ?pov=1 lays the chosen record on the platter with two hands, from the eyes of the person doing it. Needs ?stats=1 for the record's name.
// It loads its files when asked for, and gives the record back to the site's own code when it is done.
import { useEffect, useMemo, useState } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { createPov, povCamera, SPINDLE } from './pov.mjs'
import { armAt, recordAt } from './track.mjs'
import { reshape } from './shape.mjs'
import { STEPS } from './steps.mjs'
import { buildChange } from './change.mjs'

const SLOTS = { kilimanjaro: -1.19, annie: -0.845, 'seeking-pleasure': -0.5, 'push-that': -0.155, yesu: 0.19 }, slot = (id) => ({ id, slotX: SLOTS[id] ?? null })
/** ?step=change&from=annie&to=seeking-pleasure&needle=-0.7 : the whole change. from=none is an empty platter; without needle the arm is at rest. */
function asked(aspect, data) {
  const q = new URLSearchParams(window.location.search), from = q.get('from') ?? 'annie'
  return buildChange({ from: from === 'none' ? null : slot(from), to: slot(q.get('to') ?? 'seeking-pleasure'), needle: q.has('needle') ? +q.get('needle') : null, play: q.get('play') !== '0', aspect }, data)
}

const URL_ = '/after-hours/hands-pov/'
/** The lamp over the deck is very strong this close: the photograph's skin has to be toned down to stay skin and not turn white. */
const LOOK = { tint: [0.62, 0.55, 0.51], roughness: 0.5 }

/** Skin: fine lines on top of the model's own relief, and light that reaches a little past the edge of the shadow, redder there, as it does in flesh. */
function flesh(mat, fine, tile) {
  mat.onBeforeCompile = (s) => {
    s.uniforms.dMap = fine; s.uniforms.dTile = tile
    const swap = (src, from, to) => { if (!src.includes(from)) throw new Error('three.js shader changed: ' + from.slice(0, 40)); return src.replace(from, to) }
    const normal = swap(THREE.ShaderChunk.normal_fragment_maps, 'mapN.xy *= normalScale;', 'mapN.xy *= normalScale;\n mapN.xy += ( texture2D( dMap, vNormalMapUv * dTile ).xy * 2.0 - 1.0 ) * 0.42 * smoothstep( 0.36, 0.46, roughnessFactor ) * vec2( 1.0, sign( normalScale.y ) );')
    const lights = swap(THREE.ShaderChunk.lights_physical_pars_fragment, 'reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );',
      'vec3 wrap = vec3( 0.12, 0.05, 0.03 ); vec3 soft = clamp( ( dot( geometryNormal, directLight.direction ) + wrap ) / ( ( 1.0 + wrap ) * ( 1.0 + wrap ) ), 0.0, 1.0 );\n reflectedLight.directDiffuse += soft * directLight.color * BRDF_Lambert( material.diffuseColor );')
    // light from table and walls, which no lamp here gives: the site does the same for its other moving parts (withBounce)
    const bounce = '#include <emissivemap_fragment>\n totalEmissiveRadiance += diffuseColor.rgb * vec3( 0.055, 0.034, 0.021 ) * ( 1.0 - 0.45 * inverseTransformDirection( normal, viewMatrix ).y );'
    s.fragmentShader = 'uniform sampler2D dMap; uniform vec2 dTile;\n' + s.fragmentShader.replace('#include <normal_fragment_maps>', normal).replace('#include <lights_physical_pars_fragment>', lights).replace('#include <emissivemap_fragment>', bounce)
  }
  mat.customProgramCacheKey = () => 'pov-skin'
}

/** The site's still surfaces take their light from the bake and ignore moving shadows. Here the deck lamp's own share is taken out again where a
 *  hand or a record stands in its light. Off unless ?shadows=1: it costs up to 0.7 ms a frame, and the room has none to spare. A change to zones/materials.ts would do the same on the site; it has to be there before the first picture. */
function catchShadows(scene) {
  const done = new Set()
  scene.traverse((o) => {
    if (!o.isMesh || !/^static_(hifi|props)/.test(o.name) && !/^static_(hifi|props)/.test(o.parent?.name ?? '')) return
    o.receiveShadow = true; const mat = o.material; if (done.has(mat)) return; done.add(mat)
    const before = mat.onBeforeCompile, key = mat.customProgramCacheKey()
    mat.onBeforeCompile = (s, gl) => {
      before.call(mat, s, gl)
      const begin = THREE.ShaderChunk.lights_fragment_begin, at = begin.indexOf('directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( spotShadowMap')
      if (at < 0 || !s.fragmentShader.includes('irradiance += lightMapIrradiance * clamp(')) throw new Error('cannot add moving shadows')
      const end = begin.indexOf(';', at) + 1, line = 'float ahSeen = directLight.visible ? ahShade( spotShadowMap[ i ], spotLightShadow.shadowMapSize, spotLightShadow.shadowBias, vSpotLightCoord[ i ] ) : 1.0;'
      // five looks at the shadow map. three.js takes many more for its soft shadows, which cost about 2 ms a frame here on an M2
      const shade = `float ahShade( sampler2D map, vec2 size, float bias, vec4 c ) {
        c.xyz /= c.w; c.z += bias; if ( c.x < 0. || c.x > 1. || c.y < 0. || c.y > 1. || c.z > 1. ) return 1.; vec2 d = 1.6 / size;
        return ( 2. * texture2DCompare( map, c.xy, c.z ) + texture2DCompare( map, c.xy + d * vec2( 1., .4 ), c.z ) + texture2DCompare( map, c.xy + d * vec2( -.4, 1. ), c.z ) + texture2DCompare( map, c.xy + d * vec2( -1., -.4 ), c.z ) + texture2DCompare( map, c.xy + d * vec2( .4, -1. ), c.z ) ) / 6.; }`
      s.fragmentShader = s.fragmentShader.replace('#include <shadowmap_pars_fragment>', '#include <shadowmap_pars_fragment>\n#if NUM_SPOT_LIGHT_SHADOWS > 0\n' + shade + '\n#endif').replace('float ahN = 0.;', 'float ahN = 0.; float ahBlocked = 0.;')
        .replace('#include <lights_fragment_begin>', begin.slice(0, at) + line + ' ahBlocked += ( 1. - ahSeen ) * saturate( dot( ahNormal, directLight.direction ) ) * dot( directLight.color, vec3( .333 ) ) / PI; directLight.color *= ahSeen;' + begin.slice(end))
        .replace('irradiance += lightMapIrradiance * clamp(', 'irradiance += lightMapIrradiance * ( 1. - clamp( ahBlocked / max( ahLum, .001 ), 0., .8 ) ) * clamp(')
    }
    mat.customProgramCacheKey = () => key + '+moving-shadows'; mat.needsUpdate = true
  })
  return done.size
}

/** One arm in metres from the packed model. The left one is the mirror image of the same mesh; its poses and movement are its own. */
function build(gltf, data, shape, mirrored, material) {
  let src; gltf.scene.traverse((o) => { if (o.isSkinnedMesh) src = o })
  gltf.scene.updateMatrixWorld(true)
  const k = mirrored ? -1 : 1, geo = new THREE.BufferGeometry(), a = src.geometry.attributes, n = a.position.count, v = new THREE.Vector3()
  // the packed positions are whole numbers; any bone's rest matrix turns them back into metres
  const real = src.skeleton.bones[0].matrixWorld.clone().multiply(src.skeleton.boneInverses[0]), pos = new Float32Array(n * 3), nor = new Float32Array(n * 3)
  for (let i = 0; i < n; i++) { v.fromBufferAttribute(a.position, i).applyMatrix4(real).toArray(pos, i * 3); v.fromBufferAttribute(a.normal, i).normalize().toArray(nor, i * 3) }
  reshape(shape, data.shapes[mirrored ? 'left' : 'right'], pos, nor); for (let i = 0; i < n; i++) { pos[i * 3] *= k; nor[i * 3] *= k }
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('normal', new THREE.BufferAttribute(nor, 3))
  // plain number types, the same as the primer's: the graphics card builds a pipeline for each combination
  const plain = (x, size, T) => { const o = new T(n * size); for (let i = 0; i < n; i++) for (let c = 0; c < size; c++) o[i * size + c] = x.getComponent(i, c); return new THREE.BufferAttribute(o, size) }
  geo.setAttribute('uv', plain(a.uv, 2, Float32Array)); geo.setAttribute('skinIndex', plain(a.skinIndex, 4, Uint16Array)); geo.setAttribute('skinWeight', plain(a.skinWeight, 4, Float32Array))
  const index = src.geometry.index.array.slice(); if (mirrored) for (let i = 0; i < index.length; i += 3) { const t = index[i]; index[i] = index[i + 1]; index[i + 1] = t }
  geo.setIndex(new THREE.BufferAttribute(index, 1))
  const root = new THREE.Group(), bones = {}, list = src.skeleton.bones.map((b) => data.bones.find((x) => x.name === b.name))
  for (const b of data.bones) bones[b.name] = Object.assign(new THREE.Bone(), { name: b.name })
  for (const b of data.bones) { const up = data.bones.find((x) => x.name === b.parent); bones[b.name].position.set(...b.head.map((c, i) => (c - (up ? up.head[i] : 0)) * (i ? 1 : k))); (up ? bones[up.name] : root).add(bones[b.name]) }
  root.updateMatrixWorld(true)
  const mesh = new THREE.SkinnedMesh(geo, material); mesh.frustumCulled = false; mesh.castShadow = mesh.receiveShadow = true
  const skeleton = new THREE.Skeleton(list.map((b) => bones[b.name])); root.add(mesh); mesh.bind(skeleton, new THREE.Matrix4())
  // The upper arm and elbow throw no shadow: the lamp is behind the visitor, and a hard shadow across one's own forearm only distracts.
  const up = data.bones.findIndex((b) => b.name === 'upper'), at = list.findIndex((b) => b.name === 'upper'), si = a.skinIndex, sw = a.skinWeight, share = (i) => { let w = 0; for (let c = 0; c < 4; c++) if (si.getComponent(i, c) === at) w += sw.getComponent(i, c); return w }
  const low = [], high = []; for (let i = 0; i < index.length; i += 3) (up >= 0 && share(index[i]) > 0.35 ? high : low).push(index[i], index[i + 1], index[i + 2])
  const rest = geo.clone(); geo.setIndex(low); rest.setIndex(high); const top = new THREE.SkinnedMesh(rest, material); top.frustumCulled = false; top.receiveShadow = true; root.add(top); top.bind(skeleton, new THREE.Matrix4())
  return { root, bones, mesh, top, index }
}

/** The finished skin material on one triangle under the floor, drawn while the room is still loading. It costs no download. Building the shader when
 *  the hands arrive stopped the running room for a second or more. The real pictures and arms replace the stand-ins later, on this same material. */
function primer() {
  const dot = (rgb, srgb) => { const t = new THREE.DataTexture(new Uint8Array([...rgb, 255]), 1, 1); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t }
  const fine = { value: dot([128, 128, 255]) }, tile = { value: new THREE.Vector2(1, 1) }
  const mat = new THREE.MeshStandardMaterial({ name: 'arm_skin', map: dot([190, 140, 115], true), normalMap: dot([128, 128, 255]), roughnessMap: dot([255, 255, 0]), roughness: LOOK.roughness, metalness: 0 }); mat.normalScale.set(0.8, 0.8); mat.color.setRGB(...LOOK.tint)
  flesh(mat, fine, tile)
  const geo = new THREE.BufferGeometry(), F = (a, k) => new THREE.BufferAttribute(new Float32Array(a), k)
  geo.setAttribute('position', F([0, 0, 0, 0.01, 0, 0, 0, 0, 0.01], 3)); geo.setAttribute('normal', F([0, 1, 0, 0, 1, 0, 0, 1, 0], 3)); geo.setAttribute('uv', F([0, 0, 1, 0, 0, 1], 2))
  geo.setAttribute('skinIndex', new THREE.BufferAttribute(new Uint16Array(12), 4)); geo.setAttribute('skinWeight', F([1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0], 4)); geo.setIndex(new THREE.BufferAttribute(new Uint16Array([0, 2, 1]), 1))
  const root = new THREE.Group(), bone = new THREE.Bone(), mesh = new THREE.SkinnedMesh(geo, mat); root.add(bone, mesh); mesh.bind(new THREE.Skeleton([bone])); mesh.castShadow = mesh.receiveShadow = true; mesh.frustumCulled = false; root.position.y = -5
  return { root, mat, fine, tile, geo, frames: 0 }
}

export default function PovLayer() {
  const { scene, camera, size, gl } = useThree(), on = useMemo(() => new URLSearchParams(window.location.search).has('pov'), []), [rig, setRig] = useState(null), [go, setGo] = useState(false)
  const prime = useMemo(() => (on ? primer() : null), [on])
  useEffect(() => {
    if (!on) return
    if (!go) { if (new URLSearchParams(window.location.search).get('pov') === 'later') window.__povLoad = () => setGo(true); else setGo(true); return }      // ?pov=later: on request, for perf_pov.mjs
    let gone = false; const made = [], t0 = performance.now()
    const tex = async (n) => { const t = await new THREE.TextureLoader().loadAsync(URL_ + n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t }
    Promise.all([new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(URL_ + 'arm.glb'), fetch(URL_ + 'pov.json').then((r) => r.json()), tex('skin_detail.webp'), fetch(URL_ + 'shape.bin').then((r) => r.arrayBuffer())]).then(([gltf, data, detail, shape]) => {
      if (gone) return
      let src; gltf.scene.traverse((o) => { if (o.isMesh) src = o.material })
      const mat = prime.mat, old = [mat.map, mat.normalMap, mat.roughnessMap, prime.fine.value]; mat.map = src.map; mat.normalMap = src.normalMap; mat.roughnessMap = src.roughnessMap; prime.fine.value = detail; prime.tile.value.set(...data.skinTile); mat.normalScale.copy(src.normalScale)
      for (const t of [mat.map, mat.normalMap, mat.roughnessMap, detail]) { t.anisotropy = 8; gl.initTexture(t) }
      old.forEach((t) => t.dispose())
      const root = new THREE.Group(), left = build(gltf, data, shape, true, mat), right = build(gltf, data, shape, false, mat); root.add(left.root, right.root); root.visible = false
      made.push(() => { for (const a of [left, right]) { a.mesh.geometry.dispose(); a.top.geometry.dispose() } for (const x of [mat.map, mat.normalMap, mat.roughnessMap, detail, mat]) x.dispose() })
      setRig({ root, left, right, data, all: Object.fromEntries(Object.entries(STEPS).map(([n, x]) => [n, createPov(data, x.track, x.plan, x.how)])), loadMs: performance.now() - t0 })
    })
    return () => { gone = true; made.forEach((f) => f()) }
  }, [on, go, prime, gl])
  useEffect(() => { if (on && new URLSearchParams(window.location.search).has('shadows')) window.__povShadows = catchShadows(scene) }, [on, scene])
  const st = useMemo(() => ({ step: new URLSearchParams(window.location.search).get('step') ?? 'record-down', warm: 0, time: 0, playing: false, hands: true, camera: true, frame: null }), [])
  useFrame((_, dt) => {
    if (prime && prime.root.visible && ++prime.frames > 8) prime.root.visible = false
    // The record first, from its own track. It does not know whether there are hands: with their files missing it moves just the same.
    if (on && st.step === 'change') {
      const aspect = size.width / size.height; if (!st.change || st.aspect !== aspect || st.with !== !!rig) { st.aspect = aspect; st.with = !!rig; st.change = asked(aspect, rig?.data ?? null) }
      if (st.playing) { st.time += Math.min(dt, 0.1); if (st.time >= st.change.duration) { st.time = st.change.duration; st.playing = false } }
      if (rig && st.warm < 4) { st.warm++; rig.root.visible = true; rig.root.position.y = -5; if (st.warm === 4) window.__pov = { rig, st, THREE, camera, get duration() { return st.change.duration }, get steps() { return st.change.steps }, ready: true, seek: (t) => { st.time = t; st.playing = false }, play: () => { st.time = 0; st.playing = true } } }
      else if (rig) rig.root.position.y = 0
      const f = (st.frame = st.change.at(st.time)); window.__povRecord = st
      scene.traverse((o) => { if (o.name.startsWith('record_') && !f.nodes[o.name]) o.visible = false })
      for (const [n, v] of Object.entries(f.nodes)) { if (n === 'arm') { scene.getObjectByName('tt_tonearm').rotation.set(v.x, v.y, 0, 'YXZ'); continue } const o = scene.getObjectByName(n); o.position.set(...v.position); o.quaternion.set(...v.rotation); o.visible = v.visible ?? true }
      if (rig && st.warm >= 4) for (const s of ['left', 'right']) { rig[s].root.visible = !!f[s] && st.hands; if (f[s]) for (const [n, b] of Object.entries(f[s].bones)) { if (b.p) rig[s].bones[n].position.copy(b.p); rig[s].bones[n].quaternion.copy(b.q) } }
      if (rig && st.warm >= 4) rig.root.visible = true
      if (st.camera) { camera.position.set(...f.eyes.position); camera.lookAt(...f.eyes.target); camera.fov = f.eyes.fov; camera.updateProjectionMatrix() }
      return
    }
    const { track, how = {} } = STEPS[st.step]
    if (st.playing) { st.time += Math.min(dt, 0.1); if (st.time >= track.duration) { st.time = track.duration; st.playing = false } }
    const player = window.__afterHoursTimeline, disc = on && !st.still && player && scene.getObjectByName('record_' + player.get().goal)
    if (track.swing) { const a = armAt(track, how.reverse ? track.duration - st.time : st.time, how.needle ?? -0.572); scene.getObjectByName('tt_tonearm').rotation.set(a.x, a.y, 0, 'YXZ') }
    if (disc) { const r = track.swing ? { position: [0, 0, 0], rotation: [0, 0, 0, 1] } : recordAt(track, st.time); st.disc = disc; disc.position.set(...r.position); disc.quaternion.set(...r.rotation); disc.visible = true }
    if (on) window.__povRecord = st
    if (!rig) return
    if (st.warm < 4) {                     // drawn a few times under the floor first, so that nothing is compiled when the hands first appear
      st.warm++; rig.root.visible = true; rig.root.position.y = -5
      if (st.warm === 4) window.__pov = { rig, st, THREE, camera, get duration() { return STEPS[st.step].track.duration }, get beats() { return STEPS[st.step].track.beats }, ready: true, seek: (t) => { st.time = t; st.playing = false }, play: () => { st.time = 0; st.playing = true }, step: (n) => { st.step = n; st.time = 0; st.playing = false }, still: (x) => { st.still = x } }
      return
    }
    rig.root.position.y = 0
    if (st.still) {                        // storyboard: one arranged picture, nothing moves
      const x = st.still, p = rig.all['record-down'].still(x); rig.root.visible = true
      for (const s of ['left', 'right']) { rig[s].root.visible = !!p[s]; if (p[s]) for (const [n, b] of Object.entries(p[s].bones)) { if (b.p) rig[s].bones[n].position.copy(b.p); rig[s].bones[n].quaternion.copy(b.q) } }
      st.home ??= new Map(); for (const [o, h] of st.home) { o.position.copy(h.p); o.quaternion.copy(h.q); o.visible = h.v }      // what the last still moved goes home
      for (const [n, v] of Object.entries(x.nodes)) { const o = scene.getObjectByName(n); if (!st.home.has(o)) st.home.set(o, { p: o.position.clone(), q: o.quaternion.clone(), v: o.visible }); o.visible = !v.hide; if (v.angles) o.rotation.set(v.angles[0], v.angles[1], 0, 'YXZ'); else if (v.p) { o.position.set(...v.p); if (n.startsWith('record_')) o.position.sub(SPINDLE); o.quaternion.set(...v.q) } }
      camera.position.set(...x.eye); camera.lookAt(...x.look); camera.fov = x.fov; camera.updateProjectionMatrix(); return
    }
    const f = (st.frame = rig.all[st.step].at(st.time))
    rig.root.visible = f.visible && st.hands
    for (const s of ['left', 'right']) rig[s].root.visible = !!f[s]
    for (const s of ['left', 'right']) if (f[s]) for (const [n, b] of Object.entries(f[s].bones)) { if (b.p) rig[s].bones[n].position.copy(b.p); rig[s].bones[n].quaternion.copy(b.q) }
    if (st.camera) {
const c = povCamera(size.width / size.height); camera.position.set(...c.position); camera.lookAt(...c.target); camera.fov = c.fov; camera.updateProjectionMatrix()
    }
  })
  return on ? <>{prime && <primitive object={prime.root} />}{rig && <primitive object={rig.root} />}</> : null
}

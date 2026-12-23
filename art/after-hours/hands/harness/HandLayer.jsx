'use client'
// Harness only: draws the hand over task C's record change. ?hand=1 turns it on. Needs ?stats=1, which exposes the ritual player.
import { useEffect, useMemo, useState } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { createHand } from './hand.mjs'

const URL_ = '/after-hours/hands/'

/** A second, repeating normal map on top of the model's own, for pores and weave. shine turns reflections down: knitwear has next to none. */
function detail(mat, map, tile, amount, shine) {
  mat.onBeforeCompile = (s) => {
    s.uniforms.dMap = { value: map }; s.uniforms.dTile = { value: new THREE.Vector2(...tile) }; s.uniforms.dAmount = { value: amount }; s.uniforms.dShine = { value: shine }
    const line = 'mapN.xy *= normalScale;', chunk = THREE.ShaderChunk.normal_fragment_maps
    if (!chunk.includes(line)) throw new Error('three.js normal map chunk changed')
    s.fragmentShader = 'uniform sampler2D dMap; uniform vec2 dTile; uniform float dAmount, dShine;\n' + s.fragmentShader.replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n reflectedLight.directSpecular *= dShine; reflectedLight.indirectSpecular *= dShine;').replace('#include <normal_fragment_maps>',
      chunk.replace(line, `${line}\n mapN.xy += ( texture2D( dMap, vNormalMapUv * dTile ).xy * 2.0 - 1.0 ) * dAmount * vec2( 1.0, sign( normalScale.y ) );`))
  }
  mat.customProgramCacheKey = () => 'hand-detail'
}

export default function HandLayer() {
  const [rig, setRig] = useState(null)
  const on = useMemo(() => new URLSearchParams(window.location.search).has('hand'), [])
  useEffect(() => {
    if (!on) return
    let gone = false, root = null
    const tex = async (n) => { const t = await new THREE.TextureLoader().loadAsync(URL_ + n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t }
    Promise.all([new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(URL_ + 'hand.glb'), fetch(URL_ + 'hand.json').then((r) => r.json()), tex('skin_detail.webp'), tex('cloth_detail.webp')]).then(([gltf, data, skin, cloth]) => {
      if (gone) return
      root = gltf.scene; root.visible = false
      const meshes = []
      root.traverse((o) => { if (o.isMesh) { meshes.push(o); o.frustumCulled = false; o.castShadow = o.receiveShadow = true; for (const t of [o.material.map, o.material.normalMap]) if (t) t.anisotropy = 8 } })
      const by = (n) => meshes.find((x) => x.material.name === n)
      detail(by('hand_skin').material, skin, data.skinTile, 0.28, 0.9); detail(by('hand_sleeve').material, cloth, data.sleeveTile, 0.6, 0.35)
      by('hand_sleeve').material.normalMap.wrapS = THREE.RepeatWrapping
      setRig({ root, data, meshes, bones: Object.fromEntries(meshes[0].skeleton.bones.map((b) => [b.name, b])) })
    })
    return () => { gone = true; root?.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose() } }) }
  }, [on])

  const state = useMemo(() => ({ timeline: null, hand: null, warm: 0 }), [])
  useFrame(() => {
    if (!rig) return
    // Drawn a few times under the floor first. Compiling the shaders alone still left a freeze of 0.7 s when the hand first appeared.
    if (state.warm < 4) { state.warm++; rig.root.visible = true; rig.root.position.y = -5; if (state.warm === 4) window.__hand = { rig, state, THREE, ready: true }; return }
    rig.root.position.y = 0
    const player = window.__afterHoursTimeline
    const timeline = player?.timeline ?? null
    if (timeline !== state.timeline) { state.timeline = timeline; state.hand = timeline?.beats.some((b) => b.name === 'record-down') ? createHand(rig.data, timeline, player.get().goal, window.__motion?.()) : null }
    const { frame, status } = player?.get() ?? {}
    // The ritual can end before the hand has left the picture, so it keeps its own time after that.
    if (status === 'idle' && state.hand && state.last !== undefined) state.last = Math.min(state.hand.end, state.last + (window.__dt ?? 1 / 60)); else state.last = frame?.time
    const pose = state.hand?.at(state.last)
    rig.root.visible = !!pose?.visible && !window.__handOff      // the switch is for perf_hand.mjs
    if (!pose) return
    state.pose = pose
    for (const [n, b] of Object.entries(pose.bones)) { if (b.p) rig.bones[n].position.copy(b.p); rig.bones[n].quaternion.copy(b.q) }
  })
  return rig ? <primitive object={rig.root} /> : null
}

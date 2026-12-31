'use client'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import type { HandData, HandPose } from '@/art/after-hours/hands/pov/change.mjs'
import { reshape } from '@/art/after-hours/hands/pov/shape.mjs'
import { drape, flames, knit, PRINT, sewing, things, unpack, weave, type Cut, type Sleeve, type Thing } from '@/art/after-hours/hands/sleeve/cloth.mjs'
import { createFlex, digits, type Flex } from '@/art/studio/seat/flex.mjs'
import { SLEEVE_IDS } from '@/lib/after-hours/content'
import type { ChangePlayer } from '@/lib/after-hours/ritual/pov/player'

const FILES = '/after-hours/hands/'
/** The lamp over the deck is very strong this close: the photograph's skin has to be toned down to stay skin and not turn white. How rough it is in every place, dry backs and knuckles, softer pads, nails, stands in the model's own picture. */
const LOOK = { tint: [0.62, 0.55, 0.51] as const, roughness: 1 }
/** Black cotton: a charcoal, which the lamp makes warm, just light enough that folds show over a black deck. `fuzz` is how much more light its fibres catch where the cloth turns away. */
const CLOTH = { color: [0.0088, 0.009, 0.0096] as const, roughness: 0.96, shine: 0.3, fuzz: 1.8, knit: 0.55, cuff: 0.06 }
/** The flames are printed in a warm white that is no light of its own. `at`: where round the arm the drawing's middle lies: the outside. Further round (0.57) a phone cuts slivers off, further back (0.53) too little shows at the shelf. `from`: where they start along the cloth. `round`: the cloth's girth there, in metres. */
const INK = { color: [0.5, 0.47, 0.42] as const, at: 0.55, from: 0.066, round: 0.33 }
/** Skin further than this from the wrist, in metres, is never seen under the sleeve and is left out. The lining closes round the arm before that. */
const COVERED = 0.05
/**
 * Both ends of the shelf are outside every lamp's cone: there one arm was lit and the other grey, as if they were two people's. The arms alone get the light that is
 * missing there, from the side, height and colour of the shelf's own lamp. `right` and `left`: where along the wall it begins and is full, in metres, and how strong it is.
 */
const REACH = { color: [1, 0.74, 0.5] as const, right: [0.08, 0.42, 3.1] as const, left: [-0.86, -1.32, 2.5] as const }
const MISSING = `#include <lights_fragment_begin>
  vec3 armAt = cameraPosition - ( vec4( vViewPosition, 0.0 ) * viewMatrix ).xyz;
  float atRight = smoothstep( ${REACH.right[0].toFixed(2)}, ${REACH.right[1].toFixed(2)}, armAt.x ), atLeft = smoothstep( ${(-REACH.left[0]).toFixed(2)}, ${(-REACH.left[1]).toFixed(2)}, -armAt.x );
  directLight.color = vec3( ${REACH.color.map((v) => v.toFixed(2)).join(', ')} ) * ( atRight * ${REACH.right[2].toFixed(2)} + atLeft * ${REACH.left[2].toFixed(2)} );
  directLight.direction = normalize( ( viewMatrix * vec4( mix( -0.25, 0.25, atLeft ), 1.15, 0.95, 0.0 ) ).xyz ); directLight.visible = true;
  RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );`
/**
 * At the studio's desk (`desk`) the lamp is orange and hangs right over the keyboard: the same skin went pale there and orange at the pads. It is one person, so at the desk every
 * lamp reaches the arms in the hue of the record change's lamps and with a softer rise as it comes near: `most` is about what falls on the arms over the turntable. The light above,
 * made for the shelf, stays off there.
 */
const DESK = { hue: [0.86, 0.8, 0.68] as const, keep: 0.25, most: 4.35, rise: 1.3 }
const ADAPT = `vec3 adapt( vec3 c ) { float l = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ); vec3 hue = vec3( ${DESK.hue.join(', ')} ) / ${(DESK.hue[0] * 0.2126 + DESK.hue[1] * 0.7152 + DESK.hue[2] * 0.0722).toFixed(4)};
  return mix( hue, c / max( l, 1e-5 ), ${DESK.keep} ) * ${DESK.most.toFixed(2)} * ( 1.0 - exp( - l / ${DESK.rise.toFixed(2)} ) ); }\n`
const lamps = (desk: boolean) => desk ? THREE.ShaderChunk.lights_fragment_begin.replaceAll('RE_Direct( directLight,', 'directLight.color = adapt( directLight.color ); RE_Direct( directLight,') : MISSING
/** The moving relief of a hand at the desk: art/studio/seat/relief.mjs. `part`: how much of the arm's texture width it covers. `range`: its steepest slope. */
const RELIEF = { file: '/studio/hands/relief.webp', part: 0.4766, range: 0.7, tendon: 1, knuckle: 1, rise: [0.0016, 0.0007, 0.0004] as const }
/** Below the floor, where things are drawn a few times so that their first real picture does not stall. */
const HIDDEN = -5
const swap = (src: string, from: string, to: string) => { if (!src.includes(from)) throw new Error(`three.js shader changed: ${from.slice(0, 40)}`); return src.replace(from, to) }

/** What the skin of one hand at the desk is told in every frame. */
interface Live { moving: THREE.IUniform; bent0: THREE.IUniform<THREE.Vector4>; bent1: THREE.IUniform<THREE.Vector4>; bent2: THREE.IUniform<THREE.Vector4>; lift: THREE.IUniform<THREE.Vector4> }
/** Skin: fine lines on top of the model's own relief, and light that reaches a little past the edge of the shadow, redder there, as it does in flesh. */
function flesh(mat: THREE.MeshStandardMaterial, fine: THREE.IUniform, tile: THREE.IUniform, live: Live | null) {
  const desk = !!live
  mat.onBeforeCompile = (s) => {
    s.uniforms.dMap = fine; s.uniforms.dTile = tile
    let normal = swap(THREE.ShaderChunk.normal_fragment_maps, 'mapN.xy *= normalScale;', 'mapN.xy *= normalScale;\n mapN.xy += ( texture2D( dMap, vNormalMapUv * dTile ).xy * 2.0 - 1.0 ) * 0.42 * smoothstep( 0.5, 0.58, roughnessFactor ) * vec2( 1.0, sign( normalScale.y ) );')
    let lights = swap(THREE.ShaderChunk.lights_physical_pars_fragment, 'reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );',
      'vec3 wrap = vec3( 0.12, 0.05, 0.03 ); vec3 soft = clamp( ( dot( geometryNormal, directLight.direction ) + wrap ) / ( ( 1.0 + wrap ) * ( 1.0 + wrap ) ), 0.0, 1.0 );\n reflectedLight.directDiffuse += soft * directLight.color * BRDF_Lambert( material.diffuseColor );')
    // light from table and walls, which no lamp here gives: withBounce() does the same for the room's other moving parts
    let bounce = '#include <emissivemap_fragment>\n totalEmissiveRadiance += diffuseColor.rgb * vec3( 0.055, 0.034, 0.021 ) * ( 1.0 - 0.45 * inverseTransformDirection( normal, viewMatrix ).y );'
    if (live) {
      // white keys and pale pads lie right under these hands and give more back than a deck does
      bounce = swap(bounce, 'vec3( 0.055, 0.034, 0.021 )', 'vec3( 0.25, 0.235, 0.21 )')
      // that light fills the shaded side here, so its edge needs less red than over the dark deck
      lights = swap(lights, 'vec3( 0.12, 0.05, 0.03 )', 'vec3( 0.12, 0.085, 0.07 )')
      Object.assign(s.uniforms, live)
      // how much of each finger's bend concerns this point of the skin; the bones alone would leave a bent knuckle flat, so it also rises a little
      s.vertexShader = 'attribute vec4 ray; attribute vec4 spot; uniform vec4 bent0; uniform vec4 bent1; uniform vec4 bent2; uniform vec4 lift; varying vec3 vMoves; varying float vHem; attribute float along;\n' + swap(s.vertexShader, '#include <begin_vertex>', `#include <begin_vertex>
        vec3 bend_ = vec3( dot( ray, bent0 ), dot( ray, bent1 ), dot( ray, bent2 ) ), at_ = spot.xyz * bend_; float all_ = max( spot.x + spot.y + spot.z, 1e-3 );
        vMoves = vec3( mix( dot( ray, lift ), 1.0 - dot( spot.xyz, bend_ ) / all_, spot.w ), dot( spot.xyz, bend_ ) / all_, clamp( at_.x + at_.y + at_.z, 0.0, 1.0 ) );
        vHem = - along - 0.002;
        transformed += objectNormal * dot( at_, vec3( ${RELIEF.rise.join(', ')} ) );`)
      // stretched: tendon and slack folds; bent: round knuckle under tight, paler skin, on which the model's own folds are drawn smooth
      normal = swap(normal, 'mapN.xy *= normalScale;', `vec2 at_ = vec2( min( vNormalMapUv.x / ${RELIEF.part}, 1.0 ), vNormalMapUv.y ); float in_ = step( vNormalMapUv.x, ${RELIEF.part} );
        vec3 slack = ( texture2D( moving, at_ * vec2( 0.5, 1.0 ) ).xyz - 0.50196 ) * 2.0 * in_ * vMoves.x, tight = ( texture2D( moving, at_ * vec2( 0.5, 1.0 ) + vec2( 0.5, 0.0 ) ).xyz - 0.50196 ) * 2.0 * in_ * vMoves.y;
        mapN.xy *= normalScale * ( 1.0 - 0.55 * vMoves.z ); mapN.xy += ( slack.xy * ${RELIEF.tendon.toFixed(2)} + tight.xy * ${RELIEF.knuckle.toFixed(2)} ) * ${RELIEF.range.toFixed(2)};
        diffuseColor.rgb *= 1.0 + slack.z * vec3( 0.30, 0.42, 0.44 ) + tight.z * vec3( 0.05, 0.12, 0.15 );
        // where the cuff lies on the wrist hardly any light gets in (its edge moves a few millimetres over the skin with the wrist: the dark begins at the far end of that); below, where it hangs, the dark reaches further
        float under_ = 0.5 - 0.5 * inverseTransformDirection( normal, viewMatrix ).y, hem = max( vHem - mix( 0.0045, 0.01, under_ ), 0.0 ); diffuseColor.rgb *= 1.0 - mix( vec3( 0.5, 0.58, 0.62 ), vec3( 0.72 ), under_ ) * exp( - hem / mix( 0.005, 0.014, under_ ) );`)
    }
    s.fragmentShader = (desk ? ADAPT + 'uniform sampler2D moving; varying vec3 vMoves; varying float vHem;\n' : '') + 'uniform sampler2D dMap; uniform vec2 dTile;\n' + swap(swap(swap(swap(s.fragmentShader, '#include <lights_fragment_begin>', lamps(desk)), '#include <normal_fragment_maps>', normal), '#include <lights_physical_pars_fragment>', lights), '#include <emissivemap_fragment>', bounce)
  }
  mat.customProgramCacheKey = () => desk ? 'after-hours-skin-desk' : 'after-hours-skin'
}

/** The sleeve's cotton: knit, a ribbed cuff, the printed flames, fibres that catch light along the edges, and folds that are darker in their depths. */
function cotton(desk: boolean) {
  const t = new THREE.DataTexture(knit(), 256, 256); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(16, 1 / 0.024); t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 8; t.needsUpdate = true
  const mat = new THREE.MeshStandardMaterial({ name: 'sleeve_cotton', normalMap: t, roughness: CLOTH.roughness, metalness: 0 }); mat.color.setRGB(...CLOTH.color); mat.normalScale.set(CLOTH.knit, CLOTH.knit)
  const flame = new THREE.DataTexture(flames(), PRINT.w, PRINT.h, THREE.RedFormat); flame.generateMipmaps = true; flame.minFilter = THREE.LinearMipmapLinearFilter; flame.magFilter = THREE.LinearFilter; flame.anisotropy = 8; flame.unpackAlignment = 1; flame.needsUpdate = true
  mat.onBeforeCompile = (s) => {
    s.uniforms.flameMap = { value: flame }
    s.vertexShader = 'attribute float shade; varying vec3 vCloth;\n' + swap(s.vertexShader, '#include <begin_vertex>', '#include <begin_vertex>\n vCloth = vec3( uv, shade );')
    // The ribs of the cuff, then the seam where it is sewn on, then the print. What is too far away to be seen singly fades into an even tone.
    const print = `#include <color_fragment>
      float ribA = vCloth.x * 82.0, ribPx = fwidth( ribA ), onCuff = 1.0 - smoothstep( ${(CLOTH.cuff - 0.0006).toFixed(4)}, ${(CLOTH.cuff + 0.0006).toFixed(4)}, vCloth.y ), ribs = onCuff * smoothstep( -0.012, -0.004, vCloth.y ) * ( 1.0 - smoothstep( 0.35, 0.9, ribPx ) );
      float seamV = abs( vCloth.y - ${CLOTH.cuff.toFixed(4)} ) * 1000.0, seamPx = max( fwidth( vCloth.y ) * 1000.0, 0.001 );
      float dark = vCloth.z * ( 1.0 - 0.3 * ribs * ( 0.5 - 0.5 * cos( ribA * 6.28318 ) ) ) * ( 1.0 - 0.45 * ( 1.0 - smoothstep( 0.4, 1.3 + seamPx, seamV ) ) * min( 1.0, 1.6 / seamPx ) );
      vec2 inkAt = vec2( ( fract( vCloth.x - ${INK.at.toFixed(3)} + 0.5 ) - 0.5 ) * ${INK.round.toFixed(3)}, vCloth.y - ${INK.from.toFixed(3)} ); vec2 inkUv = vec2( inkAt.x / ${(2 * PRINT.half).toFixed(4)} + 0.5, inkAt.y / ${PRINT.height.toFixed(4)} );
      float inkD = ( texture2D( flameMap, inkUv ).r - 0.50196 ) * ${(PRINT.reach * 2).toFixed(4)}, inkPx = max( length( vec2( dFdx( vCloth.y ), dFdy( vCloth.y ) ) ), length( vec2( dFdx( vCloth.x ), dFdy( vCloth.x ) ) ) * ${INK.round.toFixed(3)} );
      float ink = smoothstep( -0.5, 0.5, inkD / max( min( inkPx, 0.004 ), 0.00015 ) ) * step( 0.0, inkUv.y ) * step( inkUv.y, 1.0 ) * step( abs( inkAt.x ), ${PRINT.half.toFixed(4)} );
      diffuseColor.rgb = mix( diffuseColor.rgb * dark, vec3( ${INK.color.join(', ')} ) * mix( 1.0, vCloth.z, 0.75 ), ink ); inkLies = ink;`
    const normal = swap(THREE.ShaderChunk.normal_fragment_maps, 'mapN.xy *= normalScale;', 'mapN.xy *= normalScale * ( 1.0 - 0.45 * ink ) * ( 1.0 - 0.6 * onCuff );\n mapN.x += 0.75 * ribs * sin( ribA * 6.28318 );')
    const lights = swap(THREE.ShaderChunk.lights_physical_pars_fragment, 'reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );',
      `float turned = 1.0 - saturate( dot( geometryNormal, geometryViewDir ) ); float soft = clamp( ( dot( geometryNormal, directLight.direction ) + 0.15 ) / 1.3225, 0.0, 1.0 );
      reflectedLight.directDiffuse += soft * directLight.color * BRDF_Lambert( material.diffuseColor * ( 1.0 + ${CLOTH.fuzz.toFixed(2)} * ( 1.0 - inkLies ) * turned * turned * turned ) );\n reflectedLight.directSpecular *= ${CLOTH.shine.toFixed(2)};`)
    // What the room gives back, stronger from where the visitor stands: at both ends of the shelf an arm is outside every lamp, and without this it is a flat black shape
    const bounce = `#include <emissivemap_fragment>
      vec3 roomN = inverseTransformDirection( normal, viewMatrix ); float room = 0.5 + 0.5 * dot( roomN, normalize( vec3( -0.35, 0.55, 0.75 ) ) );
      totalEmissiveRadiance += diffuseColor.rgb * mix( vec3( 0.82, 0.71, 0.62 ) * ( 1.0 + 2.0 * pow( 1.0 - saturate( dot( normal, normalize( vViewPosition ) ) ), 3.0 ) ), vec3( 0.075, 0.06, 0.048 ), ink ) * ( 0.14 + room * room * room );`
    s.fragmentShader = (desk ? ADAPT : '') + 'varying vec3 vCloth; uniform sampler2D flameMap; float inkLies = 0.0;\n' + swap(swap(swap(swap(swap(s.fragmentShader, '#include <lights_fragment_begin>', lamps(desk)), '#include <color_fragment>', print), '#include <normal_fragment_maps>', normal), '#include <lights_physical_pars_fragment>', lights), '#include <emissivemap_fragment>', bounce)
  }
  mat.customProgramCacheKey = () => desk ? 'after-hours-cotton-desk' : 'after-hours-cotton'
  return { mat, dispose: () => { t.dispose(); flame.dispose(); mat.dispose() } }
}

/**
 * The finished skin on one triangle under the floor, drawn while the room is still loading. It costs no download. Building the shader when the hands
 * arrive stopped the running room for a second or more. The real pictures and arms replace the stand-ins later, on this same material.
 * The sleeve's cotton lies beside it for the same reason.
 */
function primer(desk: boolean) {
  const dot = (rgb: number[], srgb = false) => { const t = new THREE.DataTexture(new Uint8Array([...rgb, 255]), 1, 1); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t as THREE.Texture }
  const fine = { value: dot([128, 128, 255]) }, tile = { value: new THREE.Vector2(1, 1) }
  const mat = new THREE.MeshStandardMaterial({ name: 'arm_skin', map: dot([190, 140, 115], true), normalMap: dot([128, 128, 255]), roughnessMap: dot([255, 255, 0]), roughness: LOOK.roughness, metalness: 0 })
  mat.normalScale.set(0.8, 0.8); mat.color.setRGB(...LOOK.tint)
  const moving = { value: desk ? dot([128, 128, 128]) : null }, live = (): Live => ({ moving, bent0: { value: new THREE.Vector4() }, bent1: { value: new THREE.Vector4() }, bent2: { value: new THREE.Vector4() }, lift: { value: new THREE.Vector4() } })
  // `mat` is the skin of both arms; at the desk each hand has its own, with the same program, because its fingers bend on their own
  const own = desk ? { left: { mat: mat.clone(), live: live() }, right: { mat, live: live() } } : null
  flesh(mat, fine, tile, own?.right.live ?? null); if (own) flesh(own.left.mat, fine, tile, own.left.live)
  const geo = new THREE.BufferGeometry(), F = (a: number[], k: number) => new THREE.BufferAttribute(new Float32Array(a), k)
  geo.setAttribute('position', F([0, 0, 0, 0.01, 0, 0, 0, 0, 0.01], 3)); geo.setAttribute('normal', F([0, 1, 0, 0, 1, 0, 0, 1, 0], 3)); geo.setAttribute('uv', F([0, 0, 1, 0, 0, 1], 2))
  geo.setAttribute('skinIndex', new THREE.BufferAttribute(new Uint16Array(12), 4)); geo.setAttribute('skinWeight', F([1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0], 4)); geo.setIndex(new THREE.BufferAttribute(new Uint16Array([0, 2, 1]), 1))
  if (desk) for (const n of ['ray', 'spot']) geo.setAttribute(n, F(new Array(12).fill(0), 4))
  if (desk) geo.setAttribute('along', F([0, 0, 0], 1))
  const root = new THREE.Group(), bone = new THREE.Bone(), mesh = new THREE.SkinnedMesh(geo, mat), skeleton = new THREE.Skeleton([bone])
  const { mat: cloth, dispose: unprint } = cotton(desk), patch = new THREE.BufferGeometry(); for (const n of ['position', 'normal', 'uv']) patch.setAttribute(n, geo.getAttribute(n))
  patch.setAttribute('shade', F([1, 1, 1], 1)); patch.setIndex(geo.index)
  const swatch = new THREE.Mesh(patch, cloth); swatch.castShadow = swatch.receiveShadow = true; swatch.frustumCulled = false; root.add(swatch)
  root.add(bone, mesh); mesh.bind(skeleton); mesh.castShadow = mesh.receiveShadow = true; mesh.frustumCulled = false; root.position.y = HIDDEN; root.name = 'arm_primer'
  return { root, mat, own, moving, fine, tile, geo, skeleton, cloth, unprint, patch, frames: 0 }
}

/** One arm in metres from the packed model. The left one is the mirror image of the same mesh; its poses and movement are its own. */
function build(gltf: GLTF, data: HandData, shape: ArrayBuffer, mirrored: boolean, material: THREE.Material, sleeve: Sleeve | null, cotton: THREE.Material, desk: boolean) {
  let found: THREE.SkinnedMesh | undefined
  gltf.scene.traverse((o) => { if ((o as THREE.SkinnedMesh).isSkinnedMesh) found = o as THREE.SkinnedMesh })
  const src = found!
  gltf.scene.updateMatrixWorld(true)
  const k = mirrored ? -1 : 1, geo = new THREE.BufferGeometry(), a = src.geometry.attributes, n = a.position.count, v = new THREE.Vector3()
  // the packed positions are whole numbers; any bone's rest matrix turns them back into metres
  const real = src.skeleton.bones[0].matrixWorld.clone().multiply(src.skeleton.boneInverses[0]), pos = new Float32Array(n * 3), nor = new Float32Array(n * 3)
  for (let i = 0; i < n; i++) { v.fromBufferAttribute(a.position, i).applyMatrix4(real).toArray(pos, i * 3); v.fromBufferAttribute(a.normal, i).normalize().toArray(nor, i * 3) }
  reshape(shape, data.shapes[mirrored ? 'left' : 'right'], pos, nor)
  for (let i = 0; i < n; i++) { pos[i * 3] *= k; nor[i * 3] *= k }
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('normal', new THREE.BufferAttribute(nor, 3))
  // plain number types, the same as the primer's: the graphics card builds a pipeline for each combination
  const plain = (x: THREE.BufferAttribute | THREE.InterleavedBufferAttribute, size: number, T: typeof Float32Array | typeof Uint16Array) => { const o = new T(n * size); for (let i = 0; i < n; i++) for (let c = 0; c < size; c++) o[i * size + c] = x.getComponent(i, c); return new THREE.BufferAttribute(o, size) }
  geo.setAttribute('uv', plain(a.uv, 2, Float32Array)); geo.setAttribute('skinIndex', plain(a.skinIndex, 4, Uint16Array)); geo.setAttribute('skinWeight', plain(a.skinWeight, 4, Float32Array))
  if (desk) { const axis = data.axis as number[]; geo.setAttribute('along', new THREE.BufferAttribute(Float32Array.from({ length: n }, (_, i) => pos[i * 3] * k * axis[0] + pos[i * 3 + 1] * axis[1] + pos[i * 3 + 2] * axis[2]), 1)); const d = digits(data, pos, nor, k); geo.setAttribute('ray', new THREE.BufferAttribute(d.ray, 4)); geo.setAttribute('spot', new THREE.BufferAttribute(d.spot, 4)) }
  let index = Array.from(src.geometry.index!.array)
  if (sleeve) {
    const axis = data.axis as number[], bare = (i: number) => pos[i * 3] * k * axis[0] + pos[i * 3 + 1] * axis[1] + pos[i * 3 + 2] * axis[2] < COVERED
    index = index.filter((_, i) => { const t = i - (i % 3); return bare(index[t]) || bare(index[t + 1]) || bare(index[t + 2]) })
  }
  if (mirrored) for (let i = 0; i < index.length; i += 3) { const t = index[i]; index[i] = index[i + 1]; index[i + 1] = t }
  const root = new THREE.Group(), bones: Record<string, THREE.Bone> = {}
  for (const b of data.bones) bones[b.name] = Object.assign(new THREE.Bone(), { name: b.name })
  for (const b of data.bones) {
    const up = data.bones.find((x) => x.name === b.parent), at = b.head.map((c, i) => (c - (up ? up.head[i] : 0)) * (i ? 1 : k))
    bones[b.name].position.set(at[0], at[1], at[2]); (up ? bones[up.name] : root).add(bones[b.name])
  }
  root.updateMatrixWorld(true)
  // The upper arm and elbow throw no shadow: the lamp is behind the visitor, and a hard shadow across one's own forearm only distracts.
  const at = src.skeleton.bones.findIndex((b) => b.name === 'upper'), low: number[] = [], high: number[] = []
  const share = (i: number) => { let w = 0; for (let c = 0; c < 4; c++) if (a.skinIndex.getComponent(i, c) === at) w += a.skinWeight.getComponent(i, c); return w }
  for (let i = 0; i < index.length; i += 3) (at >= 0 && share(index[i]) > 0.35 ? high : low).push(index[i], index[i + 1], index[i + 2])
  const rest = geo.clone(); geo.setIndex(low); rest.setIndex(high)
  const skeleton = new THREE.Skeleton(src.skeleton.bones.map((b) => bones[b.name]))
  for (const [g, shadow] of [[geo, true], [rest, false]] as const) { const m = new THREE.SkinnedMesh(g, material); m.frustumCulled = false; m.castShadow = shadow; m.receiveShadow = true; root.add(m); m.bind(skeleton, new THREE.Matrix4()) }
  // The sleeve is laid on the arm anew for every pose: see cloth.mjs. Two meshes share its points, because the upper arm throws no shadow here either.
  const side = mirrored ? 'left' : 'right', woven = sleeve && weave(sleeve, side), cloths: THREE.BufferGeometry[] = []
  if (woven) {
    const parts = { position: new THREE.BufferAttribute(woven.position, 3), normal: new THREE.BufferAttribute(woven.normal, 3), shade: new THREE.BufferAttribute(woven.shade, 1), uv: new THREE.BufferAttribute(woven.uv, 2) }
    for (const n of ['position', 'normal', 'shade', 'uv'] as const) parts[n].setUsage(THREE.DynamicDrawUsage)
    for (const [from, to, shadow] of [[0, woven.split, true], [woven.split, woven.index.length, false]] as const) {
      const g = new THREE.BufferGeometry(); for (const [n, x] of Object.entries(parts)) g.setAttribute(n, x)
      g.setIndex(woven.index.slice(from, to)); const m = new THREE.Mesh(g, cotton); m.frustumCulled = false; m.castShadow = shadow; m.receiveShadow = true; root.add(m); cloths.push(g)
    }
  }
  const dress = (cut: Cut, pose: HandPose, around: Thing[]) => { if (!sleeve || !woven) return; drape(cut, sleeve, side, pose.bones, around, woven, desk); for (const n of ['position', 'normal', 'shade', 'uv']) cloths[0].getAttribute(n).needsUpdate = true }
  return { root, bones, dress, dispose: () => { geo.dispose(); rest.dispose(); skeleton.dispose(); cloths.forEach((g) => g.dispose()) } }
}
type Arm = ReturnType<typeof build>

/** Two hands on the record change, drawn from what the change says. It works the same if they are late or never come: nothing reads this component. */
export default function Hands({ change, near, desk = false }: { change: ChangePlayer; /** Somebody is at the turntable. */ near: boolean; /** The arms at the studio's desk: art/studio/seat. Set once, for good. */ desk?: boolean }) {
  const gl = useThree((s) => s.gl), prime = useMemo(() => primer(desk), [desk])
  const [rig, setRig] = useState<{ root: THREE.Group; left: Arm; right: Arm; cut: Cut; flex: ReturnType<typeof createFlex> | null } | null>(null), warm = useRef(0), dressed = useRef<unknown>(null), asked = useRef(false), moves = useRef<Flex>(), alive = useRef(false), made = useRef<(() => void)[]>([])

  useEffect(() => {
    alive.current = true
    const { mat, own, moving, fine, geo, skeleton, unprint, patch } = prime, off = made.current
    return () => { alive.current = false; change.setHands(null); off.forEach((f) => f()); geo.dispose(); skeleton.dispose(); for (const t of [mat.map, mat.normalMap, mat.roughnessMap, fine.value as THREE.Texture]) t?.dispose(); mat.dispose(); own?.left.mat.dispose(); moving.value?.dispose(); patch.dispose(); unprint() }
  }, [prime, change])

  useEffect(() => {
    if (!near || asked.current) return
    asked.current = true
    const get = async (f: string) => { const r = await fetch(FILES + f); if (!r.ok) throw new Error(`${f}: ${r.status}`); return r }
    void Promise.all([new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(FILES + 'arm.glb'), get('pov.json').then((r) => r.json() as Promise<HandData>), new THREE.TextureLoader().loadAsync(FILES + 'skin_detail.webp'), get('shape.bin').then((r) => r.arrayBuffer()),
      get('sleeve.bin').then((r) => r.arrayBuffer()).then(unpack).catch((e: Error) => { console.warn('The arms stay bare:', e.message); return null }),
      desk ? new THREE.TextureLoader().loadAsync(RELIEF.file).catch(() => { console.warn('The hands move without their relief'); return null }) : null]).then(([gltf, data, detail, shape, sleeve, relief]) => {
      let src: THREE.MeshStandardMaterial | undefined
      gltf.scene.traverse((o) => { if ((o as THREE.Mesh).isMesh) src = (o as THREE.Mesh).material as THREE.MeshStandardMaterial })
      if (!alive.current || !src) { for (const t of [src?.map, src?.normalMap, src?.roughnessMap, detail, relief]) t?.dispose(); return }
      const { mat, own, moving, fine, tile } = prime, old = [mat.map, mat.normalMap, mat.roughnessMap, fine.value as THREE.Texture]
      mat.map = src.map; mat.normalMap = src.normalMap; mat.roughnessMap = src.roughnessMap; mat.normalScale.copy(src.normalScale); fine.value = detail; tile.value.set(...data.skinTile)
      if (own) { const l = own.left.mat; l.map = mat.map; l.normalMap = mat.normalMap; l.roughnessMap = mat.roughnessMap; l.normalScale.copy(mat.normalScale) }
      if (relief) { relief.flipY = false; relief.anisotropy = 8; moving.value?.dispose(); moving.value = relief; gl.initTexture(relief) }
      detail.wrapS = detail.wrapT = THREE.RepeatWrapping
      for (const t of [mat.map, mat.normalMap, mat.roughnessMap, detail]) if (t) { t.anisotropy = 8; gl.initTexture(t) }
      old.forEach((t) => t?.dispose())
      const root = new THREE.Group(), left = build(gltf, data, shape, true, own?.left.mat ?? mat, sleeve, prime.cloth, desk), right = build(gltf, data, shape, false, mat, sleeve, prime.cloth, desk)
      root.add(left.root, right.root); root.position.y = HIDDEN; made.current.push(left.dispose, right.dispose)
      gltf.scene.traverse((o) => { if ((o as THREE.Mesh).isMesh) (o as THREE.Mesh).geometry.dispose() })
      setRig({ root, left, right, cut: sewing(data), flex: desk ? createFlex(data) : null }); change.setHands(data)
    }).catch((e: Error) => console.warn('The record is changed without hands:', e.message))
  }, [near, prime, gl, change, desk])

  useFrame(() => {
    if (prime.root.visible && ++prime.frames > 8) prime.root.visible = false
    if (!rig) return
    if (warm.current < 4) { warm.current++; return }
    const f = change.now
    rig.root.position.y = 0; rig.root.visible = !!(f?.left || f?.right)
    const fresh = !!f && dressed.current !== f, around = fresh && !desk && (f.left || f.right) ? things(f.nodes, SLEEVE_IDS) : []; dressed.current = f
    for (const s of ['left', 'right'] as const) {
      const pose: HandPose | null = f?.[s] ?? null
      rig[s].root.visible = !!pose
      if (pose) for (const [n, b] of Object.entries(pose.bones)) { const bone = rig[s].bones[n]; if (b.p) bone.position.set(b.p.x, b.p.y, b.p.z); bone.quaternion.set(b.q.x, b.q.y, b.q.z, b.q.w) }
      if (pose && fresh) rig[s].dress(rig.cut, pose, around)
      if (pose && fresh && rig.flex) { const m = moves.current = rig.flex(pose.bones, s, moves.current), u = prime.own![s].live; u.bent0.value.fromArray(m.bent[0]); u.bent1.value.fromArray(m.bent[1]); u.bent2.value.fromArray(m.bent[2]); u.lift.value.fromArray(m.lift) }
    }
  })
  return <><primitive object={prime.root} />{rig && <primitive object={rig.root} />}</>
}

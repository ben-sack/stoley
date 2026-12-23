import * as THREE from 'three'

const chunk = THREE.ShaderChunk
function swap(src: string, from: string, to: string) {
  if (!src.includes(from)) throw new Error(`three.js shader chunk changed, cannot patch: ${from}`)
  return src.replace(from, to)
}

/**
 * Diffuse light on static surfaces comes only from the Cycles lightmap, so runtime lights must not add it twice.
 * Runtime lights still give these surfaces specular response, and their normal-mapped/geometric N.L ratio
 * puts brick and wood relief back into the baked light. Specular is held down where the bake is dark.
 * `gloss` scales the runtime lights' highlights. They are about pi times as strong as in the bake, which the approved corner is tuned to; a flat
 * face right under a lamp can turn white from it.
 */
export function useBakedLight(mat: THREE.MeshStandardMaterial, lightMap: THREE.Texture, scale: number, gloss = 1) {
  mat.lightMap = lightMap
  mat.lightMapIntensity = Math.PI * scale // Blender stores irradiance / pi
  mat.onBeforeCompile = (s) => {
    const pars = swap(chunk.lights_physical_pars_fragment,
      'reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );',
      'ahN += dot( irradiance, vec3( .333 ) ); ahG += saturate( dot( ahNormal, directLight.direction ) ) * dot( directLight.color, vec3( .333 ) );')
    let maps = swap(chunk.lights_fragment_maps, 'irradiance += lightMapIrradiance;',
      'ahLum = dot( lightMapIrradiance, vec3( .333 ) ); irradiance += lightMapIrradiance * clamp( ( ahN + .06 ) / ( ahG + .06 ), .35, 1.7 );')
    maps = swap(maps, 'iblIrradiance += getIBLIrradiance( geometryNormal );', '')
    let f = swap(s.fragmentShader, '#include <lights_physical_pars_fragment>', `float ahN = 0.; float ahG = 0.; float ahLum = 0.; vec3 ahNormal;\n${pars}`)
    f = swap(f, '#include <lights_fragment_begin>', 'ahNormal = nonPerturbedNormal;\n#include <lights_fragment_begin>')
    f = swap(f, '#include <lights_fragment_maps>', maps)
    f = swap(f, '#include <lights_fragment_end>', `#include <lights_fragment_end>
      float ahS = clamp( ahLum * 1.4, .06, 1. ); reflectedLight.directSpecular *= ahS * ${gloss.toFixed(3)}; reflectedLight.indirectSpecular *= ahS;`)
    s.fragmentShader = f
  }
  mat.customProgramCacheKey = () => `after-hours-baked-${gloss}`
}

/**
 * A constant share of soft light for moving parts, which have no lightmap. Balls and cue: the runtime has one light over the table and none of
 * what comes back up from cloth and rails, so without this the lower half of every ball would be black. The television's dials: no real light
 * reaches them at all.
 */
export function withBounce(src: THREE.MeshStandardMaterial, bounce: THREE.Color) {
  const m = src.clone()
  m.onBeforeCompile = (s) => {
    s.uniforms.ahBounce = { value: bounce }
    s.fragmentShader = swap(swap(s.fragmentShader, '#include <common>', '#include <common>\nuniform vec3 ahBounce;'), '#include <emissivemap_fragment>',
      '#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * ahBounce * ( .62 - .38 * inverseTransformDirection( normal, viewMatrix ).y );')
  }
  m.customProgramCacheKey = () => 'after-hours-bounce'
  return m
}

/**
 * Runtime lamps cast no shadows, apart from the one on the deck, so the corner's would shine through the brick wall and put grey highlights on
 * everything behind it. In the back room a lamp counts only if the straight line to it passes through the opening: right of the wall's end and
 * under the header. Works on top of any patch above.
 */
export function behindWall(mat: THREE.Material) {
  const before = mat.onBeforeCompile, key = mat.customProgramCacheKey()
  mat.onBeforeCompile = (s, gl) => {
    before.call(mat, s, gl)
    const lights = swap(chunk.lights_fragment_begin, 'getSpotLightInfo( spotLight, geometryPosition, directLight );', 'getSpotLightInfo( spotLight, geometryPosition, directLight );\n\t\tdirectLight.color *= ahOpen( spotLight.position - geometryPosition );')
    s.fragmentShader = swap(swap(s.fragmentShader, '#include <common>', `#include <common>
      float ahOpen( vec3 toLight ) {
        vec3 p = cameraPosition + ( vec4( - vViewPosition, 0. ) * viewMatrix ).xyz, d = ( vec4( toLight, 0. ) * viewMatrix ).xyz;
        if ( p.z > -2.11 || p.z + d.z < -2.11 ) return 1.; // both on the same side
        vec3 q = p + d * ( ( -2.11 - p.z ) / d.z );
        return step( 1.32, q.x ) * step( q.y, 2.38 );
      }`), '#include <lights_fragment_begin>', lights)
    // vViewPosition is declared after the shared functions: bring its declaration forward
    s.fragmentShader = swap(s.fragmentShader, 'varying vec3 vViewPosition;', '')
    s.fragmentShader = `varying vec3 vViewPosition;\n${s.fragmentShader}`
  }
  mat.customProgramCacheKey = () => `${key}+behind-wall`
}

/** Neon, as linear RGB: the logo's red where the glass faces you, deeper at its sides. Far away a tube is one or two pixels wide and its own halo is
 *  lighter than the red, so there it turns pale, as a bright tube does: otherwise the name is a dark, dotted line. */
const NEON = { side: 'vec3( 1., .02, .012 )', front: 'vec3( 1., .075, .05 )', far: 'vec3( 1., .36, .28 )' }
/**
 * What glows in this material is a neon tube and is drawn after tone mapping: the tone curve turns every bright red into salmon. The emissive
 * picture only says where the tubes are. Works on top of any patch above.
 */
export function pureGlow(mat: THREE.MeshStandardMaterial) {
  // smaller versions of the picture would mix the glow with its dark neighbours: dark edges on a tube seen from far away
  if (mat.emissiveMap) { mat.emissiveMap.generateMipmaps = false; mat.emissiveMap.minFilter = THREE.LinearFilter; mat.emissiveMap.needsUpdate = true }
  const before = mat.onBeforeCompile, key = mat.customProgramCacheKey()
  mat.onBeforeCompile = (s, gl) => {
    before.call(mat, s, gl)
    s.fragmentShader = swap(s.fragmentShader, '#include <tonemapping_fragment>', `float ahE = max( totalEmissiveRadiance.r, max( totalEmissiveRadiance.g, totalEmissiveRadiance.b ) );
      gl_FragColor.rgb = max( gl_FragColor.rgb - totalEmissiveRadiance, 0. );
      #include <tonemapping_fragment>
      float ahFace = saturate( dot( normalize( vNormal ), normalize( vViewPosition ) ) ), ahPx = length( fwidth( vViewPosition.xy ) ); // metres in one pixel
      vec3 ahTube = mix( mix( ${NEON.side}, ${NEON.front}, ahFace * ahFace ), ${NEON.far}, smoothstep( .002, .008, ahPx ) );
      gl_FragColor.rgb = mix( gl_FragColor.rgb, ahTube, smoothstep( .05, .3, ahE ) );`)
  }
  mat.customProgramCacheKey = () => `${key}+pure-glow`
}

/** Record grooves: highlights stretch across the groove direction, giving the two bright wedges of real vinyl. */
export function vinyl(src: THREE.MeshStandardMaterial) {
  const n = 256
  const d = new Uint8Array(n * n * 4)
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const a = Math.atan2(y - n / 2 + 0.5, x - n / 2 + 0.5) + Math.PI / 2
    d.set([(Math.cos(a) * 0.5 + 0.5) * 255, (Math.sin(a) * 0.5 + 0.5) * 255, 255, 255], (y * n + x) * 4)
  }
  const map = new THREE.DataTexture(d, n, n)
  map.magFilter = map.minFilter = THREE.LinearFilter
  map.needsUpdate = true
  const m = new THREE.MeshPhysicalMaterial({ map: src.map, roughnessMap: src.roughnessMap, roughness: 1, metalness: 0, anisotropy: 0.85, anisotropyMap: map })
  m.name = src.name
  m.addEventListener('dispose', () => map.dispose())
  return m
}

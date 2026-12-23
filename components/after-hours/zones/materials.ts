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
 */
export function useBakedLight(mat: THREE.MeshStandardMaterial, lightMap: THREE.Texture, scale: number) {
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
      float ahS = clamp( ahLum * 1.4, .06, 1. ); reflectedLight.directSpecular *= ahS; reflectedLight.indirectSpecular *= ahS;`)
    s.fragmentShader = f
  }
  mat.customProgramCacheKey = () => 'after-hours-baked'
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

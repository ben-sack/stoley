import * as T from 'three'
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js'
import { pureGlow, useBakedLight } from '@/components/after-hours/zones/materials'
import type { SceneData } from '@/lib/studio/session'

type Surface = T.Mesh<T.BufferGeometry, T.MeshStandardMaterial>
type Layer = { texture: T.Texture; scale: number }
type Own = <A extends { dispose(): void }>(r: A) => A

function prepareSign(root: T.Group, own: Own) {
  const glass = (root.getObjectByName('neon_glass_mesh') as Surface).material
  const mounts = (root.getObjectByName('neon_mounts') as Surface).material
  const cable = root.getObjectByName('neon_lead') as Surface
  // The power box shares the mount palette but sits outside the bright halo.
  const lead = cable.material = own(cable.material.clone())
  pureGlow(glass)
  const before = glass.onBeforeCompile, key = glass.customProgramCacheKey()
  glass.onBeforeCompile = (shader, renderer) => {
    before.call(glass, shader, renderer)
    // Keep pureGlow's darker sides. At room distance its far colour alone
    // has almost the same brightness as the wall behind the strokes.
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <colorspace_fragment>',
      `gl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(1., .77, .67), (.44 + .48 * ahFace));
      #include <colorspace_fragment>`)
  }
  glass.customProgramCacheKey = () => key + '-studio-core'
  mounts.emissive.setRGB(.22, .038, .021)
  lead.emissive.setRGB(.003, .001, .001)
}

// Spill just onto the curved inner lip of the existing case. In the
// exported tube's local coordinates the 4:3 screen has half-width one.
function rim(mat: T.MeshStandardMaterial, toScreen: T.Matrix4, video: HTMLVideoElement) {
  const before = mat.onBeforeCompile, key = mat.customProgramCacheKey()
  const strength = { value: 0 }
  mat.onBeforeRender = () => { strength.value = video.paused || video.readyState < 2 ? .033 : .057 }
  mat.onBeforeCompile = (shader, renderer) => {
    before.call(mat, shader, renderer)
    shader.uniforms.toScreen = { value: toScreen }
    shader.uniforms.rimStrength = strength
    shader.vertexShader = 'uniform mat4 toScreen; varying vec3 tube;\n' +
      shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n tube = (toScreen * vec4(position, 1.)).xyz;')
    shader.fragmentShader = 'uniform float rimStrength; varying vec3 tube;\n' +
      shader.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        vec2 corner = max(abs(tube.xy) - vec2(.83, .58), 0.);
        float edge = abs(length(corner) - .15);
        float spill = (1. - smoothstep(.01, .12, edge)) * (1. - smoothstep(.13, .24, abs(tube.z)));
        totalEmissiveRadiance += vec3(.065, .16, 1.) * rimStrength * spill;`)
  }
  mat.customProgramCacheKey = () => key + '-studio-rim'
}

// Use the same diffuse/specular split as the live room. Only the pool
// of light under the neon needs a second sample, in linear light.
function bake(material: T.MeshStandardMaterial, base: Layer, glow?: Layer) {
  useBakedLight(material, base.texture, base.scale, .28)
  if (glow) {
    const setup = material.onBeforeCompile, key = material.customProgramCacheKey()
    material.onBeforeCompile = (shader, renderer) => {
      setup.call(material, shader, renderer)
      shader.uniforms.studioGlow = { value: glow.texture }
      shader.uniforms.studioScale = { value: glow.scale * Math.PI }
      shader.fragmentShader = 'uniform sampler2D studioGlow; uniform float studioScale;\n' +
        shader.fragmentShader.replace('ahLum = dot( lightMapIrradiance',
          'lightMapIrradiance += texture2D(studioGlow, vLightMapUv).rgb * studioScale; ahLum = dot( lightMapIrradiance')
    }
    material.customProgramCacheKey = () => key + '-studio-glow'
  }
  material.needsUpdate = true
}

export async function lighting(data: SceneData, video: HTMLVideoElement, own: Own, files: T.LoadingManager) {
  const maps = new T.TextureLoader(files)
  const hdr = new RGBELoader(files)
  const glowMaps: T.Texture[] = []
  const layer = async ({ url, scale }: { url: string; scale: number }): Promise<Layer> => {
    const texture = own(await maps.loadAsync(url))
    texture.flipY = false
    texture.colorSpace = T.SRGBColorSpace
    texture.channel = 1
    texture.generateMipmaps = false
    texture.minFilter = T.LinearFilter
    return { texture, scale }
  }
  const room = Promise.all(Object.entries(data.lightmaps ?? {}).map(async ([group, map]) => {
    const [base, glow] = await Promise.all([layer(map.night), map.neon && layer(map.neon)])
    // Reduce only the wall halo, preserving the reflected light on furniture.
    if (group === 'shell' && glow) glow.scale *= .38
    if (glow) glowMaps.push(glow.texture)
    return { group, base, glow }
  }))
  const url = data.reflections?.night.url
  const [groups, reflection] = await Promise.all([room, url ? hdr.loadAsync(url).then(own) : null])
  if (reflection) reflection.mapping = T.EquirectangularReflectionMapping

  function apply(root: T.Group) {
    prepareSign(root, own)
    const bound = new Map<string, T.MeshStandardMaterial>()
    root.updateMatrixWorld(true)
    const screen = root.getObjectByName('tv_screen')!
    for (const { group, base, glow } of groups) {
      const name = group === 'deck' ? 'static_deck' : group === 'crt' ? 'static_tv'
        : group.startsWith('monitor_') ? 'file_' + group : 'room_' + group
      const part = root.getObjectByName(name)
      if (!part) throw new Error('Missing baked geometry ' + name)
      const changed = new Set<T.MeshStandardMaterial>()
      part.traverse(obj => {
        const mesh = obj as Surface
        if (!mesh.isMesh || !mesh.geometry.attributes.uv1) return
        const key = group + '/' + mesh.material.name
        if (!bound.has(key)) bound.set(key, own(mesh.material.clone()))
        const mat = mesh.material = bound.get(key)!
        if (changed.has(mat)) return
        bake(mat, base, glow)
        if (group === 'crt') rim(mat, screen.matrixWorld.clone().invert().multiply(mesh.matrixWorld), video)
        changed.add(mat)
      })
    }
  }
  return { apply, reflection, glowMaps }
}

import { useLayoutEffect } from 'react'
import { useThree } from '@react-three/fiber'
import * as T from 'three'
import type { SceneData } from '@/lib/studio/session'

// Baked diffuse stays on the furniture. Only the moving parts and specular
// highlights need the nearby lights, with one soft shadow over the deck.
export default function Lamps({ data }: { data: SceneData }) {
  const gl = useThree(s => s.gl)
  const scene = useThree(s => s.scene)
  useLayoutEffect(() => {
    const exposure = gl.toneMappingExposure
    gl.toneMappingExposure = data.tone.exposure.night
    const group = new T.Group()
    const lights: T.Light[] = []
    for (const def of data.lamps.night) {
      if (def.bakedOnly) continue
      const color = new T.Color(...def.color)
      const light = def.type === 'directional' ? new T.DirectionalLight(color, def.intensity)
        : def.type === 'spot' ? new T.SpotLight(color, def.intensity, 0, def.angle, def.penumbra)
        : new T.PointLight(color, def.intensity)
      // Match the grab and lay under /room's lamps. The shelf spot was
      // overpowering the deck key, leaving orange shadows on moving hands.
      if (def.name === 'L_deck') {
        light.color.setRGB(.84, .80, .685)
        light.intensity = 14
      }
      if (def.name === 'L_picture') {
        light.color.setRGB(.92, .765, .60)
        light.intensity = 5.15
      }
      light.position.fromArray(def.position)
      if ('target' in light && def.target) {
        light.target.position.fromArray(def.target)
        group.add(light.target)
      }
      if (def.name === 'L_deck' && light instanceof T.SpotLight) {
        light.castShadow = true
        light.shadow.mapSize.set(1024, 1024)
        light.shadow.bias = -.00025
        light.shadow.normalBias = .001
        light.shadow.radius = 3
        light.shadow.camera.near = .3
        light.shadow.camera.far = 3
      }
      group.add(light)
      lights.push(light)
    }
    scene.add(group)
    return () => {
      scene.remove(group)
      lights.forEach(light => light.dispose())
      gl.toneMappingExposure = exposure
    }
  }, [data, gl, scene])
  return null
}

import * as T from 'three'

// Light rain and a little wind outside the window. The street is one picture
// nine metres behind the wall (PLATE in art/studio/shell.py); rain falls in
// front of it, and drops sit on the panes and bend it.
const PLATE = 'const vec4 PLATE = vec4(-1., -3., 13., 10.); const float FAR = -10.99;'
const NOISE = `
float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
`

type Layers = { plants: T.Texture; move: T.Texture }

export function weather(root: T.Object3D, own: <A extends { dispose(): void }>(r: A) => A, layers?: Layers) {
  const street = root.getObjectByName('outside') as T.Mesh<T.BufferGeometry, T.MeshStandardMaterial>
  const panes = root.getObjectByName('glass') as T.Mesh
  const picture = street.material.emissiveMap!
  const time = { value: 40 }, falling = { value: 1 }

  const view = own(new T.MeshBasicMaterial({ map: picture }))
  view.onBeforeCompile = shader => {
    Object.assign(shader.uniforms, { time, falling, plants: { value: layers?.plants }, moves: { value: layers?.move } })
    shader.vertexShader = 'varying vec3 place;\n' + shader.vertexShader.replace('#include <begin_vertex>',
      '#include <begin_vertex>\nplace = (modelMatrix * vec4(position, 1.)).xyz;')
    shader.fragmentShader = `uniform float time, falling; varying vec3 place;
      ${layers ? 'uniform sampler2D plants, moves;' : ''}
      ${NOISE}
      // One sheet of rain: columns, in each a short streak now and then.
      float sheet(vec2 p, float wide, float tall, float speed, float seed) {
        p.x += p.y * .11 + .05 * sin(time * .31 + seed);
        float column = floor(p.x / wide), h = hash(vec2(column, seed));
        float y = p.y / tall + time * speed / tall * (.85 + .3 * h) + h * 17.;
        float k = hash(vec2(column + seed * 7., floor(y)));
        float across = abs(fract(p.x / wide) - .5 - (k - .5) * .7) * wide;
        float px = fwidth(p.x), body = max(.008, px * .6);
        float along = fract(y);
        return step(.45, k) * (1. - smoothstep(body * .4, body, across)) * min(1., .012 / body)
          * smoothstep(0., .08, along) * (1. - smoothstep(.1, .34 + .2 * h, along));
      }
      ` + shader.fragmentShader.replace('#include <map_fragment>', `
      vec2 at = vMapUv;
      ${layers ? `
      vec4 still = texture2D(moves, at);
      float gust = .55 + .45 * sin(time * .37 + 1.7 * sin(time * .13));
      at.x += still.b * .0012 * sin(at.y * 900. + time * 5.);
      vec3 seen = texture2D(map, at).rgb;
      float phase = still.g * 40.;
      vec2 bend = still.r * vec2(gust * .011 + .005 * sin(time * 1.9 + phase) + .0022 * sin(time * 4.7 + phase * 2.3 + at.y * 60.), .003 * sin(time * 2.6 + phase));
      vec4 plant = texture2D(plants, vMapUv + bend);
      seen = mix(seen, plant.rgb, plant.a);` : 'vec3 seen = texture2D(map, at).rgb;'}
      // Rain shows where there is light behind it.
      vec3 glow = texture2D(map, vMapUv, 5.).rgb;
      float rain = sheet(place.xy, .16, 1.1, 7., 1.) * .5 + sheet(place.xy, .27, 1.9, 9.5, 2.) * .8 + sheet(place.xy, .55, 3.4, 13., 3.);
      seen += (glow * .6 + vec3(.008, .009, .012)) * rain * falling;
      diffuseColor.rgb *= seen;`)
  }
  view.customProgramCacheKey = () => 'studio-street' + (layers ? '-wind' : '')
  street.material = view as unknown as T.MeshStandardMaterial

  const wet = own(new T.ShaderMaterial({
    transparent: true, depthWrite: false, side: T.DoubleSide,
    uniforms: { map: { value: picture }, time },
    vertexShader: 'varying vec3 place; void main() { vec4 w = modelMatrix * vec4(position, 1.); place = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `uniform sampler2D map; uniform float time; varying vec3 place;
      ${PLATE} ${NOISE}
      float px;
      // A drop: where it is thick, and which way its surface leans.
      void drop(vec2 off, float r, float share, inout vec4 sum) {
        float d = length(off) / r, soft = clamp(px / r, .08, 1.);
        float m = (1. - smoothstep(1. - soft, 1. + soft * .5, d)) * share * min(1., r / px * .8);
        if (m > sum.w) sum = vec4(off / r, d, m);
      }
      // Beads that come, sit, and are gone again.
      void beads(vec2 p, float size, float seed, float none, inout vec4 sum) {
        vec2 id = floor(p / size), f = fract(p / size) - .5;
        float a = hash(id + seed), b = hash(id.yx + seed * 3.1), life = fract(time * .021 * (.6 + a) + b);
        float r = size * (.1 + .2 * b * b);
        drop((f - (vec2(fract(a * 7.), b) - .5) * .5) * size * vec2(1., .88), r, step(none, a) * smoothstep(0., .04, life) * (1. - smoothstep(.93, 1., life)), sum);
      }
      // One that grows heavy, runs, stops, runs on, and leaves small ones.
      void runs(vec2 p, inout vec4 sum) {
        float wide = .085, column = floor(p.x / wide), h = hash(vec2(column, 5.));
        float t = time * (.035 + .03 * h) + h * 9., turn = floor(t), go = fract(t), k = hash(vec2(column, turn));
        if (k < .5) return;
        float way = go + .045 * sin(go * 31.) + .02 * sin(go * 57. + h * 6.);
        float head = 2.85 - way * 2.1, x = (column + .5 + (k - .75) * 1.2) * wide;
        x += .004 * sin(p.y * 21. + k * 40.) + .002 * sin(p.y * 57. + k * 9.);
        vec2 off = vec2(p.x - x, p.y - head);
        drop(off * vec2(1., off.y > 0. ? .55 : 1.), .0068, 1., sum);
        float up = off.y;
        if (up > 0.) {
          float old = 1. - smoothstep(.0, .55, up);
          float row = floor(p.y / .016), q = hash(vec2(row, column + turn));
          drop(vec2(off.x - (q - .5) * .003, (fract(p.y / .016) - .5) * .016), .0012 + .0028 * q * q, old * step(.25, q), sum);
        }
      }
      void main() {
        vec2 p = place.xy;
        px = max(fwidth(p.x), fwidth(p.y));
        vec4 sum = vec4(0.);
        beads(p, .017, 1., .62, sum); beads(p + .37, .027, 2., .55, sum); beads(p + .71, .047, 3., .5, sum);
        runs(p, sum);
        if (sum.w < .01) discard;
        // Each drop is a small lens and shows the street upside down.
        vec3 ray = place - cameraPosition;
        vec2 to = place.xy + ray.xy / ray.z * (FAR - place.z) - sum.xy * vec2(2.6, 3.4);
        vec2 uv = (to - PLATE.xy) / PLATE.zw;
        uv = vec2(1. - abs(1. - uv.x), clamp(1. - uv.y, .002, .998));
        vec3 seen = texture2D(map, uv, 1.5).rgb;
        float edge = smoothstep(.45, 1., sum.z);
        seen = mix(texture2D(map, vec2(uv.x, .5), 7.).rgb, seen, .75) * (1.1 - .7 * edge) + vec3(.006);
        // The lamps of the room catch its upper edge.
        seen += vec3(.26, .17, .095) * pow(max(0., 1. - length(sum.xy - vec2(-.3, .42)) * 2.6), 2.);
        gl_FragColor = vec4(seen, sum.w * .9);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  }))
  const drops = new T.Mesh(panes.geometry, wet)
  drops.name = 'window_drops'
  drops.position.copy(panes.position)
  drops.position.z -= .012 // on the outside, behind the edge of the bars
  drops.quaternion.copy(panes.quaternion)
  drops.scale.copy(panes.scale)
  drops.renderOrder = 1
  panes.parent!.add(drops)

  return {
    /** Asks for frames while the window is seen, about thirty a second. */
    run(draw: () => void, calm: boolean) {
      falling.value = calm ? 0 : 1
      if (calm) return () => {}
      let frame = 0, last = 0
      const next = (now: number) => {
        frame = requestAnimationFrame(next)
        if (now - last < 30) return
        // Not the time a hidden page has been away.
        time.value += Math.min(.1, (now - last) / 1000)
        last = now
        if (street.visible || panes.visible) draw()
      }
      frame = requestAnimationFrame(next)
      return () => cancelAnimationFrame(frame)
    },
  }
}

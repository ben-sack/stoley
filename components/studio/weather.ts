import * as T from 'three'

// Light rain and a little wind outside the window. The street is one picture
// nine metres behind the wall (PLATE in art/studio/shell.py); rain falls in
// front of it, and drops sit on the panes and bend it (art/studio/drops.py).
const PLATE = 'const vec4 PLATE = vec4(-1., -3., 13., 10.); const float FAR = -10.99;'
const NOISE = `
float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
`

type Layers = { back: T.Texture; plants: T.Texture; move: T.Texture }

export function weather(root: T.Object3D, own: <A extends { dispose(): void }>(r: A) => A, water: T.Texture, { back, plants, move }: Layers) {
  const street = root.getObjectByName('outside') as T.Mesh<T.BufferGeometry, T.MeshStandardMaterial>
  const panes = root.getObjectByName('glass') as T.Mesh
  // The file's own picture is the older street; these layers hang the same way.
  const { wrapS, wrapT, channel, offset, repeat } = street.material.emissiveMap!
  for (const t of [back, plants, move]) {
    Object.assign(t, { flipY: false, wrapS, wrapT, channel, anisotropy: 4 })
    t.offset.copy(offset)
    t.repeat.copy(repeat)
    if (t !== move) t.colorSpace = T.SRGBColorSpace
  }
  const picture = back
  const time = { value: 40 }, falling = { value: 1 }

  const view = own(new T.MeshBasicMaterial({ map: picture }))
  view.onBeforeCompile = shader => {
    Object.assign(shader.uniforms, { time, falling, plants: { value: plants }, moves: { value: move } })
    shader.vertexShader = 'varying vec3 place;\n' + shader.vertexShader.replace('#include <begin_vertex>',
      '#include <begin_vertex>\nplace = (modelMatrix * vec4(position, 1.)).xyz;')
    shader.fragmentShader = `uniform float time, falling; varying vec3 place;
      uniform sampler2D plants, moves;
      ${NOISE}
      // One sheet of rain: columns, in each a short streak now and then.
      float sheet(vec2 p, float wide, float tall, float speed, float seed) {
        p.x += p.y * .11 + .05 * sin(time * .31 + seed);
        float column = floor(p.x / wide), h = hash(vec2(column, seed));
        float y = p.y / tall + time * speed / tall * (.85 + .3 * h) + h * 17.;
        float k = hash(vec2(column + seed * 7., floor(y)));
        float across = abs(fract(p.x / wide) - .5 - (k - .5) * .7) * wide;
        float px = fwidth(p.x), body = max(.009, px * 1.1);
        float along = fract(y);
        return step(.45, k) * (1. - smoothstep(body * .4, body, across)) * min(1., .016 / body)
          * smoothstep(0., .16, along) * (1. - smoothstep(.12, .3 + .2 * h, along));
      }
      ` + shader.fragmentShader.replace('#include <map_fragment>', `
      vec2 at = vMapUv;
      vec4 still = texture2D(moves, at);
      // Gusts come and go. The wet road shivers under the drops.
      float gust = .5 + .5 * sin(time * .37 + 1.7 * sin(time * .13));
      at += still.b * vec2(.0007 * sin(at.y * 700. + time * 4.), .0011 * sin(at.y * 420. - time * 3. + 9. * at.x));
      vec3 seen = texture2D(map, at).rgb;
      float phase = still.g * 40.;
      vec2 bend = still.r * vec2(.0015 + gust * .0075 + (.0012 + .0022 * gust) * sin(time * 1.7 + phase) + .0011 * sin(time * 4.3 + phase * 2.3 + at.y * 70.), .0016 * sin(time * 2.3 + phase + at.x * 50.));
      vec4 plant = texture2D(plants, vMapUv + bend);
      seen = mix(seen, plant.rgb, plant.a);
      // Rain shows where there is light behind it.
      vec3 glow = texture2D(map, vMapUv, 6.).rgb;
      float rain = sheet(place.xy, .07, .8, 6.5, 1.) * .35 + sheet(place.xy, .13, 1.3, 8.5, 2.) * .4 + sheet(place.xy, .31, 2.2, 11., 3.) * .45;
      seen += (glow * .6 + vec3(.008, .009, .012)) * rain * falling;
      diffuseColor.rgb *= seen;`)
  }
  view.customProgramCacheKey = () => 'studio-street'
  street.material = view as unknown as T.MeshStandardMaterial

  const wet = own(new T.ShaderMaterial({
    transparent: true, depthWrite: false, side: T.DoubleSide,
    uniforms: { map: { value: picture }, water: { value: water }, time },
    vertexShader: 'varying vec3 place; void main() { vec4 w = modelMatrix * vec4(position, 1.); place = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `uniform sampler2D map, water; uniform float time; varying vec3 place;
      ${PLATE} ${NOISE}
      // The street and what lies round it, seen from the pane that way.
      vec3 out_(vec3 ray, float blur) {
        vec2 to = place.xy + ray.xy / max(.12, -ray.z) * (place.z - FAR);
        vec2 uv = (to - PLATE.xy) / PLATE.zw;
        vec3 seen = texture2D(map, vec2(1. - abs(1. - abs(uv.x)), clamp(1. - uv.y, .02, .98)), blur).rgb;
        return seen * mix(.35, 1., smoothstep(-.45, .05, uv.y));
      }
      void main() {
        vec2 p = place.xy;
        float px = max(fwidth(p.x), fwidth(p.y));
        // Every pane has its own part of the sheet; the bars hide the seams.
        vec2 pane = floor((p - vec2(.74, 1.)) / vec2(.4, .43));
        vec2 at = p / .8 + vec2(hash(pane), hash(pane.yx + 9.));
        vec4 w = texture2D(water, at);
        float wet = w.b;
        vec2 lean = (w.rg * 255. - 128.) / 127. * 1.6;

        // Now and then one has grown too heavy. It runs, stops, runs on, takes
        // along what it meets, and the glass behind it fills again slowly.
        float wide = .2, column = floor(p.x / wide), h = hash(vec2(column, 5.));
        float t = time * (.022 + .018 * h) + h * 9., k = hash(vec2(column, floor(t))), go = fract(t);
        if (k > .35) {
          float fall = go * 1.6 + .05 * sin(go * 37. + h * 6.) + .018 * sin(go * 83.);
          float x = (column + .5 + (k - .67) * 1.1) * wide + .005 * sin(p.y * 17. + k * 40.) + .0022 * sin(p.y * 49. + k * 9.);
          vec2 off = vec2(p.x - x, p.y - (2.82 - fall * 1.45));
          float r = .0034 + .0012 * h, old = clamp(off.y / 1.1, 0., 1.);
          float path = (1. - smoothstep(r * .75, r * 1.05, abs(off.x))) * step(0., off.y);
          wet *= 1. - path * (1. - smoothstep(.35, .9, old));
          // The film it leaves breaks up into a few small beads.
          float row = floor(p.y / .011), q = hash(vec2(row, column + floor(t)));
          vec2 bead = vec2(off.x - (q - .5) * .0022, (fract(p.y / .011) - .35 - .3 * q) * .011);
          float br = (.0006 + .0017 * q * q) * step(0., off.y - .012) * (1. - smoothstep(.3, .8, old)) * step(.3, q);
          float bd = length(bead * vec2(1., .85)) / max(br, 1e-5), bm = (1. - smoothstep(.75, 1.2, bd)) * min(1., br / px * 1.5);
          if (bm > wet) { wet = bm; lean = -bead / max(br, 1e-5) * 1.1; }
          // The drop itself: round below, drawn out above.
          vec2 e = off / r * vec2(1. + .10 * sin(off.y * 900.), off.y > 0. ? .36 : .9);
          e.x *= 1. + .45 * max(0., e.y);
          float d = length(e), m = 1. - smoothstep(1. - min(.6, px / r), 1. + min(.3, px / r), d);
          if (m > wet) { wet = m; lean = -e * vec2(1.15, off.y > 0. ? .55 : 1.25); }
        }
        if (wet < .01) discard;
        // Water bends the light by a third of its lean. A drop is so round
        // that the whole street, upside down, goes into it.
        vec3 ray = normalize(place - cameraPosition);
        float steep = length(lean);
        vec3 seen = out_(normalize(ray + vec3(lean * .95, 0.)), 5.);
        // Much of the light in it is the sky's; without that it looks like dirt.
        seen = mix(mix(seen, vec3(dot(seen, vec3(.3, .6, .1))), .55), texture2D(map, vec2(.5, .22), 8.).rgb, .3);
        // Past a certain lean nothing of outside comes through.
        seen *= 1. - .6 * smoothstep(.95, 1.5, steep);
        gl_FragColor = vec4(seen, min(1., wet * 1.1) * .82);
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

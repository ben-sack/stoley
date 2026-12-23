import { CanvasTexture, LinearFilter, ShaderMaterial, Texture } from 'three'
import type { Television } from '../../../lib/after-hours/tv/player'
import { testCard } from './card'

// Work in display RGB up to the output conversion. Soften fine detail as the tube recedes.
const fragmentShader = `
varying vec2 face;
varying vec3 eye;
uniform sampler2D chart, movie;
uniform float heat, snow, seconds, aspect;
uniform bool noiseOnly, clip;

float grain(vec2 cell, float phase) {
  vec3 p = fract(vec3(cell,phase)*vec3(.1031,.1030,.0973));
  p += dot(p,p.yzx+33.33);
  return fract((p.x+p.y)*p.z);
}
void main() {
  vec2 p = face * 2. - 1.;
  float r = dot(p,p);
  vec2 q = p * (.955 + .052*r);
  vec2 beam = vec2(.012 + smoothstep(.02,.32,heat), .009 + smoothstep(.36,.96,heat));
  vec2 edge = abs(q) - beam;
  float raster = 1. - smoothstep(-.012,.012,max(edge.x,edge.y));
  vec2 st = .5 + .5*q/beam;
  float pitch = fwidth(st.y)*122.;
  float lines = 1. - .105 * (1.-smoothstep(.32,.65,pitch)) * cos(st.y*766.55);
  vec3 phosphor = cos(st.x*1256.64+vec3(0.,2.094,4.189));
  vec3 rgb = texture2D(chart,st).rgb;
  // A slow oscillator travels along the timing scale. No full-field pulses.
  vec2 mark = abs(st - vec2(.5+.13*sin(seconds*1.7),.1875));
  rgb += vec3(.96,.6,.28)*(1.-smoothstep(.009,.014,max(mark.x,mark.y*.6)));
  if (clip) {
    vec2 fit = vec2(max(1.,1./aspect),max(1.,aspect)) * (st-.5);
    rgb = max(abs(fit.x),abs(fit.y)) < .5 ? texture2D(movie,fit+.5).rgb : vec3(.025);
  }
  if (noiseOnly || snow > 0.) {
    vec2 cell = floor(st*vec2(238.,178.));
    float phase = seconds*2.;
    float a = mix(grain(cell,floor(phase)),grain(cell,floor(phase)+1.),smoothstep(0.,1.,fract(phase)));
    float n = .24+.5*a+.1*grain(vec2(cell.y,1.),0.);
    vec3 signal = n*vec3(.87,.97,1.);
    if (noiseOnly && abs(st.y-.45)<.035 && abs(st.x-.5)<.42) signal = texture2D(chart,st).rgb;
    rgb = mix(rgb,signal,noiseOnly ? 1. : snow);
  }
  rgb *= lines * (1. + .045*phosphor*(1.-smoothstep(.1,.4,pitch)));
  rgb = mix(vec3(.93,.83,.63),rgb,smoothstep(.32,.61,heat));
  rgb *= raster * smoothstep(0.,.26,heat) * (.56+.55*heat) * (1.-.19*r);
  // The shaded room reflected in the slightly convex faceplate.
  vec2 g = p + .48*eye.xy;
  float glint = 1.-smoothstep(.0,.43,length((g-vec2(-.59,.72))*vec2(.65,2.)));
  rgb += vec3(.033,.053,.056) + vec3(.14,.11,.085)*glint;
  gl_FragColor = vec4(pow(max(rgb,vec3(0.)),vec3(2.2)),1.);
  #include <colorspace_fragment>
}`

export function picture(tv: Television) {
  const chart = new CanvasTexture(testCard())
  const u = {
    chart: { value: chart }, movie: { value: null as Texture | null },
    heat: { value: 0 }, seconds: { value: 0 }, snow: { value: 0 }, aspect: { value: 1 },
    noiseOnly: { value: false }, clip: { value: false },
  }
  const material = new ShaderMaterial({
    toneMapped: false,
    uniforms: u, fragmentShader,
    vertexShader: `
      varying vec2 face;
      varying vec3 eye;
      void main() {
        face = uv;
        vec4 v = modelViewMatrix * vec4(position,1.);
        eye = normalize(-v.xyz);
        gl_Position = projectionMatrix * v;
      }`,
  })
  let lastTime = -1
  let movieChannel = -1
  // The poster, for a clip without a frame to show. The video element's own poster never reaches WebGL.
  let still: { src: string; texture: Texture | null; aspect: number } | null = null
  const showing = () => u.movie.value !== null && u.movie.value !== still?.texture
  function dropStill() {
    if (still?.texture && u.movie.value === still.texture) u.movie.value = null
    still?.texture?.dispose()
    still = null
  }
  function dropVideo() {
    if (showing()) u.movie.value!.dispose()
    u.movie.value = null
    lastTime = -1
  }
  function showStill(src: string | undefined) {
    if (still && still.src !== src) dropStill()
    if (src && !still) {
      const mine = (still = { src, texture: null as Texture | null, aspect: 1 })
      const image = new Image()
      image.onload = () => {
        if (still !== mine) return
        mine.texture = new Texture(image)
        mine.texture.minFilter = LinearFilter
        mine.texture.generateMipmaps = false
        mine.texture.needsUpdate = true
        mine.aspect = image.naturalWidth / image.naturalHeight * 0.75
      }
      image.src = src
    }
    if (showing()) dropVideo()
    u.movie.value = still?.texture ?? null
    u.aspect.value = still?.aspect ?? 1
  }
  const unsubscribe = tv.subscribe(() => {
    // Keep the last uploaded frame through the collapse or until snow covers it.
    const { frame } = tv.get()
    if (showing() && (frame.heat === 0 || movieChannel !== frame.picture)) dropVideo()
    if (still && frame.heat === 0) dropStill()
  })
  // Three calls this only for visible, in-frustum draws. Avoid a self-rescheduling
  // VideoTexture callback (Three r169 cannot cancel it on dispose).
  material.onBeforeRender = () => {
    const { frame } = tv.get()
    const source = tv.stations[frame.picture]
    u.heat.value = frame.heat
    u.seconds.value = tv.seconds
    u.snow.value = frame.snow
    u.noiseOnly.value = source.kind === 'static'
    u.clip.value = source.kind === 'clip'
    const el = tv.video
    if (source.kind !== 'clip' || frame.picture !== frame.target.channel) return
    // Waiting for Play: the poster stays, even if the browser has a frame ready.
    const held = tv.clip() === 'waiting'
    if (!el || el.error || el.readyState < 2 || held) {
      // Keep the last frame while the tube goes dark or a loop starts over.
      const last = showing() && !held && (!el || u.movie.value!.image === el && !el.error)
      if (!last) showStill(source.poster)
      return
    }
    if (!showing()) u.movie.value = null // from the poster to the first frame
    // Regular Texture storage in r169 uses width/height, not videoWidth/videoHeight.
    if (u.movie.value && (u.movie.value.image !== el || el.width !== el.videoWidth || el.height !== el.videoHeight)) dropVideo()
    if (!u.movie.value) {
      el.width = el.videoWidth
      el.height = el.videoHeight
      movieChannel = frame.picture
      const tex = new Texture(el)
      tex.minFilter = LinearFilter
      tex.generateMipmaps = false
      u.movie.value = tex
    }
    u.aspect.value = el.videoWidth / el.videoHeight * 0.75
    if (el.currentTime !== lastTime) {
      u.movie.value.needsUpdate = true
      lastTime = el.currentTime
    }
  }
  return { material, dispose() {
    unsubscribe()
    dropVideo()
    dropStill()
    chart.dispose()
    material.dispose()
  } }
}

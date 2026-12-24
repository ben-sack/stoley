import * as THREE from 'three'
import type { Clip } from '../content'
import { clamp, damp, daylight, ease, lerp, load, OBJECTS, pageShadow, reduced, Stage } from './stage'

const W = 0.672, H = 0.436, FOOT = 0.012, CORNER = 0.014

// The tube: his clip cropped to fill it, scan lines, a warm start, snow between channels. Same look as the television in After Hours, written for one picture.
const tube = `
varying vec2 vUv; uniform sampler2D movie; uniform float heat, snow, time, side; uniform vec2 crop;
float hash(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
void main(){
  vec2 p=vUv*2.-1.; float r=dot(p,p);
  vec2 q=p*(.95+.055*r), beam=vec2(.012+smoothstep(.02,.34,heat),.009+smoothstep(.36,.96,heat)), e=abs(q)-beam;
  float raster=1.-smoothstep(-.012,.012,max(e.x,e.y)); vec2 st=.5+.5*q/beam;
  vec2 up=mix(st,vec2(1.-st.y,st.x),side);
  vec3 c=texture2D(movie,(up-.5)*crop+.5).rgb;
  float pitch=fwidth(st.y)*130.; c*=1.-.13*(1.-smoothstep(.3,.7,pitch))*cos(st.y*816.);
  float n=hash(floor(st*vec2(240.,180.))+floor(time*24.)); c=mix(c,vec3(.75,.85,.9)*n,snow);
  c=mix(vec3(.9,.82,.66),c,smoothstep(.3,.65,heat));
  c*=raster*smoothstep(0.,.26,heat)*(1.-.2*r)*1.12;
  vec2 g=p-vec2(mix(-.55,.6,side),.66); c+=vec3(.05,.052,.05)+vec3(.13,.12,.1)*(1.-smoothstep(0.,.45,length(g*vec2(.6,1.7))));
  gl_FragColor=vec4(c,1.);
}`

export async function createTv(canvas: HTMLCanvasElement, video: HTMLVideoElement, first: Clip, page: string, onTap: () => void) {
  const st = new Stage(canvas), { scene, camera } = st, still = reduced(); scene.add(daylight(st, page, 0.62))
  const tl = new THREE.TextureLoader()
  const [set, up, side, panel] = await Promise.all([load('tv', st), pageShadow('tv-shadow-up', 1.7, 0.75), pageShadow('tv-shadow-side', 1.7, 0.75), tl.loadAsync(OBJECTS + 'tv-panel.webp')])
  panel.flipY = false; panel.colorSpace = THREE.SRGBColorSpace
  const body = new THREE.Group(); body.add(set); scene.add(body, up, side)
  // the model stands on its feet at 0 and its depth is centred: turn it about the middle of the cabinet
  set.position.y = -(FOOT + H / 2)
  const screen = set.getObjectByName('tv_screen') as THREE.Mesh, dial = set.getObjectByName('tv_knob_channel')!, power = set.getObjectByName('tv_knob_power')!
  set.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (m?.name === 'tv_plate') { m.map = panel; m.color.set('#ffffff'); m.metalness = 0.55; m.roughness = 0.5; m.needsUpdate = true } })
  const u = { movie: { value: null as THREE.Texture | null }, heat: { value: 0 }, snow: { value: 0 }, time: { value: 0 }, side: { value: first.upright ? 1 : 0 }, crop: { value: new THREE.Vector2(1, 1) } }
  screen.material = new THREE.ShaderMaterial({ uniforms: u, fragmentShader: tube, vertexShader: 'varying vec2 vUv; void main(){ vUv=vec2(uv.x,uv.y); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', toneMapped: false })

  // light from the screen on the page in front of it
  const gc = document.createElement('canvas'); gc.width = gc.height = 128; const gx = gc.getContext('2d')!, gr = gx.createRadialGradient(64, 64, 0, 64, 64, 64)
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.35, 'rgba(255,255,255,.42)'); gr.addColorStop(0.7, 'rgba(255,255,255,.1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); gx.fillStyle = gr; gx.fillRect(0, 0, 128, 128)
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 1.1), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(gc), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false })); glow.rotation.x = -Math.PI / 2; glow.position.set(0, 0.001, 0.3); scene.add(glow)
  const probe = document.createElement('canvas'); probe.width = probe.height = 4; const px = probe.getContext('2d', { willReadFrequently: true })!, light = new THREE.Color(0, 0, 0), seen = new THREE.Color(0, 0, 0); let asked = 0

  let clip = first, on = false, turn = first.upright ? 1 : 0, tip: { from: number; to: number; t: number } | null = null, snow = 0, notch = 0, film: THREE.Texture | null = null, stale: THREE.Texture | null = null, stamp = -1, tilt = 0, aim = 0
  const poster = new Map<string, THREE.Texture>()
  const show = (t: THREE.Texture, w: number, h: number) => { u.movie.value = t; const a = clip.upright ? 0.75 : 4 / 3, k = w / h; u.crop.value.set(k > a ? a / k : 1, k > a ? 1 : k / a); if (stale !== t) stale?.dispose(); stale = null }
  const stillOf = async (c: Clip) => { let t = poster.get(c.id); if (!t) { t = await tl.loadAsync(`/proto-a/clips/${c.id}.webp`); poster.set(c.id, t) } if (c === clip && !film) { show(t, c.w, c.h); st.wake() } }
  const drop = () => { if (film) { stale?.dispose(); stale = film } film = null; stamp = -1 } // the old picture stays on the tube until the next one is there
  st.own(() => { drop(); stale?.dispose(); poster.forEach((t) => t.dispose()) })

  st.update = (dt, time) => {
    let moving = false; u.time.value = time
    const heat = damp(u.heat.value, on ? 1 : 0, on ? 2.6 : 7, dt); u.heat.value = still ? (on ? 1 : 0) : Math.abs(heat - (on ? 1 : 0)) < 0.004 ? (on ? 1 : 0) : heat
    if (u.heat.value > 0 && u.heat.value < 1) moving = true
    snow = still ? 0 : Math.max(0, snow - dt * 2.4); u.snow.value = clamp(snow, 0, 1); if (snow > 0) moving = true
    if (video.readyState >= 2 && video.videoWidth > 0 && video.currentSrc.includes(`/${clip.id}.`)) {
      if (!film) { film = new THREE.Texture(video); film.minFilter = THREE.LinearFilter; film.generateMipmaps = false; video.width = video.videoWidth; video.height = video.videoHeight; show(film, video.videoWidth, video.videoHeight) }
      if (video.currentTime !== stamp) { stamp = video.currentTime; film.needsUpdate = true; if (time - asked > 0.12) { asked = time; try { px.drawImage(video, 0, 0, 4, 4); const d = px.getImageData(0, 0, 4, 4).data; let r = 0, g = 0, b = 0; for (let i = 0; i < 64; i += 4) { r += d[i]; g += d[i + 1]; b += d[i + 2] } seen.setRGB(r / 4080, g / 4080, b / 4080, THREE.SRGBColorSpace) } catch { /* keeps the last colour */ } } }
      if (!video.paused) moving = true
    }
    light.lerp(seen, 1 - Math.exp(-6 * dt)); (glow.material as THREE.MeshBasicMaterial).color.copy(light).multiplyScalar(0.95 * u.heat.value)
    if (tip) { tip.t += dt / 0.95; if (tip.t >= 1 || still) { turn = tip.to; tip = null } else { const t = tip.t, fall = t < 0.72 ? Math.pow(t / 0.72, 2.2) : 1 - Math.sin(((t - 0.72) / 0.28) * Math.PI) * 0.045; turn = lerp(tip.from, tip.to, fall) } moving = true }
    // it rolls over its lower corner, so that corner never leaves the page
    const a = (turn * Math.PI) / 2, c = Math.abs(Math.cos(a)), s = Math.abs(Math.sin(a)), foot = FOOT * (1 - ease(turn, 0, 0.2))
    body.rotation.z = a; body.position.set(lerp(0, 0.02, turn), (H / 2 - CORNER) * c + (W / 2 - CORNER) * s + CORNER + foot, 0)
    u.side.value = turn > 0.5 ? 1 : 0
    ;(up.material as THREE.MeshBasicMaterial).opacity = 0.75 * (1 - ease(turn, 0, 0.7)); (side.material as THREE.MeshBasicMaterial).opacity = 0.75 * ease(turn, 0.3, 1); side.position.x = 0.02
    dial.rotation.z = damp(dial.rotation.z, -notch * (Math.PI / 6), 16, dt); power.rotation.z = damp(power.rotation.z, on ? -0.55 : 0, 16, dt)
    if (Math.abs(dial.rotation.z + notch * (Math.PI / 6)) > 0.01) moving = true
    tilt = still ? 0 : damp(tilt, aim, 5, dt); body.rotation.y = tilt; if (Math.abs(tilt - aim) > 0.002) moving = true
    return moving
  }
  st.fit = (w, h) => {
    camera.fov = 22; const t = Math.tan((11 * Math.PI) / 180), dist = Math.max(0.43 / (t * (w / h)), 0.44 / t), el = 0.17, yaw = -0.24
    camera.position.set(Math.sin(yaw) * Math.cos(el) * dist, 0.3 + Math.sin(el) * dist, Math.cos(yaw) * Math.cos(el) * dist); camera.lookAt(0.01, 0.31, 0)
  }
  const move = (e: PointerEvent) => { if (e.pointerType !== 'mouse') return; const r = canvas.getBoundingClientRect(); aim = clamp(((e.clientX - r.left) / r.width - 0.5) * 0.36, -0.2, 0.2); st.wake() }, leave = () => { aim = 0; st.wake() }
  canvas.addEventListener('pointermove', move); canvas.addEventListener('pointerleave', leave); canvas.addEventListener('click', onTap)
  const played = () => st.wake(); video.addEventListener('playing', played); video.addEventListener('loadeddata', played)
  st.own(() => { canvas.removeEventListener('pointermove', move); canvas.removeEventListener('pointerleave', leave); canvas.removeEventListener('click', onTap); video.removeEventListener('playing', played); video.removeEventListener('loadeddata', played) })
  await stillOf(first); st.resize(); st.draw()
  return {
    power(yes: boolean) { on = yes; st.wake(1) },
    tune(c: Clip, index: number) {
      if (c === clip) return
      clip = c; drop(); snow = 1.25; notch = index; void stillOf(c)
      const to = c.upright ? 1 : 0; if (to !== (tip?.to ?? turn)) tip = { from: turn, to, t: 0 }
      st.wake(1)
    },
    end: () => st.end(),
  }
}
export type TvStage = Awaited<ReturnType<typeof createTv>>

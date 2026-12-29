import * as THREE from 'three'
import type { Clip } from '../content'
import { breathe, clamp, damp, daylight, load, OBJECTS, pageShadow, picture, reduced, Stage } from './stage'

const H = 0.436, FOOT = 0.012

// The tube: the whole clip in the middle, whatever its shape, a soft copy of it filling the rest, scan lines, a warm start, snow between channels. Same look as the television in After Hours, written for one picture.
const tube = `
varying vec2 vUv; uniform sampler2D movie, soft; uniform float heat, snow, time; uniform vec2 crop, fit;
float hash(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
void main(){
  vec2 p=vUv*2.-1.; float r=dot(p,p);
  vec2 q=p*(.95+.055*r), beam=vec2(.012+smoothstep(.02,.34,heat),.009+smoothstep(.36,.96,heat)), e=abs(q)-beam;
  float raster=1.-smoothstep(-.012,.012,max(e.x,e.y)); vec2 st=.5+.5*q/beam;
  vec2 m=(st-.5)/fit, room=(.5-abs(m))*fit, w=(st-.5)*crop+.5, o=vec2(.5/16.,.5/12.);
  vec3 c=(texture2D(soft,w+o).rgb+texture2D(soft,w-o).rgb+texture2D(soft,w+vec2(o.x,-o.y)).rgb+texture2D(soft,w+vec2(-o.x,o.y)).rgb)*.13;
  c=mix(c,texture2D(movie,m+.5).rgb,smoothstep(0.,.012,fit.x<fit.y?room.x:room.y));
  float pitch=fwidth(st.y)*130.; c*=1.-.13*(1.-smoothstep(.3,.7,pitch))*cos(st.y*816.);
  float n=hash(floor(st*vec2(240.,180.))+floor(time*24.)); c=mix(c,vec3(.75,.85,.9)*n,snow);
  c=mix(vec3(.9,.82,.66),c,smoothstep(.3,.65,heat));
  c*=raster*smoothstep(0.,.26,heat)*(1.-.2*r)*1.12;
  vec2 g=p-vec2(-.55,.66); c+=vec3(.05,.052,.05)+vec3(.13,.12,.1)*(1.-smoothstep(0.,.45,length(g*vec2(.6,1.7))));
  gl_FragColor=vec4(c,1.);
}`

export async function createTv(canvas: HTMLCanvasElement, video: HTMLVideoElement, first: Clip, page: string, onTap: () => void) {
  const st = new Stage(canvas), { scene, camera } = st, still = reduced(); await breathe(); scene.add(daylight(st, page, 0.62)); await breathe()
  const [set, shadow, panel] = await Promise.all([load('tv', st), pageShadow('tv-shadow-up', 1.7, 0.75), picture(OBJECTS + 'tv-panel.webp', { flip: false, srgb: true })])
  const body = new THREE.Group(); body.add(set); scene.add(body, shadow)
  // the model stands on its feet at 0 and its depth is centred: turn it about the middle of the cabinet
  set.position.y = -(FOOT + H / 2); body.position.y = FOOT + H / 2
  const screen = set.getObjectByName('tv_screen') as THREE.Mesh, dial = set.getObjectByName('tv_knob_channel')!, power = set.getObjectByName('tv_knob_power')!
  set.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (m?.name === 'tv_plate') { m.map = panel; m.color.set('#ffffff'); m.metalness = 0.55; m.roughness = 0.5; m.needsUpdate = true } })
  const u = { movie: { value: null as THREE.Texture | null }, heat: { value: 0 }, snow: { value: 0 }, time: { value: 0 }, soft: { value: null as THREE.Texture | null }, crop: { value: new THREE.Vector2(1, 1) }, fit: { value: new THREE.Vector2(1, 1) } }
  screen.material = new THREE.ShaderMaterial({ uniforms: u, fragmentShader: tube, vertexShader: 'varying vec2 vUv; void main(){ vUv=vec2(uv.x,uv.y); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', toneMapped: false })

  // light from the screen on the page in front of it
  const gc = document.createElement('canvas'); gc.width = gc.height = 128; const gx = gc.getContext('2d')!, gr = gx.createRadialGradient(64, 64, 0, 64, 64, 64)
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.35, 'rgba(255,255,255,.42)'); gr.addColorStop(0.7, 'rgba(255,255,255,.1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); gx.fillStyle = gr; gx.fillRect(0, 0, 128, 128)
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 1.1), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(gc), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false })); glow.rotation.x = -Math.PI / 2; glow.position.set(0, 0.001, 0.3); scene.add(glow)
  // the clip at 16 by 12: fills the glass around a tall clip, and gives the light its colour
  const probe = document.createElement('canvas'); probe.width = 16; probe.height = 12; const px = probe.getContext('2d', { willReadFrequently: true })!, light = new THREE.Color(0, 0, 0), seen = new THREE.Color(0, 0, 0); let asked = 0, fresh = true
  const soft = new THREE.CanvasTexture(probe); soft.colorSpace = THREE.NoColorSpace; soft.generateMipmaps = false; soft.minFilter = THREE.LinearFilter; u.soft.value = soft; st.own(() => soft.dispose())
  const blur = (from: CanvasImageSource) => { px.globalAlpha = fresh ? 1 : 0.35; fresh = false; px.drawImage(from, 0, 0, 16, 12); soft.needsUpdate = true }

  let clip = first, on = false, snow = 0, notch = 0, film: THREE.Texture | null = null, stale: THREE.Texture | null = null, stamp = -1, tilt = 0, aim = 0
  const poster = new Map<string, THREE.Texture>()
  const show = (t: THREE.Texture, w: number, h: number) => { u.movie.value = t; const a = 4 / 3, k = w / h; u.crop.value.set(k > a ? a / k : 1, k > a ? 1 : k / a); u.fit.value.set(k > a ? 1 : k / a, k > a ? a / k : 1); if (stale !== t) stale?.dispose(); stale = null }
  const stillOf = async (c: Clip) => { let t = poster.get(c.id); if (!t) { t = await picture(`/proto-a/clips/${c.id}.webp`); poster.set(c.id, t) } if (c === clip && !film) { show(t, c.w, c.h); fresh = true; const i = new Image(); i.onload = () => { if (c === clip && !film) { fresh = true; blur(i); fresh = true; st.wake() } }; i.src = `/proto-a/clips/${c.id}.webp`; st.wake() } }
  const drop = () => { if (film) { stale?.dispose(); stale = film } film = null; stamp = -1 } // the old picture stays on the tube until the next one is there
  st.own(() => { drop(); stale?.dispose(); poster.forEach((t) => t.dispose()) })

  const perFrame = 'requestVideoFrameCallback' in video
  st.update = (dt, time) => {
    let moving = false; u.time.value = time
    const heat = damp(u.heat.value, on ? 1 : 0, on ? 2.6 : 7, dt); u.heat.value = still ? (on ? 1 : 0) : Math.abs(heat - (on ? 1 : 0)) < 0.004 ? (on ? 1 : 0) : heat
    if (u.heat.value > 0 && u.heat.value < 1) moving = true
    snow = still ? 0 : Math.max(0, snow - dt * 2.4); u.snow.value = clamp(snow, 0, 1); if (snow > 0) moving = true
    if (video.readyState >= 2 && video.videoWidth > 0 && video.currentSrc.includes(`/${clip.id}.`)) {
      if (!film) { film = new THREE.Texture(video); film.minFilter = THREE.LinearFilter; film.generateMipmaps = false; video.width = video.videoWidth; video.height = video.videoHeight; show(film, video.videoWidth, video.videoHeight) }
      if (video.currentTime !== stamp) { stamp = video.currentTime; film.needsUpdate = true; if (time - asked > 0.15) { asked = time; try { blur(video); const d = px.getImageData(0, 0, 16, 12).data; let r = 0, g = 0, b = 0; for (let i = 0; i < 768; i += 4) { r += d[i]; g += d[i + 1]; b += d[i + 2] } seen.setRGB(r / 48960, g / 48960, b / 48960, THREE.SRGBColorSpace) } catch { /* keeps the last colour */ } } }
      if (!video.paused && !perFrame) moving = true
    }
    light.lerp(seen, 1 - Math.exp(-6 * dt)); (glow.material as THREE.MeshBasicMaterial).color.copy(light).multiplyScalar(0.95 * u.heat.value)
    dial.rotation.z = damp(dial.rotation.z, -notch * (Math.PI / 6), 16, dt); power.rotation.z = damp(power.rotation.z, on ? -0.55 : 0, 16, dt)
    if (Math.abs(dial.rotation.z + notch * (Math.PI / 6)) > 0.01) moving = true
    tilt = still ? 0 : damp(tilt, aim, 5, dt); body.rotation.y = tilt; if (Math.abs(tilt - aim) > 0.002) moving = true
    return moving
  }
  st.fit = (w, h) => {
    camera.fov = 22; const t = Math.tan((11 * Math.PI) / 180), dist = Math.max(0.44 / (t * (w / h)), 0.33 / t), el = 0.17, yaw = -0.24
    camera.position.set(Math.sin(yaw) * Math.cos(el) * dist, 0.21 + Math.sin(el) * dist, Math.cos(yaw) * Math.cos(el) * dist); camera.lookAt(0.01, 0.22, 0)
  }
  const move = (e: PointerEvent) => { if (e.pointerType !== 'mouse') return; const r = canvas.getBoundingClientRect(); aim = clamp(((e.clientX - r.left) / r.width - 0.5) * 0.36, -0.2, 0.2); st.wake() }, leave = () => { aim = 0; st.wake() }
  canvas.addEventListener('pointermove', move); canvas.addEventListener('pointerleave', leave); canvas.addEventListener('click', onTap)
  // where the browser says when the film has a new picture, draw then and not in between
  let ask = 0
  const next = () => { st.wake(0); ask = video.requestVideoFrameCallback(next) }
  if (perFrame) { ask = video.requestVideoFrameCallback(next); st.own(() => video.cancelVideoFrameCallback(ask)) }
  const played = () => st.wake(); video.addEventListener('playing', played); video.addEventListener('loadeddata', played)
  st.own(() => { canvas.removeEventListener('pointermove', move); canvas.removeEventListener('pointerleave', leave); canvas.removeEventListener('click', onTap); video.removeEventListener('playing', played); video.removeEventListener('loadeddata', played) })
  await stillOf(first); await st.start()
  return {
    power(yes: boolean) { on = yes; st.wake(1) },
    tune(c: Clip, index: number) {
      if (c === clip) return
      clip = c; drop(); fresh = true; snow = 1.25; notch = index; void stillOf(c)
      st.wake(1)
    },
    end: () => st.end(),
  }
}
export type TvStage = Awaited<ReturnType<typeof createTv>>

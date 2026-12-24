import * as THREE from 'three'
import { damp, lerp, reduced, Stage } from './stage'

// Prints lying on the page. The page lays them out as buttons with pictures; this draws the same sheets on top, as paper that can bend. One unit is one CSS pixel.
const bend = `
uniform vec2 size, dir; uniform float lift, rise, curl;
vec3 sheet(vec2 p, out vec3 n){
  vec2 q=p/size*2.; float s=clamp(dot(q,dir)/max(abs(dir.x)+abs(dir.y),.001)*.5+.5,0.,1.);
  float k=lift*min(size.x,size.y), h=k*s*s*s, dh=k*3.*s*s*.5/max(abs(dir.x)+abs(dir.y),.001);
  vec2 g=dh*dir*2./size;
  float c=curl*(q.x*q.x*q.x*q.x*.6+q.y*q.y*q.y*q.y); h+=c+rise; g+=curl*vec2(4.*.6*q.x*q.x*q.x,4.*q.y*q.y*q.y)*2./size;
  n=normalize(vec3(-g,1.)); return vec3(p-g*h*.35,h);
}`
const sheetV = `${bend} varying vec2 vUv; varying vec3 vN; uniform float turn; void main(){ vUv=uv; vec3 n,p=sheet(position.xy,n); vN=mat3(modelMatrix)*n; gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.); }`
const sheetF = `varying vec2 vUv; varying vec3 vN; uniform sampler2D map; uniform float edge; uniform vec2 size; void main(){
  vec3 n=normalize(vN), l=normalize(vec3(-.42,.62,.72)); float d=max(dot(n,l),0.)/.7027; vec3 c=texture2D(map,vUv).rgb;
  vec2 b=min(vUv,1.-vUv)*size; float rim=min(b.x,b.y); if(edge>0.){ vec2 i=(vUv-.5)*size/(size-edge*2.)+.5; float aa=max(fwidth(rim),.001); c=mix(vec3(.955,.935,.895),texture2D(map,clamp(i,0.,1.)).rgb,smoothstep(edge-aa,edge+aa,rim)); }
  float sh=pow(max(dot(reflect(-l,n),vec3(0.,0.,1.)),0.),22.)*.16; c=c*mix(.35,1.,d)+sh*smoothstep(.02,.12,length(n.xy)); c*=1.-.1*(1.-smoothstep(0.,1.6,rim));
  gl_FragColor=vec4(c,1.); }`
// The same sheet, thrown down along the light, softer and paler the higher it is
const shadeV = `${bend} varying vec2 vP; varying float vH; uniform float grow; void main(){ vec2 e=position.xy*(1.+grow*2./size); vec3 n,p=sheet(clamp(e,-size*.5,size*.5),n); vH=p.z; vP=e; vec4 w=modelMatrix*vec4(e,0.,1.); w.xy+=vec2(.40,-.62)*(p.z+2.5); w.z=0.; gl_Position=projectionMatrix*viewMatrix*w; }`
const shadeF = `varying vec2 vP; varying float vH; uniform vec2 size; void main(){ float b=3.+vH*.55; vec2 d=abs(vP)-size*.5+b*.35; float o=length(max(d,0.))+min(max(d.x,d.y),0.); float a=1.-smoothstep(-b,b,o); gl_FragColor=vec4(.02,.02,.09,a*.55/(1.+vH*.016)); }`

interface Sheet { el: HTMLElement; g: THREE.Group; u: Record<string, THREE.IUniform>; lift: number; rise: number; goal: number; dir: THREE.Vector2; to: THREE.Vector2; order: number; seed: number; meshes: THREE.Mesh[] }

export async function createPapers(canvas: HTMLCanvasElement, prints: HTMLElement[]) {
  const st = new Stage(canvas, { tone: false }), still = reduced(), tl = new THREE.TextureLoader(), F = 2600
  st.renderer.outputColorSpace = THREE.LinearSRGBColorSpace // pictures pass through unchanged
  const maps = await Promise.all(prints.map((p) => tl.loadAsync((p.querySelector('img') as HTMLImageElement).currentSrc || p.querySelector('img')!.src)))
  const plane = new THREE.PlaneGeometry(1, 1, 22, 28)
  const sheets: Sheet[] = prints.map((el, i) => {
    const map = maps[i]; map.anisotropy = 4; map.colorSpace = THREE.NoColorSpace
    const u = { map: { value: map }, size: { value: new THREE.Vector2(1, 1) }, dir: { value: new THREE.Vector2(1, 1) }, lift: { value: 0 }, rise: { value: 0 }, curl: { value: 1.5 + (i * 7) % 5 }, grow: { value: 34 }, edge: { value: 0 }, turn: { value: 0 } }
    const shade = new THREE.Mesh(plane.clone(), new THREE.ShaderMaterial({ uniforms: u, vertexShader: shadeV, fragmentShader: shadeF, transparent: true, depthTest: false, depthWrite: false }))
    const face = new THREE.Mesh(shade.geometry, new THREE.ShaderMaterial({ uniforms: u, vertexShader: sheetV, fragmentShader: sheetF, transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide }))
    shade.frustumCulled = face.frustumCulled = false
    const g = new THREE.Group(); g.add(shade, face); st.scene.add(g)
    return { el, g, u, lift: 0, rise: 0, goal: 0, dir: new THREE.Vector2(0.8, 0.6), to: new THREE.Vector2(0.8, 0.6), order: i, seed: i * 1.9, meshes: [shade, face] }
  })
  let top = prints.length, wind = 0, lastY = scrollY
  const place = () => sheets.forEach((s) => {
    const w = s.el.offsetWidth, h = s.el.offsetHeight, x = s.el.offsetLeft + w / 2 - st.width / 2, y = st.height / 2 - s.el.offsetTop - h / 2, turn = parseFloat(getComputedStyle(s.el).getPropertyValue('--r')) || 0
    if (s.u.size.value.x !== w || s.u.size.value.y !== h) { const p = plane.getAttribute('position'), q = s.meshes[0].geometry.getAttribute('position') as THREE.BufferAttribute; for (let i = 0; i < p.count; i++) q.setXY(i, p.getX(i) * w, p.getY(i) * h); q.needsUpdate = true }
    s.u.size.value.set(w, h); s.u.edge.value = parseFloat(s.el.dataset.edge ?? '0') * (w / 300); s.g.position.set(x, y, 0); s.g.rotation.z = (-turn * Math.PI) / 180
  })
  const stack = () => sheets.forEach((s) => s.meshes.forEach((m, k) => { m.renderOrder = s.order * 2 + k }))
  st.fit = (w, h) => { st.camera.fov = (2 * Math.atan(h / 2 / F) * 180) / Math.PI; st.camera.near = F / 4; st.camera.far = F * 2; st.camera.position.set(0, 0, F); place() }
  st.update = (dt, time) => {
    let moving = false
    wind = damp(wind, 0, 3.4, dt); if (Math.abs(wind) > 0.004) moving = true
    for (const s of sheets) {
      const flutter = still ? 0 : wind * (0.55 + 0.45 * Math.sin(time * 9 + s.seed)), goal = Math.max(s.goal, 0)
      s.lift = damp(s.lift, goal * 0.34, 9, dt); s.rise = damp(s.rise, goal * 16, 10, dt)
      s.dir.lerp(s.to, 1 - Math.exp(-10 * dt)); s.u.lift.value = s.lift + flutter * 0.16; s.u.rise.value = s.rise; (s.u.dir.value as THREE.Vector2).copy(s.dir)
      if (Math.abs(s.lift - goal * 0.34) > 0.001 || s.dir.distanceTo(s.to) > 0.01) moving = true
    }
    return moving
  }
  const own = (t: EventTarget, k: string, f: (e: any) => void, o?: AddEventListenerOptions) => { t.addEventListener(k, f, o); st.own(() => t.removeEventListener(k, f)) }
  own(window, 'scroll', () => { const v = scrollY - lastY; lastY = scrollY; if (still) return; wind = lerp(wind, Math.min(1, Math.abs(v) / 90), 0.35); st.wake() }, { passive: true })
  sheets.forEach((s) => {
    const up = () => { s.goal = still ? 0.25 : 1; if (s.order !== top) { s.order = ++top; s.el.style.zIndex = String(top) } stack(); st.wake() }, down = () => { s.goal = 0; st.wake() }
    own(s.el, 'pointerenter', (e: PointerEvent) => { if (e.pointerType === 'mouse') up() }); own(s.el, 'pointerleave', down); own(s.el, 'focus', up); own(s.el, 'blur', down); own(s.el, 'pointerdown', up); own(s.el, 'pointercancel', down)
    own(s.el, 'pointermove', (e: PointerEvent) => {
      const r = s.el.getBoundingClientRect(), x = e.clientX - (r.left + r.width / 2), y = -(e.clientY - (r.top + r.height / 2)), a = -s.g.rotation.z
      const c = Math.cos(a), n = Math.sin(a), v = new THREE.Vector2(x * c - y * n, x * n + y * c); if (v.length() > 12) s.to.copy(v.normalize()); st.wake()
    })
  })
  stack(); st.resize(); place(); st.draw(); st.wake(0.5)
  return { point(id: string | null) { sheets.forEach((s) => { s.goal = s.el.dataset.id === id ? 1 : 0; if (s.goal) { s.order = ++top; s.el.style.zIndex = String(top) } }); stack(); st.wake() }, end: () => st.end() }
}
export type PaperStage = Awaited<ReturnType<typeof createPapers>>

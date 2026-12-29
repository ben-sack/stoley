import * as THREE from 'three'
import type { Release } from '../content'
import { clamp, damp, daylight, ease, lerp, breathe, load, OBJECTS, pageShadow, picture, reduced, Stage } from './stage'

// Real sizes in metres. Crate and deck are ours (art/proto-a/objects.py); the arm's angles are those of After Hours (lib/after-hours/scene-manifest.ts).
const S = 0.315, FLOOR = 0.0175, FIRST = 0.185, GAP = 0.0243
const ARM = { rest: 0, outer: -0.572, inner: -0.948, lift: -0.035 }
const SPINDLE = new THREE.Vector3(-0.055, 0.1263, 0)
const TURN = (100 / 3 / 60) * Math.PI * 2

interface Pose { p: THREE.Vector3; q: THREE.Quaternion }
const pose = (): Pose => ({ p: new THREE.Vector3(), q: new THREE.Quaternion() })
const E3 = new THREE.Euler()

function whiteLabel(r: Release) {
  // No cover was supplied for this one: a plain card sleeve with the title on it, not an invented cover
  const c = document.createElement('canvas'); c.width = c.height = 512
  const g = c.getContext('2d')!, f = getComputedStyle(document.querySelector('.pa')!)
  g.fillStyle = '#b98f5f'; g.fillRect(0, 0, 512, 512)
  for (let i = 0; i < 2600; i++) { g.fillStyle = `rgba(${i % 2 ? '70,40,15' : '255,230,190'},.07)`; g.fillRect((i * 197.3) % 512, (i * 89.7) % 512, 9, 1) }
  g.fillStyle = '#f7efe0'; g.fillRect(56, 60, 400, 168); g.fillStyle = '#17100c'
  g.font = `44px ${f.getPropertyValue('--display')}`; const [a, b] = r.title.split(' / '); g.fillText(`${a} /`, 80, 122); g.fillText(b ?? '', 80, 170)
  g.font = `24px ${f.getPropertyValue('--text')}`; g.fillText(`Stoley ${r.by ?? ''}`, 80, 206)
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t
}

/** Grooves stretch highlights across them: the two bright wedges of real vinyl. */
function grooves() {
  const n = 128, d = new Uint8Array(n * n * 4)
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const a = Math.atan2(y - n / 2 + 0.5, x - n / 2 + 0.5) + Math.PI / 2; d.set([(Math.cos(a) * 0.5 + 0.5) * 255, (Math.sin(a) * 0.5 + 0.5) * 255, 255, 255], (y * n + x) * 4) }
  const t = new THREE.DataTexture(d, n, n); t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t
}
function disc() {
  const g = new THREE.LatheGeometry([[0.0036, 0.002], [0.0505, 0.002], [0.0525, 0.0017], [0.1455, 0.0017], [0.1495, 0.002], [0.1508, 0.0013], [0.1508, 0.0008], [0.1495, 0], [0.0036, 0]].map(([x, y]) => new THREE.Vector2(x, y)).reverse(), 128)
  const p = g.getAttribute('position'), uv = g.getAttribute('uv'); for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / 0.3016 + 0.5, p.getZ(i) / 0.3016 + 0.5)
  return g
}

export interface MusicEvents { browse(i: number): void; choose(i: number): void; landed(i: number): void; deck(): void }

export async function createMusic(canvas: HTMLCanvasElement, releases: Release[], on: MusicEvents, page: string) {
  const st = new Stage(canvas), { scene, camera } = st, still = reduced()
  await breathe(); const key = daylight(st, page); scene.add(key); await breathe()
  st.renderer.shadowMap.enabled = true; st.renderer.shadowMap.type = THREE.PCFShadowMap; st.renderer.shadowMap.autoUpdate = false // see `update`: a turning record is round, its shadow stays
  key.castShadow = true; key.shadow.mapSize.setScalar(matchMedia('(pointer: coarse)').matches ? 1024 : 2048); key.shadow.radius = 12; key.shadow.bias = -0.0006; key.shadow.normalBias = 0.002
  Object.assign(key.shadow.camera, { left: -0.95, right: 0.95, top: 0.95, bottom: -0.95, near: 0.5, far: 6 })

  const aniso = Math.min(8, st.renderer.capabilities.getMaxAnisotropy())
  const flat = (n: string) => picture(OBJECTS + n).then((t) => { t.anisotropy = aniso; return t })
  const [deck, crate, deckS, crateS, vinylMap, vinylRough, logo, ...covers] = await Promise.all([load('deck', st), load('crate', st), pageShadow('deck-shadow', 1.3, 0.62), pageShadow('crate-shadow', 1.3, 0.62), flat('vinyl.webp'), flat('vinyl-rough.webp'), picture('/proto-a/photos/logo-cream.webp', { flip: false }),
    ...releases.map(async (r) => { const t = r.cover ? await picture(r.cover) : whiteLabel(r); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = aniso; return t })])
  vinylMap.colorSpace = logo.colorSpace = THREE.SRGBColorSpace

  await breathe()
  // ---------------------------------------------------------------- furniture
  const D = new THREE.Group(), C = new THREE.Group(); D.add(deck, deckS); C.add(crate, crateS); scene.add(D, C)
  deck.traverse((o) => { o.receiveShadow = true }); crate.traverse((o) => {
    o.receiveShadow = true; const m = o as THREE.Mesh, x = m.material as THREE.MeshStandardMaterial
    if (m.isMesh && x.name === 'crate_logo') { x.map = logo; x.transparent = true; x.color.set('#ffffff'); x.polygonOffset = true; x.polygonOffsetFactor = -2 }
  })
  const platter = deck.getObjectByName('tt_platter')!, arm = deck.getObjectByName('tt_tonearm')!
  arm.rotation.order = 'YXZ'; arm.traverse((o) => { o.castShadow = true })
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(6, 6), new THREE.ShadowMaterial({ color: '#150800', opacity: 0.34 })); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; ground.renderOrder = -1; ground.position.y = 0.0002; scene.add(ground)

  // ---------------------------------------------------------------- sleeves and records
  const board = new THREE.BoxGeometry(S, S, 0.0042).translate(0, S / 2, 0), face = new THREE.PlaneGeometry(S - 0.001, S - 0.001).translate(0, S / 2, 0.00222)
  const card = new THREE.MeshStandardMaterial({ color: '#cfc4b2', roughness: 0.85 }), discG = disc(), labelG = new THREE.CircleGeometry(0.05, 64).rotateX(-Math.PI / 2).translate(0, 0.00215, 0)
  const vinyl = new THREE.MeshPhysicalMaterial({ map: vinylMap, roughnessMap: vinylRough, roughness: 0.9, anisotropy: 0.85, anisotropyMap: grooves() })
  const items = releases.map((_, i) => {
    const sleeve = new THREE.Group(), b = new THREE.Mesh(board, card), f = new THREE.Mesh(face, new THREE.MeshStandardMaterial({ map: covers[i], roughness: 0.52, envMapIntensity: 0.8 }))
    b.castShadow = b.receiveShadow = f.receiveShadow = true; sleeve.add(b, f); f.userData.i = b.userData.i = i; scene.add(sleeve)
    const record = new THREE.Group(), d = new THREE.Mesh(discG, vinyl), l = new THREE.Mesh(labelG, new THREE.MeshStandardMaterial({ map: covers[i], roughness: 0.6 }))
    d.castShadow = d.receiveShadow = true; record.add(d, l); record.visible = false; scene.add(record)
    return { sleeve, record, face: f, lean: i ? -0.2 : -0.1, up: i ? 0 : 1, over: 0 }
  })

  await breathe()
  // ---------------------------------------------------------------- where things are
  let at = 0, onDeck = -1, spin = 0, angle = 0, playing = false, progress = 0, hover = -1, coast = 0, shaped = true
  let change: { to: number; from: number; t: number; rate: number } | null = null, pending = -1
  const hand = pose(), a = pose(), b = pose(), v = new THREE.Vector3(), q = new THREE.Quaternion()
  const inCrate = (i: number, out: Pose) => {
    const it = items[i]
    v.set(0, FLOOR + it.up * (0.152 + it.over * 0.014), FIRST - i * GAP + it.up * 0.004); q.setFromEuler(E3.set(it.lean, 0, 0))
    out.p.copy(v).applyQuaternion(C.quaternion).add(C.position); out.q.copy(C.quaternion).multiply(q); return out
  }
  const mixPose = (x: Pose, y: Pose, t: number, out: Pose, arc = 0) => { out.p.lerpVectors(x.p, y.p, t); out.p.y += Math.sin(Math.PI * t) * arc; out.q.slerpQuaternions(x.q, y.q, t); return out }
  const put = (o: THREE.Object3D, p: Pose) => { o.position.copy(p.p); o.quaternion.copy(p.q) }
  /** A record in the plane of a sleeve, `x` out to the right and `y` out of the top. */
  const inSleeve = (s: Pose, x: number, y: number, out: Pose) => { v.set(x, S / 2 + y, -0.001).applyQuaternion(s.q); out.p.copy(s.p).add(v); out.q.copy(s.q).multiply(q.setFromEuler(E3.set(Math.PI / 2, 0, 0))); return out }
  const onPlatter = (h: number, out: Pose) => { out.p.copy(SPINDLE).setY(SPINDLE.y + h).applyQuaternion(D.quaternion).add(D.position); out.q.copy(D.quaternion).multiply(q.setFromEuler(E3.set(0, angle, 0))); return out }

  // With a record already on the deck, that one goes home first and the new sleeve follows, so that they never cross
  const LENGTH = 2.55, AFTER = 0.95
  function step(time: number, from: number, to: number) {
    const t = from >= 0 ? time - AFTER : time
    const it = items[to]
    inCrate(to, a)
    // straight up out of the crate, forward, and the same way back, so that it never cuts through the covers in front
    const out = ease(t, 0.2, 0.68), back = ease(t, 1.12, 1.62); a.p.y += 0.185 * ease(t, 0, 0.34) * (1 - ease(t, 1.55, 2))
    mixPose(a, hand, out * (1 - back), b); put(it.sleeve, b)
    // the record: out to the right, over to the deck, down
    const slide = ease(t, 0.62, 1.08), x = pose(), y = pose()
    mixPose(a, hand, out, x); inSleeve(x, slide * 0.325, 0, x); it.record.visible = slide > 0.01
    const fly = ease(t, 1.05, 1.9), down = ease(t, 1.86, 2.3)
    onPlatter(lerp(0.13, 0, down), y); mixPose(x, y, fly, x, 0.05); put(it.record, x)
    if (from >= 0) { // the old one goes home through the top of its sleeve
      const old = items[from], up = ease(time, 0, 0.35), go = ease(time, 0.3, 0.95), drop = ease(time, 0.92, 1.35)
      onPlatter(up * 0.12, x); inCrate(from, a); inSleeve(a, 0, lerp(S - 0.03, 0, drop), y); mixPose(x, y, go, x, 0.03); put(old.record, x); old.record.visible = drop < 0.98
    }
  }

  st.update = (dt) => {
    let moving = false
    const target = change ? change.to : at
    items.forEach((it, i) => {
      const lean = i < target ? 0.15 : i === target ? -0.1 : -0.2, up = i === target ? 1 : 0, over = i === target && hover === i ? 1 : 0
      if (still || !dt) { it.lean = lean; it.up = up; it.over = over }
      else {
        const k = 9 + 4 * Math.cos(i * 1.7)
        it.lean = damp(it.lean, lean, k, dt); it.up = damp(it.up, up, up ? 9 : 12, dt); it.over = damp(it.over, over, 12, dt)
        if (Math.abs(it.lean - lean) > 0.001 || Math.abs(it.up - up) > 0.002 || Math.abs(it.over - over) > 0.01) moving = true
      }
      if (!change || i !== change.to) put(it.sleeve, inCrate(i, a))
    })
    // the platter turns while music plays, and for a while after a record lands. The needle goes down only while music is really playing
    coast = Math.max(0, coast - dt); const full = playing || (!still && onDeck >= 0 && !change && coast > 0) ? 1 : 0
    spin = damp(spin, full, full ? 2.2 : 1.4, dt); if (!full && spin < 0.01) spin = 0; angle -= spin * TURN * dt; platter.rotation.y = angle
    if (change) {
      moving = true
      const { from, to } = change
      const length = LENGTH + (from >= 0 ? AFTER : 0)
      if (arm.rotation.y > -0.3) change.t += dt * (pending >= 0 ? 2.2 : 1) * change.rate // first the arm swings out of the way
      step(Math.min(change.t, length), from, to)
      if (change.t >= length) { if (from >= 0) items[from].record.visible = false; onDeck = to; change = null; coast = 8; on.landed(to); if (pending >= 0) { const p = pending; pending = -1; api.choose(p) } }
    }
    if (!change && onDeck >= 0) { put(items[onDeck].record, onPlatter(0, a)); items[onDeck].record.visible = true }
    const down = playing && !change, yaw = down ? lerp(ARM.outer, ARM.inner, progress) : ARM.rest, far = Math.abs(arm.rotation.y - yaw) > 0.02
    const lift = far ? ARM.lift : 0
    if (still) { arm.rotation.y = yaw; arm.rotation.x = 0 } else {
      arm.rotation.x = damp(arm.rotation.x, lift, 14, dt); if (!far || arm.rotation.x < ARM.lift * 0.8) arm.rotation.y = damp(arm.rotation.y, yaw, 3.2, dt)
      if (far || Math.abs(arm.rotation.x - lift) > 0.002) moving = true
    }
    if (moving || shaped) st.renderer.shadowMap.needsUpdate = true
    shaped = moving; return moving || spin > 0
  }

  // ---------------------------------------------------------------- the two layouts: side by side, or the deck in front of the crate
  st.fit = (w, h) => {
    shaped = true
    const wide = w / h > 1.02, look = new THREE.Vector3(), el = wide ? 0.5 : 0.68, yaw = wide ? -0.1 : 0
    if (wide) { C.position.set(-0.27, 0, -0.1); C.rotation.y = 0.2; D.position.set(0.195, 0, 0.16); D.rotation.y = -0.13; look.set(0.005, 0.15, 0.04); hand.p.set(-0.16, 0.2, 0.24); hand.q.setFromEuler(E3.set(-0.32, 0.05, 0)) }
    else { C.position.set(-0.015, 0, -0.27); C.rotation.y = 0.12; D.position.set(0.0, 0, 0.3); D.rotation.y = -0.07; look.set(0, 0.105, 0.02); hand.p.set(-0.12, 0.26, 0.06); hand.q.setFromEuler(E3.set(-0.5, 0.05, 0)) }
    camera.fov = 20
    const t = Math.tan((camera.fov * Math.PI) / 360), dist = wide ? Math.max(0.525 / (t * (w / h)), 0.4 / t) : Math.max(0.295 / (t * (w / h)), 0.52 / t)
    camera.position.set(Math.sin(yaw) * Math.cos(el), Math.sin(el), Math.cos(yaw) * Math.cos(el)).multiplyScalar(dist).add(look); camera.lookAt(look)
  }

  // ---------------------------------------------------------------- pointer: drag to flip, tap a cover to put it on
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(); let drag: { x: number; y: number; from: number; moved: boolean; touch: boolean } | null = null
  const hit = (e: PointerEvent) => {
    const r = canvas.getBoundingClientRect(); ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2); ray.setFromCamera(ndc, camera)
    const h = ray.intersectObjects([...items.flatMap((i) => i.sleeve.children), deck, ...(onDeck >= 0 ? items[onDeck].record.children : [])], true)[0]
    if (!h) return null
    return typeof h.object.userData.i === 'number' ? { sleeve: h.object.userData.i as number } : { deck: true }
  }
  const listen = <K extends keyof HTMLElementEventMap>(k: K, f: (e: HTMLElementEventMap[K]) => void) => { canvas.addEventListener(k, f); st.own(() => canvas.removeEventListener(k, f)) }
  listen('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY, from: at, moved: false, touch: e.pointerType === 'touch' } })
  listen('pointermove', (e) => {
    if (drag) {
      const dx = e.clientX - drag.x, dy = drag.touch ? 0 : e.clientY - drag.y
      if (!drag.moved && Math.hypot(dx, dy) > 8) { drag.moved = true; canvas.setPointerCapture(e.pointerId) }
      if (drag.moved) { const i = clamp(drag.from + Math.round((-dx - dy) / 24), 0, items.length - 1); if (i !== at) on.browse(i) }
      return
    }
    const h = hit(e), s = h && 'sleeve' in h ? h.sleeve! : -1
    if (s !== hover) { hover = s; st.wake() }
    canvas.style.cursor = h ? 'pointer' : 'grab'
  })
  listen('pointerleave', () => { hover = -1; st.wake() })
  listen('pointercancel', () => { drag = null })
  listen('pointerup', (e) => {
    const d = drag; drag = null; if (!d || d.moved) return
    const h = hit(e); if (!h) return
    if ('deck' in h) on.deck(); else on.choose(h.sleeve!)
  })

  const api = {
    browse(i: number) { at = i; st.wake() },
    choose(i: number) {
      if (change) { if (change.to !== i) pending = i; return }
      at = i; if (onDeck === i) { on.landed(i); st.wake(); return }
      if (still) { if (onDeck >= 0) items[onDeck].record.visible = false; onDeck = i; on.landed(i); st.wake(); return }
      change = { to: i, from: onDeck, t: 0, rate: 1 }; st.wake()
    },
    play(yes: boolean, p: number) { playing = yes; progress = clamp(p, 0, 1); st.wake() },
    end: () => st.end(),
  }
  await st.start()
  return api
}
export type MusicStage = Awaited<ReturnType<typeof createMusic>>

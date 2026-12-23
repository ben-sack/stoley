// Two hands lay a record on the platter, seen by the person who does it. Pure: the same time gives the same picture, in any order of calls.
// The record's path is data of its own (track.mjs). While they hold it, the hands take their place from that path, so nothing can slide or trail
// behind, and the record never depends on them. Runtime axes, metres, seconds. The left arm is computed mirrored, as a right one.
import * as THREE from 'three'
import { armAt, recordAt } from './track.mjs'

const V = (x, y, z) => new THREE.Vector3(x, y, z), Va = (a) => new THREE.Vector3(...a), Qa = (a) => new THREE.Quaternion(...a), Y = V(0, 1, 0), RAD = Math.PI / 180
/** One stroke of a human movement: starts and ends at rest, smooth in speed and in force. A movement is a sum of overlapping strokes. */
const mj = (t, start, length) => { const x = Math.min(1, Math.max(0, (t - start) / length)); return x * x * x * (10 - 15 * x + 6 * x * x) }
const flipP = (v) => v.set(-v.x, v.y, v.z), flipQ = (q) => q.set(q.x, -q.y, -q.z, q.w)
const basis = (x, n) => { const z = n.clone().addScaledVector(x, -n.dot(x)).normalize(); return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, new THREE.Vector3().crossVectors(z, x), z)) }

/** Middle of the record's underside when it lies on the platter. */
export const SPINDLE = V(-0.655, 0.8463, -1.7)
/** Where the eyes are: 1.60 m up, leaning in a little, 25 cm from the console. A narrow screen opens the lens until it shows `across` degrees from
 *  side to side. The bottom of the picture is always `down` degrees below level, whatever the screen: the hands come in from there, and the record
 *  waits out of sight below it. */
export const POV = { position: [-0.645, 1.6, -1.25], fov: 35, across: 36, down: 79.1 }
export function povCamera(aspect) {
  const fov = Math.max(POV.fov, 2 * Math.atan(Math.tan(POV.across * RAD / 2) / aspect) / RAD), pitch = (fov / 2 - POV.down) * RAD
  return { position: POV.position, target: [POV.position[0], POV.position[1] + Math.sin(pitch), POV.position[2] - Math.cos(pitch)], fov }
}
const EDGE = 0.1465                                    // the mat ends here: the first place a tilted record touches

export const MOTION = {
  release: { left: 3.17, right: 3.26 }, open: 0.34,              // the fingers let go only when the record rests
  leave: { left: [3.29, 1.3], right: [3.41, 1.36] },
  slack: { left: 0.006, right: 0 },                                                 // how far the fingertips clear the rim sideways before the arms move off
  body: -0.645, shoulder: V(0.205, 1.3, -1.2), upper: 0.3, hint: V(0.72, -0.6, 0.3), tucked: V(0.35, -0.5, 0.8),            // where the elbow goes: out to the side when reaching, down by the body before
  begin: 0.22, end: 4.45,                                        // before and after this nothing is in the picture
}
const { begin: _b, end: _e, release: _r, leave: _l, ...BODY } = MOTION
/** Taking the old record off: the hands come in by the way they leave after laying one down, and go out with it. */
export const LIFT = { ...BODY, begin: 0, end: 3.3, reach: { left: [0, 1.16], right: [0.05, 1.18] }, shut: { left: 1.0, right: 1.08 }, close: 0.22 }
/** The tonearm by its finger lift, right hand only. `reverse` runs the step the other way: needle off the record, arm to its rest. */
export const ARM = { ...BODY, begin: 0, end: 3.5, object: 'tonearm', grips: { right: 'tonearm' }, reach: { right: [0, 1.0] }, shut: { right: 0.84 }, close: 0.22, release: { right: 2.42 }, open: 0.22, leave: { right: [2.5, 1.0] }, slack: { right: 0 } }
export const NEEDLE = { outer: -0.572, inner: -0.948 }
const PIVOT = V(-0.44, 0.8675, -1.785)
/** `track` is the record's own path. The hands follow it; it knows nothing of them. */
export function createPov(data, track, m = MOTION, { needle = NEEDLE.outer, reverse = false } = {}) {
  if (Math.abs(track.duration - (m.end - m.begin)) > 1e-6 || (m.release?.left < track.landed + m.begin) || (m.reach && Math.max(...Object.values(m.shut).map((x) => x + m.close)) > track.beats[m.object ? 1 : 2].start)) throw new Error('hands and record track do not fit together')
  const landed = m.release ? (track.landed ?? 0) + m.begin : Infinity, sides = m.grips ? Object.keys(m.grips) : ['left', 'right'], names = Object.keys(data.hands.right.poses.hold), L = data.forearm
  const held_ = (s) => (m.grips ? data.grips[m.grips[s]] : data.hands[s]), pose = Object.fromEntries(sides.map((s) => [s, Object.fromEntries(Object.entries(held_(s).poses).map(([k, p]) => [k, Object.fromEntries(names.map((n) => [n, Qa(p[n])]))]))]))
  const grip = m.grips ? null : Object.fromEntries(sides.map((s) => [s, { p: Va(data.hands[s].grip.position), q: Qa(data.hands[s].grip.rotation) }]))
  const axis = Va(data.axis), back = Va(data.upperAxis), hinge = new THREE.Vector3().crossVectors(axis.clone().negate(), back).normalize()
  const foreRest = basis(axis, hinge).invert(), upRest = basis(back, hinge).invert()
  const palm = Va(data.palm), side = Va(data.side), fwd = Va(data.fwd)

  const turned = (pitch, yaw, roll) => new THREE.Quaternion().setFromEuler(new THREE.Euler(pitch * RAD, yaw * RAD, roll * RAD, 'ZXY'))
  const place = (x, z, clear, q) => { const n = Y.clone().applyQuaternion(q); return { p: V(x, clear + EDGE * Math.sqrt(Math.max(0, 1 - n.y * n.y)), z).add(SPINDLE), q } }
  const record = (t) => { const r = recordAt(track, t - m.begin); return { p: Va(r.position).add(SPINDLE), q: Qa(r.rotation) } }
  /** The way back: as if the hand still held a record and took it away along the path it came by. */
  const away = (k, s) => place(s === 'left' ? -0.04 * mj(k, 0.1, 0.9) : 0.004 * mj(k, 0.4, 0.6), 0.46 * mj(k, 0.1, 0.9), (s === 'left' ? 0.075 * mj(k, 0, 0.45) : 0.1 * mj(k, 0, 0.4)) - (s === 'left' ? 0.33 : 0.355) * mj(k, 0.38, 0.62), turned(24 * mj(k, 0.15, 0.85), 0, 0))
  /** Leaving anything else: first straight back out of the grip, then up a little and down out of the picture. */
  const depart = (k, w) => {
    const q = turned(20 * mj(k, 0.2, 0.8), 0, 0), out = fwd.clone().applyQuaternion(w.q).negate().setY(0).normalize().multiplyScalar(0.045 * mj(k, 0, 0.42))
    return { wrist: w.wrist.clone().add(out).add(V(0.022 * mj(k, 0, 0.3) + 0.03 * mj(k, 0.3, 0.7), 0.06 * mj(k, 0.03, 0.42) - 0.35 * mj(k, 0.4, 0.6), 0.36 * mj(k, 0.18, 0.82))), q: q.multiply(w.q) }
  }
  /** The hand on the finger lift turns half as far as the arm, round the point it holds: thumb and finger roll on the thin wire, as they would. */
  function onArm(t) {
    const { x, y } = armAt(track, t, needle), g = data.grips.tonearm, { point, mid, share } = g.extra, turn = (Y_, X_) => new THREE.Quaternion().setFromEuler(new THREE.Euler(X_, Y_, 0, 'YXZ'))
    const from = turn(mid, track.up), c0 = Va(point).applyQuaternion(from), w0 = Va(g.position).applyQuaternion(from).sub(c0), swing = turn((y - mid) * share, 0)
    return { wrist: Va(point).applyQuaternion(turn(y, x)).add(PIVOT).add(w0.applyQuaternion(swing)), q: swing.clone().multiply(from).multiply(Qa(g.rotation)) }
  }
  const mirror = (o) => ({ p: flipP(o.p), q: flipQ(o.q) })

  /** How far the fingers are off the object: 0 holds it. `late` staggers the free fingers. */
  const loose = (t, s, late = 0) => (m.reach ? 1 - mj(t, m.shut[s] - late, m.close) : 0) + (m.release ? mj(t, m.release[s] + late, m.open) : 0)
  /** How far they have relaxed on the way in or out. */
  const easy_ = (t, s, late) => 0.9 * ((m.reach ? 1 - mj(t, m.reach[s][0] + m.reach[s][1] - 0.78 - late, 0.6) : 0) + (m.leave ? mj(t, m.leave[s][0] + 0.2 + late, 0.62) : 0))
  function hand(t, s) {
    const some = (x) => Math.min(1, Math.max(0, x))
    if (m.object === 'tonearm') {
      const k = t < m.reach[s][0] + m.reach[s][1] ? 1 - some((t - m.reach[s][0]) / m.reach[s][1]) : some((t - m.leave[s][0]) / m.leave[s][1])
      return { ...depart(k, onArm(t)), open: loose(t, s) }
    }
    let r = record(t)
    if (m.reach && t < m.reach[s][0] + m.reach[s][1]) r = away(1 - some((t - m.reach[s][0]) / m.reach[s][1]), s)
    if (t > landed) r = away(some((t - m.leave[s][0]) / m.leave[s][1]), s)
    r = { p: r.p.clone(), q: r.q.clone() }; if (s === 'left') mirror(r)
    const open = loose(t, s), p = grip[s].p.clone(), out = V(p.x, 0, p.z).normalize()
    p.addScaledVector(out, m.slack[s] * open)
    const wrist = p.applyQuaternion(r.q).add(r.p), q = r.q.clone().multiply(grip[s].q)
    return { wrist, q, open }
  }
  function arm(h, s, body) {
    const S = body ? V(s === 'left' ? -body[0] : body[0], body[1], body[2]).add(V(m.shoulder.x, 0, 0)) : m.shoulder.clone().add(V(s === 'left' ? -m.body : m.body, 0, 0)), rest = S.clone(), a = m.upper, d = h.wrist.clone().sub(S); let D = d.length(); const most = (a + L) * 0.985, near = most - 0.014 * Math.log(1 + Math.exp((most - D) / 0.014))
    S.addScaledVector(d, 1 - near / D); D = near                         // leans in rather than stretch, and does so gradually
    d.normalize(); const x = (a * a - L * L + D * D) / (2 * D), y = Math.sqrt(Math.max(0, a * a - x * x)), reach = mj(-h.wrist.z, 1.2, 0.36), aim = m.tucked.clone().lerp(m.hint, reach), out = aim.addScaledVector(d, -aim.dot(d)).normalize()
    const elbow = S.clone().addScaledVector(d, x).addScaledVector(out, y), f = elbow.clone().sub(h.wrist).normalize()
    // a wrist bends about 60 degrees at most: past that the forearm gives way, elbow and shoulder with it, out of the picture
    const easy = fwd.clone().negate().applyQuaternion(h.q), bent = easy.angleTo(f) / RAD, kept = 60 - 7 * Math.log(1 + Math.exp((60 - bent) / 7))
    f.applyAxisAngle(new THREE.Vector3().crossVectors(f, easy).normalize(), (bent - kept) * RAD)
    elbow.copy(h.wrist).addScaledVector(f, L)
    const u = S.clone().sub(elbow).normalize()
    return { lean: S.distanceTo(rest), elbow, f, u, n: new THREE.Vector3().crossVectors(f.clone().negate(), u).normalize() }
  }
  function limb(h, s, body) {
    const r = arm(h, s, body), cuff = new THREE.Quaternion().setFromUnitVectors(axis.clone().applyQuaternion(h.q), r.f).multiply(h.q)
    const fore = basis(r.f, r.n).multiply(foreRest), upper = basis(r.u, r.n).multiply(upRest)
    if (cuff.dot(fore) < 0) fore.set(-fore.x, -fore.y, -fore.z, -fore.w)
    const mid = fore.clone().slerp(cuff, 0.5), bones = { hand: { p: h.wrist, q: h.q }, cuff: { p: h.wrist.clone(), q: cuff }, mid: { p: h.wrist.clone().lerp(r.elbow, 0.5), q: mid }, fore: { p: r.elbow, q: fore }, upper: { p: r.elbow.clone(), q: upper } }
    return { bones, r, cuff, fore }
  }
  function side_(t, s) {
    const h = hand(t, s), { bones, r, cuff, fore } = limb(h, s)
    for (const n of names) {
      const f = +n[1], late = f === 1 ? 0 : 0.035 * (f - 2), P = pose[s], open = loose(t, s, late)
      const q = P.hold[n].clone().slerp(P.open[n], open)
      // the free fingers give a little while the record is lowered, and close again on the way out
      if (f > 2 && m.release) q.slerp(P.soft[n], 0.3 * (mj(t, 1.4 + 0.06 * f, 0.9) - mj(t, 2.65, 0.6)))
      bones[n] = { q: q.slerp(P.rest[n], easy_(t, s, late)) }
    }
    const e = r.f.clone().applyQuaternion(h.q.clone().invert()).negate(), rel = cuff.clone().invert().multiply(fore), tw = 2 * Math.atan2(V(rel.x, rel.y, rel.z).dot(axis), rel.w)
    const angles = { bend: Math.atan2(-e.dot(palm), e.dot(fwd)) / RAD, side: Math.asin(e.dot(side)) / RAD, twist: Math.atan2(Math.sin(tw), Math.cos(tw)) / RAD, elbow: Math.acos(-r.f.dot(r.u)) / RAD, lean: r.lean }
    if (s === 'left') for (const b of Object.values(bones)) { if (b.p) flipP(b.p); flipQ(b.q) }
    return { bones, open: h.open, angles }
  }
  function at(time) {
    let t = Math.min(m.end, m.begin + Math.max(0, time)); const said = t - m.begin
    if (reverse) t = m.end - said
    if (m.object === 'tonearm') return { time: said, visible: t > 0 && t < m.end, arm: armAt(track, t, needle), held: { right: t >= m.shut.right + m.close && t <= m.release.right }, right: side_(t, 'right') }
    return { time: t - m.begin, visible: t > m.begin && t < m.end, record: record(t), landed: t >= landed, held: Object.fromEntries(['left', 'right'].map((s) => [s, (!m.reach || t >= m.shut[s] + m.close) && (!m.release || t <= m.release[s])])), left: side_(t, 'left'), right: side_(t, 'right') }
  }
  /** A single picture for the storyboard: hands given as wrist and finger rotations, both as a right hand's. */
  function still(x) {
    const out = {}
    for (const [s, g] of Object.entries(x.hands)) {
      const { bones } = limb({ wrist: Va(g.p), q: Qa(g.q) }, s, x.body); for (const [n, q] of Object.entries(g.fingers)) bones[n] = { q: Qa(q) }
      if (s === 'left') for (const b of Object.values(bones)) { if (b.p) flipP(b.p); flipQ(b.q) }
      out[s] = { bones }
    }
    return out
  }
  return { at, still, beats: track.beats, duration: m.end - m.begin }
}

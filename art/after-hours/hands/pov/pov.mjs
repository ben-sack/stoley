// Two hands lay a record on the platter, seen by the person who does it. Pure: the same time gives the same picture, in any order of calls.
// While it is held, record and hands share one transform, so nothing can slide or trail behind. Only pov.mjs decides where they are;
// the site's own timeline is neither read nor changed. Runtime axes, metres, seconds. The left arm is computed mirrored, as a right one.
import * as THREE from 'three'

const V = (x, y, z) => new THREE.Vector3(x, y, z), Va = (a) => new THREE.Vector3(...a), Qa = (a) => new THREE.Quaternion(...a), Y = V(0, 1, 0), RAD = Math.PI / 180
/** One stroke of a human movement: starts and ends at rest, smooth in speed and in force. A movement is a sum of overlapping strokes. */
const mj = (t, start, length) => { const x = Math.min(1, Math.max(0, (t - start) / length)); return x * x * x * (10 - 15 * x + 6 * x * x) }
const strokes = (from, list) => (t) => list.reduce((v, [to, start, length], i) => v + (to - (i ? list[i - 1][0] : from)) * mj(t, start, length), from)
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
  // metres from the spindle. The last few millimetres of aim are a separate small stroke, after the big one
  x: strokes(0.02, [[0.0045, 0.1, 1.4], [0, 1.5, 0.5]]),
  z: strokes(0.45, [[0.006, 0, 1.5], [0, 1.52, 0.5]]),
  // lowest point of the record above the mat: up from below the picture, over the console's edge, held over the spindle, lowered on to it, laid down
  clear: strokes(-0.24, [[0.062, -0.1, 1.1], [0.042, 0.75, 0.8], [0.0095, 1.5, 0.85], [0, 2.12, 0.72]]),
  pitch: strokes(26, [[6, 0.25, 1.15], [0, 1.15, 0.95]]),           // degrees, far edge up: the label faces the eyes on the way in
  roll: strokes(-2, [[2.1, 0.7, 1.3], [0, 2.76, 0.32]]),          // degrees, right side up: the left edge lands first
  yaw: strokes(-9, [[-1.5, 0.2, 1.5], [0, 1.5, 0.6]]),
  landed: 3.08,
  release: { left: 3.17, right: 3.26 }, open: 0.34,              // the fingers let go only when the record rests
  leave: { left: [3.29, 1.3], right: [3.41, 1.36] },
  slack: { left: 0.008, right: 0.0045 },                                                 // how far the fingertips clear the rim sideways before the arms move off
  body: -0.645, shoulder: V(0.205, 1.3, -1.2), upper: 0.3, hint: V(0.72, -0.6, 0.3),
  begin: 0.22, end: 4.45,                                        // before and after this nothing is in the picture
}
export const BEATS = [
  { name: 'pov-bring', start: 0, duration: 1.5 }, { name: 'pov-line-up', start: 1.5, duration: 0.52 }, { name: 'pov-lower', start: 2.02, duration: 0.82 },
  { name: 'pov-lay', start: 2.84, duration: 0.24 }, { name: 'pov-let-go', start: 3.17, duration: 0.43 }, { name: 'pov-leave', start: 3.29, duration: 1.16 },
]

export function createPov(data, m = MOTION) {
  const names = Object.keys(data.hands.right.poses.hold), L = data.forearm
  const pose = Object.fromEntries(['left', 'right'].map((s) => [s, Object.fromEntries(Object.entries(data.hands[s].poses).map(([k, p]) => [k, Object.fromEntries(names.map((n) => [n, Qa(p[n])]))]))]))
  const grip = Object.fromEntries(['left', 'right'].map((s) => [s, { p: Va(data.hands[s].grip.position), q: Qa(data.hands[s].grip.rotation) }]))
  const axis = Va(data.axis), back = Va(data.upperAxis), hinge = new THREE.Vector3().crossVectors(axis.clone().negate(), back).normalize()
  const foreRest = basis(axis, hinge).invert(), upRest = basis(back, hinge).invert()
  const palm = Va(data.palm), side = Va(data.side), fwd = Va(data.fwd)

  const turned = (pitch, yaw, roll) => new THREE.Quaternion().setFromEuler(new THREE.Euler(pitch * RAD, yaw * RAD, roll * RAD, 'ZXY'))
  const place = (x, z, clear, q) => { const n = Y.clone().applyQuaternion(q); return { p: V(x, clear + EDGE * Math.sqrt(Math.max(0, 1 - n.y * n.y)), z).add(SPINDLE), q } }
  const breath = (t) => mj(t, 1.0, 0.5) - mj(t, 1.9, 0.4)
  const record = (t) => place(m.x(t) + 0.0007 * Math.sin(5.3 * t + 0.4) * breath(t), m.z(t) + 0.0006 * Math.sin(4.1 * t + 2) * breath(t), m.clear(t), turned(m.pitch(t), m.yaw(t), m.roll(t)))
  /** The way back: as if the hand still held a record and took it away along the path it came by. */
  const away = (k, s) => place(0.04 * mj(k, 0.1, 0.9) * (s === 'left' ? -1 : 1), 0.46 * mj(k, 0.1, 0.9), 0.075 * mj(k, 0, 0.5) - 0.33 * mj(k, 0.38, 0.62), turned(24 * mj(k, 0.15, 0.85), 0, 0))
  const mirror = (o) => ({ p: flipP(o.p), q: flipQ(o.q) })

  function hand(t, s) {
    const go = m.release[s], [set, length] = m.leave[s]
    let r = t <= m.landed ? record(t) : away((t - set) / length > 0 ? Math.min(1, (t - set) / length) : 0, s)
    r = { p: r.p.clone(), q: r.q.clone() }; if (s === 'left') mirror(r)
    const open = mj(t, go, m.open), p = grip[s].p.clone(), out = V(p.x, 0, p.z).normalize()
    p.addScaledVector(out, m.slack[s] * open)
    const wrist = p.applyQuaternion(r.q).add(r.p), q = r.q.clone().multiply(grip[s].q)
    return { wrist, q, open }
  }
  function arm(h, s, body) {
    const S = body ? V(s === 'left' ? -body[0] : body[0], body[1], body[2]).add(V(m.shoulder.x, 0, 0)) : m.shoulder.clone().add(V(s === 'left' ? -m.body : m.body, 0, 0)), rest = S.clone(), a = m.upper, d = h.wrist.clone().sub(S); let D = d.length(); const most = (a + L) * 0.985
    if (D > most) { S.addScaledVector(d, 1 - most / D); D = most }        // leans in rather than stretch
    d.normalize(); const x = (a * a - L * L + D * D) / (2 * D), y = Math.sqrt(Math.max(0, a * a - x * x)), out = m.hint.clone().addScaledVector(d, -m.hint.dot(d)).normalize()
    const elbow = S.clone().addScaledVector(d, x).addScaledVector(out, y), f = elbow.clone().sub(h.wrist).normalize(), u = S.clone().sub(elbow).normalize()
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
      const f = +n[1], late = f === 1 ? 0 : 0.035 * (f - 2), P = pose[s], open = mj(t, m.release[s] + late, m.open)
      const q = P.hold[n].clone().slerp(P.open[n], open)
      // the free fingers give a little while the record is lowered, and close again on the way out
      if (f > 2) q.slerp(P.soft[n], 0.3 * (mj(t, 1.4 + 0.06 * f, 0.9) - mj(t, 2.65, 0.6)))
      bones[n] = { q: q.slerp(P.rest[n], 0.9 * mj(t, m.leave[s][0] + 0.2 + late, 0.62)) }
    }
    const e = r.f.clone().applyQuaternion(h.q.clone().invert()).negate(), rel = cuff.clone().invert().multiply(fore), tw = 2 * Math.atan2(V(rel.x, rel.y, rel.z).dot(axis), rel.w)
    const angles = { bend: Math.atan2(-e.dot(palm), e.dot(fwd)) / RAD, side: Math.asin(e.dot(side)) / RAD, twist: Math.atan2(Math.sin(tw), Math.cos(tw)) / RAD, elbow: Math.acos(-r.f.dot(r.u)) / RAD, lean: r.lean }
    if (s === 'left') for (const b of Object.values(bones)) { if (b.p) flipP(b.p); flipQ(b.q) }
    return { bones, open: h.open, angles }
  }
  function at(time) {
    const t = Math.min(m.end, m.begin + Math.max(0, time))
    return { time: t - m.begin, visible: t > m.begin && t < m.end, record: record(t), landed: t >= m.landed, held: { left: t <= m.release.left, right: t <= m.release.right }, left: side_(t, 'left'), right: side_(t, 'right') }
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
  return { at, still, beats: BEATS.map((b) => ({ ...b, start: Math.max(0, b.start - m.begin), duration: b.start ? b.duration : b.duration - m.begin })), duration: m.end - m.begin }
}

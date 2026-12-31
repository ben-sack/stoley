// One hand as 31 numbers, and what follows from them: every bone of the arm, and where each fingertip is. The record change's own solver places the arm. Shared by fit.mjs and
// seat.mjs. All of it is reckoned as a right hand in the frame of somebody who sits at `at` and looks along -z; a left one is its mirror image.
//   0-2 wrist, metres | 3-5 yaw, pitch, roll, degrees | 6-21 for index, middle, ring and little finger: spread and the bend of three joints | 22-30 the thumb: three turns about the hand's axes
import * as THREE from 'three'
import { createPov, MOTION } from '../../after-hours/hands/pov/pov.mjs'

const V = (x, y, z) => new THREE.Vector3(x, y, z), Va = (a) => new THREE.Vector3(...a), RAD = Math.PI / 180, Y = V(0, 1, 0), ONE = V(1, 1, 1)
/** A wrist at an instrument bends less than this, degrees; past it the forearm gives way. */
const BENT = 18
export const FINGERS = ['f2', 'f3', 'f4', 'f5'], DIGITS = ['f1', ...FINGERS]
/** `at`: x and z of the eyes over the floor; `turn`: degrees to the left of -z; `body`: the middle between the shoulders, seen from there; `elbow`: which way elbows hang. */
export function seated(s) {
  const M = new THREE.Matrix4().compose(V(s.at[0], 0, s.at[1]), new THREE.Quaternion().setFromAxisAngle(Y, s.turn * RAD), ONE), back = M.clone().invert(), q = new THREE.Quaternion().setFromRotationMatrix(M)
  return { ...s, M, q, toHand: (p, side) => { const o = Va(p).applyMatrix4(back); if (side === 'left') o.x *= -1; return o }, wayToHand: (d, side) => { const o = Va(d).transformDirection(back); if (side === 'left') o.x *= -1; return o } }
}
export function createHands(data, tips) {
  const F = Va(data.fwd), S = Va(data.side), N = Va(data.palm), head = Object.fromEntries(data.bones.map((b) => [b.name, Va(b.head)])), curl = {}, step = {}, skin = {}
  const plain = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(V(-1, 0, 0), V(0, 0, -1), V(0, -1, 0)).multiply(new THREE.Matrix4().makeBasis(S, F, N).transpose()))
  for (const f of FINGERS) for (const j of [1, 2, 3]) { const q = data.hands.right.poses.rest[f + j]; curl[f + j] = f + j === 'f21' ? S : V(q[0], q[1], q[2]).normalize() }
  for (const f of DIGITS) { step[f] = [head[f + 2].clone().sub(head[f + 1]), head[f + 3].clone().sub(head[f + 2])]; skin[f] = tips[f].map(([x, y, z, w]) => ({ a: V(x, y, z).sub(head[f + 3]), b: V(x, y, z).sub(head[f + 2]), w })) }
  const turned = (s) => new THREE.Quaternion().setFromEuler(new THREE.Euler(s[4] * RAD, s[3] * RAD, s[5] * RAD, 'YXZ')).multiply(plain), t = new THREE.Quaternion(), r = V(0, 0, 0), t2 = V(0, 0, 0)
  function joints(s, only = DIGITS) {
    const out = {}
    FINGERS.forEach((f, i) => { if (!only.includes(f)) return; const k = 6 + i * 4; for (let j = 1; j < 4; j++) out[f + j] = new THREE.Quaternion().setFromAxisAngle(curl[f + j], s[k + j] * RAD); out[f + 1].premultiply(t.setFromAxisAngle(N, s[k] * RAD)) })
    if (only.includes('f1')) for (let j = 0; j < 3; j++) { r.copy(S).multiplyScalar(s[22 + j * 3]).addScaledVector(F, s[23 + j * 3]).addScaledVector(N, s[24 + j * 3]); const l = r.length(); out['f1' + (j + 1)] = new THREE.Quaternion().setFromAxisAngle(l ? r.divideScalar(l) : Y, l * RAD) }
    return out
  }
  /** The place on each fingertip that would touch first, seen along `up`. Neighbouring skin points share it, so it moves smoothly. */
  function touch(s, up, only = DIGITS) {
    const q = turned(s), b = joints(s, only), w = Va(s.slice(0, 3)), out = {}, u = up.clone().applyQuaternion(q.clone().invert())
    for (const f of only) {
      const q1 = b[f + 1], q2 = q1.clone().multiply(b[f + 2]), q3 = q2.clone().multiply(b[f + 3]), mid = head[f + 1].clone().add(step[f][0].clone().applyQuaternion(q1)), end = mid.clone().add(step[f][1].clone().applyQuaternion(q2))
      const at = V(0, 0, 0), P = skin[f].map(({ a, b: c, w: k }) => { const p = a.clone().applyQuaternion(q3).add(end); return k > 0.995 ? p : p.multiplyScalar(k).addScaledVector(t2.copy(c).applyQuaternion(q2).add(mid), 1 - k) }), h = P.map((p) => p.dot(u)), low = Math.min(...h); let all = 0
      P.forEach((p, i) => { const k = Math.exp((low - h[i]) / 0.0004); if (k > 1e-4) { all += k; at.addScaledVector(p, k) } }); at.divideScalar(all).addScaledVector(u, low - at.dot(u))
      out[f] = at.applyQuaternion(q).add(w)
    }
    return out
  }
  const under_ = Object.fromEntries(Object.entries(tips.under).map(([b, P]) => [b, P.map((p) => Va(p).sub(b === 'hand' ? V(0, 0, 0) : head[b]))]))
  /** The underside of palm and thumb. */
  function under(s) {
    const q = turned(s), b = joints(s, ['f1']), w = Va(s.slice(0, 3)), q2 = b.f11.clone().multiply(b.f12), base = { hand: V(0, 0, 0), f11: head.f11, f12: head.f11.clone().add(step.f1[0].clone().applyQuaternion(b.f11)) }, own = { f11: b.f11, f12: q2 }
    return Object.entries(under_).flatMap(([k, P]) => P.map((p) => { const x = p.clone(); if (own[k]) x.applyQuaternion(own[k]); return x.add(base[k]).applyQuaternion(q).add(w) }))
  }
  /** Where the joints of one finger are: knuckle, middle joint, outer joint. */
  function chain(s, f) {
    const q = turned(s), b = joints(s, [f]), w = Va(s.slice(0, 3)), q1 = b[f + 1], q2 = q1.clone().multiply(b[f + 2]), a = head[f + 1].clone(), c = a.clone().add(step[f][0].clone().applyQuaternion(q1)), d = c.clone().add(step[f][1].clone().applyQuaternion(q2)); return [a, c, d].map((p) => p.applyQuaternion(q).add(w))
  }
  const arms = new Map()
  /** The whole arm for the page, in room axes. */
  function pose(s, side, seat) {
    const way = seat.elbow.join(); if (!arms.has(way)) arms.set(way, createPov(data, { duration: 0, beats: [] }, { ...MOTION, begin: 0, end: 0, release: undefined, leave: undefined, bend: BENT, hint: Va(seat.elbow), tucked: Va(seat.elbow) }))
    const p = arms.get(way).still({ hands: { [side]: { p: s.slice(0, 3), q: turned(s).toArray(), fingers: Object.fromEntries(Object.entries(joints(s)).map(([n, b]) => [n, b.toArray()])) } }, body: seat.body })[side]
    for (const b of Object.values(p.bones)) if (b.p) { b.p.applyMatrix4(seat.M); b.q.premultiply(seat.q) }
    return p
  }
  // the hand as a few balls for shade.mjs: of each digit the tip, a middle joint and the knuckle, with middle and radius of the flesh there (tips.json); then wrist and elbow in their sleeve
  const first = Object.fromEntries(DIGITS.map((f) => [f, head[f + 1].clone().sub(head.hand)]))
  /** 17 balls in room axes, x y z radius in turn, for a pose from pose(). */
  function solid(pose, side) {
    const m = side === 'left' ? -1 : 1, b = pose.bones, out = new Float32Array(68), p = V(0, 0, 0), q = new THREE.Quaternion(), put = (i, v, r) => { v.toArray(out, i * 4); out[i * 4 + 3] = r }
    DIGITS.forEach((f, i) => {
      const ball = (k) => { const o = tips.round[f][k]; put(i * 3 + k, t2.set(o[0] * m, o[1], o[2]).applyQuaternion(q).add(p), o[3]) }
      p.copy(b.hand.p ?? b.cuff.p); q.copy(b.hand.q)
      for (let j = 0; j < 3; j++) { const v = j ? step[f][j - 1] : first[f]; p.add(t2.set(v.x * m, v.y, v.z).applyQuaternion(q)); q.multiply(b[f + (j + 1)].q); const k = i ? 2 - j : 3 - j; if (k < 3 && k) ball(k) }
      ball(0)
    })
    put(15, b.cuff.p, 0.033); put(16, b.fore.p, 0.052); return out
  }
  // what bends the thumb in its two outer joints, in the thumb's own three turns
  const r2 = data.hands.right.poses.rest.f12, a2 = V(r2[0], r2[1], r2[2]).multiplyScalar(r2[3] < 0 ? -1 : 1).normalize(), thumb = [a2.dot(S), a2.dot(F), a2.dot(N)]
  return { touch, under, chain, pose, solid, turned, joints, head, thumb }
}

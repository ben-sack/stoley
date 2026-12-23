// Where the left hand is at any moment of the record change. Pure: the same time gives the same hand, in any order.
// It reads the timeline and never changes it, so every object moves exactly as it does without a hand.
import * as THREE from 'three'

const V = (a) => new THREE.Vector3(...a), Q = (a) => new THREE.Quaternion(...a)
const clamp = (x) => Math.min(1, Math.max(0, x))
const jerk = (x) => { const t = clamp(x); return t * t * t * (10 - 15 * t + 6 * t * t) }      // starts and ends at rest
const swing = (from, to) => new THREE.Quaternion().setFromUnitVectors(from, to)
const basis = (x, n) => { const z = n.clone().addScaledVector(x, -n.dot(x)).normalize(); return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, new THREE.Vector3().crossVectors(z, x), z)) }
const bezier = (a, b, c, d, t) => { const u = 1 - t; return a.clone().multiplyScalar(u * u * u).addScaledVector(b, 3 * u * u * t).addScaledVector(c, 3 * u * t * t).addScaledVector(d, t * t * t) }

export const SPINDLE = V([-0.655, 0.8463, -1.7])
export const MOTION = {
  reach: 0.72, close: 0.16,                 // seconds before the beat: the arm sets off, the fingers close
  let: 0.74, open: 0.10, leave: 0.72,       // share of the beat when the fingers open; seconds to open, and to leave
  follow: 0.05,                             // how long the hand keeps sinking with the record after letting go
  rim: V([Math.cos(238 * Math.PI / 180), 0, -Math.sin(238 * Math.PI / 180)]),     // from the record's centre to the grip
  before: 0.09, after: 0.07,                // how far out the hand lines up, and how far straight out it pulls away
  bend: 1.1, lift: [0.2, 0.75],            // most the wrist bends, radians; when the elbow comes up, as shares of the beat
  body: V([-0.34, 0.84, -0.80]), bodyLate: V([-1.05, 0.98, -1.05]), shoulder: V([-0.42, 0.95, -0.50]), shoulderLate: V([-0.80, 1.12, -0.45]),
  from: V([-0.42, 0.72, -0.92]), to: V([-1.18, 0.98, -1.12]),
}

export function createHand(data, timeline, id, m = MOTION) {
  const beat = timeline.beats.find((b) => b.name === 'record-down')
  const grab = beat.start, drop = beat.start + beat.duration * m.let
  const start = grab - m.reach, end = drop + m.leave
  const g = { p: V(data.grip.position), q: Q(data.grip.rotation) }
  const axis = V(data.axis), L = data.forearm
  const names = Object.keys(data.poses.open)
  const pose = Object.fromEntries(Object.entries(data.poses).map(([k, v]) => [k, Object.fromEntries(names.map((n) => [n, Q(v[n])]))]))

  const record = (t) => { const n = timeline.at(t).nodes['record_' + id]; return { p: V(n.position).add(SPINDLE), q: Q(n.rotation) } }
  const hold = (t) => { const r = record(t); return { p: g.p.clone().applyQuaternion(r.q).add(r.p), q: r.q.clone().multiply(g.q), out: m.rim.clone().applyQuaternion(r.q) } }
  const palm = V(data.wristRest.palm), fwd = axis.clone().negate(); fwd.addScaledVector(palm, -fwd.dot(palm)).normalize()
  /** The held orientation, turned until the wrist is nearly straight at this place. */
  const relaxed = (q, p, body) => { const e = fwd.clone().negate().applyQuaternion(q), want = body.clone().sub(p).normalize(); return new THREE.Quaternion().slerp(swing(e, want), 0.75).multiply(q) }

  function wristAt(t) {
    if (t < grab) {
      const h = hold(grab), k = jerk((t - start) / m.reach)
      const line = h.p.clone().addScaledVector(h.out, m.before)
      return { p: bezier(m.from, m.from.clone().lerp(line, 0.4), line, h.p, k), q: h.q.clone().slerp(relaxed(h.q, m.from, m.body), 1 - k), open: 1 - jerk((t - grab + m.close) / m.close) }
    }
    if (t <= drop) return { ...hold(t), open: 0 }
    const h = hold(drop + m.follow * (1 - Math.exp(-(t - drop) / m.follow))), k = jerk((t - drop) / m.leave)
    return { p: bezier(h.p, h.p.clone().addScaledVector(h.out, m.after), m.to.clone().lerp(h.p, 0.45), m.to, k), q: h.q.clone().slerp(relaxed(h.q, m.to, m.bodyLate), k), open: jerk((t - drop) / m.open) }
  }

  // The forearm would like to point at the visitor's side (`body`), but the wrist only bends so far, so the elbow gives way smoothly.
  const ease3 = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t) }
  function arm(w, t) {
    const lift = ease3(m.lift[0], m.lift[1], (t - grab) / beat.duration)
    const body = m.body.clone().lerp(m.bodyLate, lift), want = body.sub(w.p).normalize(), easy = fwd.clone().negate().applyQuaternion(w.q)
    const ang = easy.angleTo(want), turn = new THREE.Vector3().crossVectors(easy, want).normalize()
    const a = easy.clone().applyAxisAngle(turn, m.bend * Math.tanh(ang / m.bend)), elbow = w.p.clone().addScaledVector(a, L)
    const S = m.shoulder.clone().lerp(m.shoulderLate, lift), n = new THREE.Vector3().crossVectors(a, new THREE.Vector3(0, 1, 0)).normalize()
    return { S, elbow, a, n }
  }
  const cuffOf = (w, a) => swing(axis.clone().applyQuaternion(w.q), a).multiply(w.q)
  const ref = (() => { const w = wristAt(grab + (drop - grab) * 0.6), r = arm(w, grab + (drop - grab) * 0.6); return basis(axis, r.n.applyQuaternion(cuffOf(w, r.a).invert())) })().invert()

  function at(t) {
    t = Math.min(end, Math.max(start, t))
    const w = wristAt(t), r = arm(w, t), cuff = cuffOf(w, r.a), fore = basis(r.a, r.n).multiply(ref)
    if (cuff.dot(fore) < 0) fore.set(-fore.x, -fore.y, -fore.z, -fore.w)
    const up = swing(r.a, r.S.clone().sub(r.elbow).normalize()).multiply(fore), bones = {
      hand: { p: w.p, q: w.q }, cuff: { p: w.p, q: cuff }, mid: { p: w.p.clone().lerp(r.elbow, 0.5), q: fore.clone().slerp(cuff, 0.5) },
      fore: { p: r.elbow, q: fore }, upper: { p: r.elbow, q: up },
    }
    for (const n of names) bones[n] = { q: pose['pinch-edge'][n].clone().slerp(pose.open[n], w.open) }
    // how hard the wrist is bent: towards the palm or back (flex), and towards thumb or little finger (side)
    const f = r.a.clone().applyQuaternion(w.q.clone().invert()).multiplyScalar(-1), side = V(data.wristRest.side)
    const deg = 180 / Math.PI, twist = 2 * Math.acos(Math.min(1, Math.abs(cuff.dot(fore)))) * deg
    return { visible: t > start && t < end, bones, open: w.open, wrist: { flex: -Math.atan2(f.dot(palm), f.dot(fwd)) * deg, side: Math.asin(clamp(Math.abs(f.dot(side))) * Math.sign(f.dot(side))) * deg, twist }, elbow: r.elbow, shoulder: r.S }
  }
  return { at, start, grab, drop, end, beat }
}

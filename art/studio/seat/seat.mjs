// Stoley's own arms from the chair, playing the STOLEY-01 and the keyboard. Arms, sleeves, proportions and wrists are those of the record change: its own solver (pov.mjs) places
// them. Nothing here moves the camera, and there is no clip: where a hand goes follows from where the control is. The page's axes, metres, seconds. How to use it: NOTES.md
//
// Two layers. The hand travels, arm first, at a person's speed, and can be sent elsewhere at any moment without a jolt. On top of it every finger that has a control is put exactly
// over or on it, frame by frame, so a held key stays under its finger while the hand moves on.
import { createHands, seated, DIGITS } from './hand.mjs'
import { SEATS, KNOBS } from './rests.mjs'
import RESTS from './rests.json'
import TIPS from './tips.json'
import GRIPS from './grips.json'

/** Seconds and metres. `strike`: from waiting to fully down. `hold`: a key is down at least this long. `stay`: how long a hand waits where it last played. */
export const PLAY = { strike: 0.075, quick: 0.045, release: 0.12, hold: 0.12, stay: 1.5, fastest: 0.78, hover: 0.0055, enter: 1.15 }
/** A knob between thumb and index finger; the poses are pinch.mjs's. Degrees: how far one hold turns, and where the next begins. Seconds: closing, letting go and reaching back, and until he leaves a knob nobody turns. */
const GRIP = { turn: 28, back: -22, close: 0.14, again: 0.24, hold: 0.7 }
const SIDES = ['left', 'right'], Y = [0, 1, 0], N = 31
/** How far down each kind goes under the finger, and how far from its middle a finger may land: across, and along towards him and away. */
const KINDS = { pad: { travel: 0.003, free: [0.001, 0.004] }, transport: { travel: 0.002, free: [0.005, 0.005] }, mute: { travel: 0.0012, free: [0.001, 0.001] }, knob: { travel: 0, free: [0.0015, 0.0015] } }
const RAD = Math.PI / 180, some = (x) => Math.min(1, Math.max(0, x)), within = (x, a, b) => Math.min(b, Math.max(a, x)), jerk = (x) => { x = some(x); return x * x * x * (10 - 15 * x + 6 * x * x) }, soft = (x) => { x = some(x); return x * x * (3 - 2 * x) }
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], sub = (a, b) => add(a, b, -1), size = (a) => Math.hypot(a[0], a[1], a[2]), arr = (v) => [v.x, v.y, v.z]

/** Small linear equations, by elimination. */
function solve(A, b) { const n = b.length, m = A.map((r, i) => [...r, b[i]]); for (let i = 0; i < n; i++) { let p = i; for (let r = i + 1; r < n; r++) if (Math.abs(m[r][i]) > Math.abs(m[p][i])) p = r; [m[i], m[p]] = [m[p], m[i]]; for (let r = 0; r < n; r++) if (r !== i) { const k = m[r][i] / m[i][i]; for (let c = i; c <= n; c++) m[r][c] -= k * m[i][c] } } return m.map((r, i) => r[n] / r[i]) }

// ---- controls

const U = 0.789 / 2043, FRONT = 1.2582 + 3 * U, FRONT_B = 1.2582 + 124 * U, HINGE = 1.2582 + 352 * U, WIDE = 0.0231585, LOW = -0.67 + (284 - 1061.5) * U, IVORY = 0.7945, OFF = { 1: -7, 3: 2, 6: -9, 8: 0, 10: 9 }, WHITE = { 0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6 }
const keyed = (name, black, front, z, top, hinge) => ({ name, position: [front + (black ? 0.03 : 0.027), top, z], up: Y, travel: 0.01, free: black ? [0.002, 0.016] : [0.0045, 0.013], hinge, length: hinge - front, black })
/** A key of the Launchkey by its MIDI number, 36 to 84, where it stands on the desk. */
export function keyOf(n) {
  const o = (n - 36) % 12, base = 7 * Math.floor((n - 36) / 12), black = !(o in WHITE), z = black ? LOW + (base + WHITE[o - 1] + 1) * WIDE + OFF[o] * U : LOW + (base + WHITE[o] + 0.5) * WIDE
  return keyed('key_' + n, black, black ? FRONT_B : FRONT, z, black ? IVORY + 0.0112 : IVORY, HINGE)
}
/** A control as a target. `node` is its three.js mesh or group, wherever it hangs, e.g. pad_0_03 or key_60, not pressed at that moment. */
export function targetOf(node) {
  const [kind, n] = node.name.split('_'); node.updateWorldMatrix(true, true)
  const box = [[9, 9, 9], [-9, -9, -9]], own = [[9, 9, 9], [-9, -9, -9]], put = (b, p) => p.forEach((x, i) => { b[0][i] = Math.min(b[0][i], x); b[1][i] = Math.max(b[1][i], x) })
  const turn = (e, p, w) => [0, 1, 2].map((i) => e[i] * p[0] + e[4 + i] * p[1] + e[8 + i] * p[2] + e[12 + i] * w), E = node.matrixWorld.elements, back = node.matrixWorld.clone().invert().elements
  node.traverse((m) => { if (!m.geometry) return; if (!m.geometry.boundingBox) m.geometry.computeBoundingBox(); const { min, max } = m.geometry.boundingBox; for (let i = 0; i < 8; i++) { const p = turn(m.matrixWorld.elements, [i & 1 ? max.x : min.x, i & 2 ? max.y : min.y, i & 4 ? max.z : min.z], 1); put(box, p); put(own, turn(back, p, 1)) } })
  if (kind === 'key') { const like = keyOf(+n), front = box[0][0], at = E[12]; return keyed(node.name, like.black, front, (box[0][2] + box[1][2]) / 2, box[1][1], at > front + 0.05 && at < front + 0.2 ? at : front + like.length) }
  const up = turn(E, Y, 0), l = size(up); return { name: node.name, position: turn(E, [(own[0][0] + own[1][0]) / 2, own[1][1], (own[0][2] + own[1][2]) / 2], 1), ...(kind === 'knob' ? { round: (own[1][0] - own[0][0]) / 2 } : {}), up: up.map((x) => x / l), ...(KINDS[kind] ?? KINDS.knob) }
}

// ---- one smooth way for a list of numbers: from where they are, with the speed they have, to rest at `to`

function way(from, to, T, lift = 0, late = null) {
  const { p, v, a } = from, c = p.map((_, i) => { const t = late ? T + late[i] : T, d = to[i] - p[i], V = v[i] * t, A = a[i] * t * t; return [p[i], V, A / 2, 10 * d - 6 * V - 1.5 * A, -15 * d + 8 * V + 1.5 * A, 6 * d - 3 * V - 0.5 * A, t] })
  const at = (t) => c.map(([a0, a1, a2, a3, a4, a5, L], i) => { const u = t / L, x = u >= 1 ? to[i] : a0 + u * (a1 + u * (a2 + u * (a3 + u * (a4 + u * a5)))); if (i !== 1 || !lift || t >= T || t <= 0) return x; const w = t / T; return x + lift * 64 * (w * (1 - w)) ** 3 })
  return { at, to, T, end: T + (late ? Math.max(...late) : 0), now(t) { const e = 1e-3, x = at(t); if (t <= e) return t <= 0 ? from : { p: x, v, a }; const b = at(t - e), f = at(t + e); return { p: x, v: f.map((q, i) => (q - b[i]) / (2 * e)), a: f.map((q, i) => (q - 2 * x[i] + b[i]) / (e * e)) } } }
}
const still = (p) => ({ p, v: p.map(() => 0), a: p.map(() => 0) }), LATE = [0, 0, 0, 0.05, 0.06, 0.06]
/** The hand's way: longer for a longer way, and never faster than a person. `place(numbers)` gives the wrist in the room. */
function travel(from, to, { calm = 1, least = 0.25, lift, place = (x) => x } = {}) {
  const d = size(sub(place(to), place(from.p))), up = lift ?? within(0.09 * d, 0, 0.016); let T = Math.max(d < 0.006 ? 0.18 : least + 0.7 * d, 2.4 * d) * calm, w
  for (let k = 0; k < 14; k++) { w = way(from, to, T, up, LATE); let last = place(w.at(0)), most = 0; for (let i = 1; i <= 24; i++) { const x = place(w.at((T * i) / 24)); most = Math.max(most, (size(sub(x, last)) * 24) / T); last = x } if (most <= PLAY.fastest / calm) break; T *= 1.08 }
  return w
}

// ---- two hands and the room between them

// tip to middle joint to knuckle to wrist for each digit, then the forearm: the balls of `now.solid`
const LINKS = [...[0, 3, 6, 9, 12].flatMap((i) => [[i, i + 1], [i + 1, i + 2], [i + 2, 15]]), [15, 16]]
/** Closest approach of two tapered pieces. */
function near(a0, a1, b0, b1) {
  const d = (p, q) => q.map((v, i) => v - p[i]), dot = (p, q) => p[0] * q[0] + p[1] * q[1] + p[2] * q[2], u = d(a0, a1), v = d(b0, b1), w = d(b0, a0), A = dot(u, u), B = dot(u, v), C = dot(v, v), D = dot(u, w), E = dot(v, w), one = (x) => Math.min(1, Math.max(0, x))
  const M = A * C - B * B; let s = M > 1e-12 ? one((B * E - C * D) / M) : 0, t = C > 1e-12 ? one((B * s + E) / C) : 0; s = A > 1e-12 ? one((B * t - D) / A) : 0
  const p = [0, 1, 2].map((i) => a0[i] + u[i] * s - b0[i] - v[i] * t); return Math.hypot(...p) - (a0[3] + (a1[3] - a0[3]) * s) - (b0[3] + (b1[3] - b0[3]) * t)
}
export function gapOf({ left, right }) { if (!left || !right) return [9]; let best = [9]; const at = (S, i, j) => { const b = Array.from(S.slice(i * 4, i * 4 + 4)); if (i === 15 && j < 15) b[3] = 0.024; return b }; LINKS.forEach(([a, b], i) => LINKS.forEach(([c, e], j) => { const g = near(at(left, a, i), at(left, b, i), at(right, c, j), at(right, e, j)); if (g < best[0]) best = [g, i, j] })); return best }
/** So much air stays between them where one can choose, and at least so much while they move, metres. */
const AIR = { rest: 0.012, least: 0.006 }

/** `calm`: reduced motion. Then nothing breathes and no hand moves. */
export function createSeat({ calm = false } = {}) {
  let step = 0, H = null, place = null, time = 0, shown = 0, goal = 0, now = null, stale = true, octave = 0, open = true, seat = null, chair = null, chairAt = 0, moving = 0, queue = [], over = [], waiting = false
  const hands = {}, part = { track: null, on: false, w: 0, t: 0 }

  // ---- hands, everything in the frame of the seat; a left hand as its mirror image
  const home = (side) => RESTS[place === 'keys' ? 'keys' + (octave ? (octave > 0 ? '+1' : '-1') : open ? '-open' : '') : place][side], base = (h, x) => { const s = h.home.slice(); for (let i = 0; i < 6; i++) s[i] = x[i]; return s }
  /** The control in one hand's frame: its middle, the ways across, along and out, and how far a finger may land from the middle. */
  const seen = (t, side) => { const kind = KINDS[t.name.split('_')[0]] ?? KINDS.knob; const u = t.up ?? Y; return { p: arr(seat.toHand(t.position, side)), up: arr(seat.wayToHand(u, side)), x: arr(seat.wayToHand([0, 0, 1], side)), z: arr(seat.wayToHand([u[1], -u[0], 0], side)), free: t.free ?? kind.free, travel: t.travel ?? kind.travel } }
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
  /** Where on the control this fingertip lands most easily. */
  const land = (c, tip, f) => { const d = sub(tip, c.p); return add(add(c.p, c.x, within(dot(d, c.x), -c.free[0], c.free[0])), c.z, within(dot(d, c.z), f === 'f5' ? -0.5 * c.free[1] : -c.free[1], c.free[1])) }      // the little finger slides back most
  const tipsAt = (s, up) => Object.fromEntries(Object.entries(H.touch(s, up)).map(([f, p]) => [f, arr(p)]))
  const level = () => ({ x: seat.wayToHand(place === 'desk' ? [-0.08716, 0.99619, 0] : Y, 'right') }.x)
  /** What lies under a fingertip: the pads' slope, or white and black keys. */
  const floor = (p, side) => { const x = roomX(p, side); return place === 'keys' ? IVORY + 0.0112 * soft((x - 1.29) / 0.01) : KNOBS.reduce((most, [a, b, top, r]) => { const near = 1 - soft((Math.hypot(x - a, roomZ(p, side) - b) - r - 0.006) / 0.008); return near ? Math.max(most, most + (top + 0.002 - most) * near) : most }, Math.max(0.764, 0.7724 + (x - 1.3429) * 0.28)) }
  const roomX = (p, side) => { const e = seat.M.elements; return e[0] * (side === 'left' ? -p[0] : p[0]) + e[8] * p[2] + e[12] }
  const roomZ = (p, side) => { const e = seat.M.elements; return e[2] * (side === 'left' ? -p[0] : p[0]) + e[10] * p[2] + e[14] }
  const inRoom = (side) => (s) => { const e = seat.M.elements, x = side === 'left' ? -s[0] : s[0]; return [e[0] * x + e[8] * s[2] + e[12], s[1], e[2] * x + e[10] * s[2] + e[14]] }

  /** The hand belongs further out: it turns out with the forearm. */
  const turnedBy = (h, x) => within((-70 * (x - h.home[0])), -16, 16)
  function fresh(side) { const s = home(side); return { side, home: s, path: way(still(s.slice(0, 6)), s.slice(0, 6), 1), start: time - 9, fingers: {}, off: Object.fromEntries(DIGITS.map((f) => [f, { from: [0, 0, 0], start: -9, d: Array(4).fill(0), raise: 0, ahead: -0.02 }])), free: time - 9, away: true, dip: 0, tilt: 0, aside: 0 } }
  const goalOf = (h) => base(h, h.path.to), held = (e) => e.down || (e.phase !== 'near' && !(e.phase === 'lift' && e.h >= 0))

  /** How much too low palm and thumb are over the knobs. */
  const over_ = (s, side) => { const e = seat.M.elements, m = side === 'left' ? -1 : 1; let most = 0; for (const p of H.under(s)) { const x = e[0] * m * p.x + e[8] * p.z + e[12], z = e[2] * m * p.x + e[10] * p.z + e[14]; for (const [a, b, top, r] of KNOBS) if (top + 0.004 - p.y > most && Math.hypot(x - a, z - b) < r + 0.005) most = top + 0.004 - p.y } return most }
  /** How far, in metres, each finger comfortably goes sideways from where it hangs. */
  const REACH = { f1: 0.036, f2: 0.012, f3: 0.01, f4: 0.01, f5: 0.016 }
  /** Moves and turns the whole hand so that every finger has about the same trouble to reach its control: a wide chord turns it in until thumb and little finger both arrive. */
  function settle(h, to, tip, list) {
    const w = [to[0], to[2]], calmYaw = (x) => (h.home[3] + turnedBy(h, x) - to[3]) * RAD; let dx = 0, dz = 0, th = 0, rest = []
    for (let k = 0; k < 6; k++) {
      const A = [[400, 0, 0], [0, 400, 0], [0, 0, 30]], b = [-400 * dx, -400 * dz, -30 * (th - calmYaw(to[0] + dx))]; rest = []
      for (const { f, c, at } of list) {
        const x = tip[f][0] - w[0], z = tip[f][2] - w[1], X = x * Math.cos(th) + z * Math.sin(th), Z = z * Math.cos(th) - x * Math.sin(th), q = [w[0] + X + dx, tip[f][1], w[1] + Z + dz], e = sub(at ?? land(c, q, f), q); rest.push({ f, side: dot(e, c.x), along: dot(e, c.z) })
        for (const [n, u] of [[c.x, 1 / REACH[f] ** 2], [c.z, 1 / 0.015 ** 2]]) { const J = [n[0], n[2], n[0] * Z - n[2] * X], r = dot([e[0], 0, e[2]], n); for (let i = 0; i < 3; i++) { b[i] += u * J[i] * r; for (let j = 0; j < 3; j++) A[i][j] += u * J[i] * J[j] } }
      }
      const g = solve(A, b); dx += g[0]; dz += g[1]; th += g[2]; if (Math.abs(g[0]) + Math.abs(g[1]) < 1e-5) break
    }
    return { x: to[0] + dx, z: to[2] + dz, yaw: within(to[3] + th / RAD, h.home[3] - 24, h.home[3] + 30), rest, far: Math.hypot(dx, dz) }
  }
  /** Sends one hand so that all its fingers with a control reach it, moving no more than that takes. */
  function send(h, { calmly = 1, x = null } = {}) {
    const up = level(), busy = Object.entries(h.fingers), from = h.path.now(time - h.start); let to = x ?? h.path.to.slice(); if (!x) to[4] = h.home[4]
    for (let k = 0; !x && busy.length && k < 7; k++) {
      const tip = tipsAt(base(h, to), up), list = busy.map(([f, e]) => ({ f, c: seen(e.target, h.side), at: e.at && held(e) ? e.at : null })), n = settle(h, to, tip, list), rise = list.reduce((a, o) => a + (o.at ?? land(o.c, tip[o.f], o.f))[1] + PLAY.hover - tip[o.f][1], 0) / list.length
      to = [n.x, to[1] + Math.sign(rise) * Math.max(0, Math.abs(rise) - 0.001), n.z, n.yaw, to[4], to[5]]
      // palm and thumb over a knob: the wrist goes up and the hand tips forward, so the fingers stay where they are
      const need = place === 'desk' ? within(over_(base(h, to), h.side), 0, 0.02) : 0; if (need > 2e-4) { to[1] += 1.5 * need; to[4] = Math.max(h.home[4] - 16, to[4] - (1.5 * need) / 0.16 / RAD) } else if (n.far < 2e-4) break
    }
    if (size(sub(to, h.path.to)) > 5e-4) { h.path = travel(from, to, { calm: calmly }); h.start = time; h.away = true }
    // where each finger lands, and how far that is from where it would hang by itself once the hand is there
    const tip = tipsAt(goalOf(h), up), left = Math.max(0, h.path.T - (time - h.start)); for (const [f, e] of busy) { const c = seen(e.target, h.side); if (!e.at || !held(e)) e.at = land(c, tip[f], f); e.c = c; const shift = sub(e.at, tip[f]), changed = e.start !== time && size(sub(shift, e.shift)) > 5e-4 && (e.phase === 'near' || e.phase === 'wait'); e.shift = shift; if (changed) { const o = h.off[f]; o.from = o.now; e.start = time } if (e.start === time) e.reach = Math.max(0.06, left) }
  }
  const letGo = (h, f) => { const o = h.off[f]; o.from = o.now ?? [0, 0, 0]; o.start = time; delete h.fingers[f] }
  function engage(h, f, target, down, group) {
    const was = h.fingers[f]; if (was?.target.name === target.name) { if (down) { was.down = true; was.group = group; was.quick = true; if (was.phase === 'near') was.phase = 'wait'; else if (was.phase === 'down' || was.phase === 'lift') Object.assign(was, { phase: 'again', since: time, h0: was.h }) } return was }
    const o = h.off[f]; o.from = o.now ?? [0, 0, 0]; o.start = time
    return (h.fingers[f] = { target, f, hand: h, start: time, reach: 0.06, phase: down ? 'wait' : 'near', down, group, h: PLAY.hover, at: null })
  }

  // ---- who takes what
  const TASTE = { keys: { f1: 0.1, f2: 0, f3: 0, f4: 0.15, f5: 0.25 }, desk: { f1: 6, f2: 0, f3: 0.05, f4: 0.5, f5: 1.4 } }
  /** The best fingers of one hand for these controls, given what it already holds. */
  function fit(h, list) {
    if (!list.length) return { cost: 0, x: h.path.to[0], fingers: [] }
    const order = h.side === 'left' ? [...DIGITS].reverse() : DIGITS, tip = tipsAt(goalOf(h), level()), kept = Object.entries(h.fingers).filter(([, e]) => held(e)).map(([f, e]) => ({ f, target: e.target })); let best = null
    const all = [...kept, ...list.map((target) => ({ target }))].sort((a, b) => a.target.position[2] - b.target.position[2]), C = all.map((o) => seen(o.target, h.side)); if (all.length > 5) return null
    const go = (i, k, chosen) => {
      if (i === all.length) {
        const n = settle(h, h.path.to, tip, chosen.map((f, j) => ({ f, c: C[j], at: all[j].f ? h.fingers[f].at : null }))); let cost = (n.far / 0.06) * (kept.length ? 3 : 1) + (Math.abs(n.yaw - h.home[3]) / 25) ** 2
        for (const [j, o] of n.rest.entries()) { const a = Math.abs(o.side) / REACH[o.f]; if (a > (all[j].f ? 1.1 : 1.9) || Math.abs(o.along) > 0.022) return; cost += 1.5 * a * a + (o.along / 0.02) ** 2 + (all[j].f ? 0 : TASTE[place][o.f] + (all[j].target.black ? { f1: 1.5, f5: 0.4 }[o.f] ?? 0 : 0)) }
        // neighbouring keys, neighbouring fingers; only the thumb stands off
        if (place === 'keys') for (let j = 1; j < all.length; j++) { const gap = (all[j].target.position[2] - all[j - 1].target.position[2]) / WIDE, a = Math.abs(DIGITS.indexOf(chosen[j]) - DIGITS.indexOf(chosen[j - 1])); cost += 0.5 * Math.max(0, a - gap - 0.3) + (chosen[j] !== 'f1' && chosen[j - 1] !== 'f1' ? 0.5 * Math.max(0, gap - a - 0.6) : 0) }
        if (!best || cost < best.cost) best = { cost, x: n.x, fingers: chosen.map((f, j) => [f, all[j]]).filter(([, o]) => !o.f) }; return
      }
      for (let n = k; n < 5; n++) { const f = order[n]; if (all[i].f ? all[i].f !== f : kept.some((o) => o.f === f)) continue; go(i + 1, n + 1, [...chosen, f]) }
    }
    go(0, 0, []); return best
  }
  function assign(list, down) {
    // fingers that are there already stay, unless a chord needs another hand position
    const group = { all: [] }, there = (t) => { for (const h of Object.values(hands)) for (const [f, e] of Object.entries(h.fingers)) if (e.target.name === t.name) return { h, f, e } }, some_ = list.map(there), all = some_.every(Boolean)
    const want = list.filter((t, i) => { const o = some_[i]; if (!o || !(all || held(o.e))) return true; if (down) { engage(o.h, o.f, t, true, group); group.all.push(o.e); o.h.free = Infinity } return false }).sort((a, b) => a.position[2] - b.position[2])
    if (want.length) {
      let best = null
      for (let n = 0; n <= want.length; n++) {
        const l = fit(hands.left, want.slice(0, n)), r = fit(hands.right, want.slice(n)); if (!l || !r) continue
        let cost = l.cost + r.cost; const gap = l.x + r.x, least = place === 'keys' ? 0.1 : 0.13; if (place === 'desk') {
          // each hand keeps to its own side of the pads, and only one that holds nothing down can make room for the other
          for (const [h, a] of [[hands.left, l], [hands.right, r]]) if (a.fingers.length) cost += (Math.max(0, h.home[0] - 0.05 - a.x) / 0.02) ** 2
          if (gap < 0.15 && (l.fingers.length || busy(hands.left)) && (r.fingers.length || busy(hands.right))) cost += ((0.15 - gap) / 0.01) ** 2
        } else if (gap < least) cost += ((least - gap) / 0.02) ** 2; if (place === 'keys' && want.length > 2) cost += 5 * Math.abs(n - 1) + (l.fingers.length === 1 && l.fingers[0][0] !== 'f5' ? 1.5 : 0)      // a chord: the low note left, the others right
        if (!best || cost < best.cost) best = { cost, l, r }
      }
      // rather wait a moment for the hand on that side than send the other across it
      if (place === 'desk' && want.length === 1 && best?.cost > 14) best = null
      if (best) for (const [side, x] of [['left', best.l], ['right', best.r]]) { const h = hands[side]; if (!x.fingers.length) continue; loose(h); for (const [f, e] of Object.entries(h.fingers)) if (!held(e) && !x.fingers.some(([g, o]) => g === f && o.target.name === e.target.name)) letGo(h, f); for (const [f, o] of x.fingers) { const e = engage(h, f, o.target, down, group); group.all.push(e) } h.free = Infinity; send(h) }
      else if (want.length > 1) return want.filter((t) => assign([t], down).length)
      else return want
    }
    apart(Object.values(hands).find((h) => group.all.some((e) => e.hand === h))); return []
  }

  /** The hand that has nothing to do makes room. */
  const busy = (h) => h.grip?.down || h.grip?.shut > 0 || Object.values(h.fingers).some(held)
  const solidAt = (h, x) => H.solid(H.pose(base(h, x), h.side, seat), h.side)
  /** How far this hand has to go outwards from `x` until it is clear of where the other one will be. */
  function clear(h, x, other) { const o = solidAt(other, other.path.to); let out = 0; for (let k = 0; k < 6; k++) { const y = x.slice(); y[0] += out; const g = gapOf({ [h.side]: solidAt(h, y), [other.side]: o })[0]; if (g >= AIR.rest - 5e-4) break; out += AIR.rest - g } return out }
  function apart(for_) {
    if (place === 'desk') {
      const idle = [hands.left, hands.right].find((h) => h !== for_ && !busy(h)); if (!idle) return
      const other = idle === hands.left ? hands.right : hands.left, out = clear(idle, idle.path.to, other); if (!out) return
      for (const f of Object.keys(idle.fingers)) letGo(idle, f); loose(idle); const x = idle.path.to.slice(); x[0] += out; send(idle, { x }); idle.free = time + PLAY.stay; return
    }
   { const [l, r] = [hands.left, hands.right], gap = l.path.to[0] + r.path.to[0], idle = [l, r].find((h) => !Object.keys(h.fingers).length && !h.grip), need = 0.1; if (gap < need && idle) { const x = idle.path.to.slice(); x[0] += need - gap; send(idle, { x }); idle.free = time + PLAY.stay } }
  }

  // ---- a knob between thumb and index finger
  const gripAt = (name) => Object.values(hands).find((h) => h.grip?.name === name)
  const loose = (h) => { if (!h.grip) return; h.left = { ...h.grip, shut: h.grip.shut, at: time, w: h.grip.w }; h.grip = null }
  /** Takes a knob, or waits over it with open fingers. The tracks' knobs stand on the left, the three large ones on the right. */
  function pinch(target, down) {
    let h = gripAt(target.name)
    if (!h) {
      const set = GRIPS[target.name]; if (!set) return null
      h = hands[target.position[2] > -0.05 ? 'right' : 'left']; for (const f of Object.keys(h.fingers)) letGo(h, f)
      h.grip = { name: target.name, set, angle: null, base: 0, swap: null, last: time, down: false, shut: 0, from: h.grip ?? h.left, w: 0, since: time }; h.left = null
      send(h, { x: set.open.slice(0, 6) }); h.grip.T = Math.max(0.16, h.path.T - (time - h.start)); apart(h)
    }
    if (down) h.grip.down = true
    h.free = Infinity; return h.grip
  }
  const mixed = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k)
  /** The closed hand `a` degrees into its turn. */
  function turnedTo(set, a) { const n = set.turns.length - 1, u = within((a / GRIP.turn + 1) / 2, 0, 1) * n, i = Math.min(n - 1, Math.floor(u)), P = (k) => set.turns[within(k, 0, n)], t = u - i; return P(i).map((b, j) => { const c = P(i + 1)[j], m0 = i ? (c - P(i - 1)[j]) / 2 : c - b, m1 = i < n - 1 ? (P(i + 2)[j] - b) / 2 : c - b; return b + t * (m0 + t * (3 * (c - b) - 2 * m0 - m1 + t * (m0 + m1 - 2 * (c - b)))) }) }
  /** The hand at a knob: closes when it is there, goes round with it, and past what a wrist does lets go, reaches back and takes it again. */
  function hold(h, s) {
    const g = h.grip
    if (g) {
      const there = time - g.since > g.T - 0.02; g.w = jerk((time - g.since) / g.T)
      g.shut = within(g.shut + (g.down && there ? 1 : -1) * (step / GRIP.close), 0, 1); if (g.angle === null) g.angle = 0
      if (g.shut < 1 && !g.swap) g.base = g.angle - (g.turned ?? 0) * (g.shut > 0 ? 1 : 0)
      let a = g.angle - g.base, open = 0
      if (!g.swap && Math.abs(a) > GRIP.turn) g.swap = { since: time, from: g.base, back: GRIP.back * Math.sign(a) }
      if (g.swap) { const k = (time - g.swap.since) / GRIP.again; g.base = g.swap.from + (g.angle + g.swap.back - g.swap.from) * jerk((k - 0.2) / 0.6); a = g.angle - g.base; open = soft(k / 0.25) * soft((1 - k) / 0.25); if (k >= 1) g.swap = null }
      g.turned = within(a, -GRIP.turn, GRIP.turn); g.firm = soft(g.shut) * (1 - open)
      const shut = turnedTo(g.set, g.turned), p = mixed(g.set.open.map((x, i) => x + 0.6 * (shut[i] - g.set.turns[2][i])), shut, g.firm), k = g.w
      // the wrist's way leads to the open hand; from there it goes with the fingers
      for (let i = 0; i < 6; i++) s[i] += (p[i] - g.set.open[i]) * k
      if (g.from?.shape) for (let i = 0; i < N; i++) s[i] += i < 6 ? g.from.off[i] * (1 - k) : g.from.shape[i] - s[i]
      for (let i = 6; i < N; i++) s[i] += (p[i] - s[i]) * k
      g.shape = s.slice(); g.off = p.slice(0, 6).map((x, i) => (x - g.set.open[i]) * k); return k
    }
    const l = h.left; if (!l?.shape) return 0
    const k = 1 - jerk((time - l.at) / 0.4); if (k <= 0) { h.left = null; return 0 }
    for (let i = 0; i < 6; i++) s[i] += l.off[i] * k; for (let i = 6; i < N; i++) s[i] += (l.shape[i] - s[i]) * k; return k
  }

  // ---- one finger, one frame
  function stroke(h, e) {
    const c = e.c, t = time - e.since, deep = c.travel * (e.target.length ? (e.target.hinge - roomX(e.at, h.side)) / e.target.length : 1); e.deep = deep
    if (e.phase === 'wait') {
      const near = (o) => { const k = o.hand; return o.phase !== 'wait' || (time - k.start > k.path.T - 0.03 && time - o.start > o.reach - 0.061) }; if (e.group.all.every(near)) { for (const o of e.group.all) if (o.phase === 'wait') Object.assign(o, { phase: 'strike', since: time, h0: o.h }) }
    }
    if (e.phase === 'strike') { const x = some((time - e.since) / ((place === 'keys' ? PLAY.quick : PLAY.strike) * (e.brisk ?? 1))); e.h = e.h0 + (-deep - e.h0) * x ** 1.7 * (1.7 - 0.7 * x); if (x >= 1) { e.phase = 'down'; e.since = time } }
    else if (e.phase === 'down') { e.h = -deep; if (!e.down && t >= (e.quick ? PLAY.hold / 2 : PLAY.hold)) { e.phase = 'lift'; e.since = time; e.h0 = e.h } }
    else if (e.phase === 'again') { const x = (time - e.since) / 0.035, to = Math.max(e.h0, 0.002); e.h = e.h0 + (to - e.h0) * soft(x); if (x >= 1) Object.assign(e, { phase: 'strike', since: time, h0: e.h, brisk: 0.8 }) }
    else if (e.phase === 'lift') { const x = (time - e.since) / PLAY.release; e.h = e.h0 + (PLAY.hover - e.h0) * soft(x); if (x >= 1) { e.phase = 'near'; e.h = PLAY.hover; e.brisk = 1 } }
  }
  /** The way along the control's face, away from him: a pad leans, and a key turns about its far end as it goes down. */
  const slope = (e, side) => { const k = e.target.length && e.h < 0 ? -e.h / (e.target.hinge - roomX(e.at, side)) : 0, v = add(e.c.z, Y, k), l = size(v); return v.map((x) => x / l) }
  const EASY = 4e-9      // how strongly a finger is drawn back to the bend it has by itself
  const GIVE = { f1: 0.3, f2: 0.35, f3: 0.25, f4: 0.3, f5: 0.8 }, VARS = { f1: [22, 23, 24], f2: [6, 7, 8], f3: [10, 11, 12], f4: [14, 15, 16], f5: [18, 19, 20] }
  /** Bends one finger until its tip is where it should be: a few small least-squares steps from the frame before. */
  function bend(s, f, o, want, up, away, side_, ahead) {
    const k = VARS[f], thumb = f === 'f1', M = thumb ? 4 : 3, put = (d) => { const x = s.slice(); if (thumb) { for (let i = 0; i < 3; i++) { x[22 + i] += d[i]; x[25 + i] += d[3] * H.thumb[i]; x[28 + i] += 0.7 * d[3] * H.thumb[i] } } else { x[k[0]] += d[0]; x[k[1]] += d[1]; x[k[2]] += d[2]; x[k[2] + 1] += 0.5 * d[2] } return x }
    const at = (d) => arr(H.touch(put(d), up, [f])[f]); let d = o.d.slice(), p = at(d)
    // height and side are kept exactly; along the finger the tip may slip, as it does when a joint is straight and only the knuckle can press
    const wide = f === 'f5' ? 40 : 24, low = thumb ? [-45, -45, -45, -30] : [-wide, -45, -s[k[2]] - 9], high = thumb ? [45, 45, 45, 40] : [wide, 45, 55], lean = (v) => add(v, away, -0.8 * dot(v, away)), slip = (e) => { const x = dot(e, away), y = dot(e, side_); return add(add(e, away, -within(x, ahead, 0.0075 - 0.625 * ahead)), side_, -within(y, -loose, loose)) }, loose = place === 'desk' ? 0.0007 : 0.002
    for (let n = 0; n < 5; n++) {
      const e = slip(sub(want, p)); if (n > 1 && size(e) < 4e-5) break
      const J = []; for (let i = 0; i < M; i++) { const y = d.slice(); y[i] += 0.5; J.push(sub(at(y), p).map((v) => v * 2)) }
      let use = J.map((_, i) => i), g
      for (let round = 0; round < 3; round++) { g = solve(use.map((a) => use.map((b) => dot(J[a], lean(J[b])) + (a === b ? EASY : 0))), use.map((a) => dot(J[a], lean(e)) - EASY * d[a])); const stuck = use.filter((v, q) => (d[v] <= low[v] + 1e-6 && g[q] < 0) || (d[v] >= high[v] - 1e-6 && g[q] > 0)); if (!stuck.length) break; use = use.filter((v) => !stuck.includes(v)) }
      // only as far as it helps
      const poor = (x, y) => { const m = slip(sub(want, y)); return dot(m, lean(m)) + EASY * x.reduce((a, v) => a + v * v, 0) }, was = poor(d, p); let l = Math.min(1, 14 / Math.max(1e-9, ...g.map(Math.abs))), better = false
      for (let half = 0; half < 4 && !better; half++, l /= 2.5) { const x = d.slice(); use.forEach((v, q) => { x[v] = within(d[v] + l * g[q], low[v], high[v]) }); const y = at(x); if (poor(x, y) < was) { d = x; p = y; better = true } } if (!better) break
    }
    o.d = d; o.miss = size(slip(sub(want, p))); return put(d)
  }
  /** A quiet hand is never quite still: slow, small, and never the same twice in a while. */
  function alive(s, side) {
    if (calm) return s; const p = side === 'left' ? 1.7 : 0, w = (T, q = 0) => Math.sin((2 * Math.PI * time) / T + p + q); s[1] += 0.0007 * w(4.2); s[0] += 0.0006 * w(7.3, 1); s[2] += 0.0006 * w(9.1, 2); s[4] += 0.35 * w(4.2, -0.7); s[5] += 0.3 * w(6.7, 0.4)
    for (let i = 0; i < 4; i++) s[7 + 4 * i] += 0.5 * w(5.1 + 1.3 * i, 2 * i) + 0.35 * w(2.9 + 0.7 * i, i); s[24] += 0.5 * w(6.1, 3); return s
  }
  function hand(side) {
    const h = hands[side], t = time - h.start, m = h.path.now(t), up = level(), U_ = arr(up), away = arr(seat.wayToHand([1, 0, 0], side)), across = arr(seat.wayToHand([0, 0, 1], side)); let s = base(h, m.p); if (h.shape) { const k = jerk((time - h.shape.start) / h.shape.T); for (let i = 6; i < N; i++) s[i] = h.shape.from[i] + (h.home[i] - h.shape.from[i]) * k; if (k >= 1) h.shape = null }
    // the wrist gives way a little to the movement, and the fingers close a little with speed
    const fast = size(m.v); s[3] += within(9 * m.v[0], -5, 5); s[4] += within(-6 * m.v[1] + 5 * m.v[2], -4, 4); for (let i = 0; i < 4; i++) s[8 + 4 * i] += Math.min(6, 9 * fast); const quiet = s.slice(); s = alive(s, side); const firm = h.grip?.firm ?? 0; if (firm) s = mixed(s, quiet, firm); const gripped = hold(h, s)
    // the hand sinks a little with the finger that presses, most with the little one
    const down = {}; let dip = 0; for (const [f, e] of Object.entries(h.fingers)) { stroke(h, e); down[f] = some((PLAY.hover - e.h) / PLAY.hover); dip = Math.max(dip, (GIVE[f] + (e.target.black ? 0.12 : 0)) * (PLAY.hover - e.h)) } h.dip += (dip - h.dip) * (1 - Math.exp(-step / 0.02)); s[1] -= h.dip
    // and the forearm turns towards the outer fingers
    h.tilt += (2 * (down.f1 ?? 0) - 6 * (down.f5 ?? 0) - h.tilt) * (1 - Math.exp(-step / 0.02)); s[5] += h.tilt
    s[0] += h.aside
    const tip = tipsAt(s, up)
    for (const f of DIGITS) {
      const o = h.off[f], e = h.fingers[f]; let want; o.ahead += ((e ? -0.004 : -0.02) - o.ahead) * (1 - Math.exp(-step / 0.05))
      if (e) { o.raise = 0; const k = jerk((time - e.start) / e.reach), exact = e.phase === 'near' || e.phase === 'wait' ? 0 : e.phase === 'strike' ? soft((time - e.since) / (0.7 * PLAY.strike)) : e.phase === 'lift' ? 1 - soft((time - e.since) / PLAY.release) : 1, d = add(add(e.shift, sub(sub(e.at, tip[f]), e.shift), exact), e.c.up, e.h); want = add(o.from.map((v) => v * (1 - k)), d, k) }
      else {
        want = o.from.map((v) => v * (1 - jerk((time - o.start) / 0.24)))
        const i = DIGITS.indexOf(f), by = Math.max(down[DIGITS[i - 1]] ?? 0, down[DIGITS[i + 1]] ?? 0); if (by && f !== 'f1') want = add(want, U_, -0.0016 * by)      // neighbours go along a little
        const low = floor(add(tip[f], want), side) + 0.001 - (tip[f][1] + want[1]); o.raise += (Math.max(0, low) * (1 - gripped) - o.raise) * (1 - Math.exp(-step / 0.045)); want = add(want, Y, o.raise)
      }
      o.now = want; if (size(want) > 5e-5 || Math.max(...o.d.map(Math.abs)) > 0.05) s = bend(s, f, o, add(tip[f], want), up, e ? slope(e, side) : away, across, o.ahead); else o.d.fill(0)
    }
    return s
  }

  // ---- a piece he knows: both hands' whole way, solved beforehand by perform.mjs
  /** The hand at a moment of the piece, between two of its frames. */
  function played(side, t) { const { frames: n, hz, [side]: F } = part.track, x = (((t * hz) % n) + n) % n, i = Math.floor(x), k = x - i, a = i * N, b = ((i + 1) % n) * N, s = Array(N); for (let j = 0; j < N; j++) s[j] = F[a + j] + (F[b + j] - F[a + j]) * k; return s }
  function draw() {
    if (!H || !place || (shown === 0 && goal === 0)) return null
    if (chair) { const x = chair.at(time - chairAt); seat = seated({ ...SEATS[place], at: [x[0], x[1]], turn: x[2] }); if (time - chairAt >= chair.end) { chair = null; seat = seated(SEATS[place]) } }
    const out = { time, nodes: {}, left: null, right: null, press: [], solid: { left: null, right: null } }, k = 1 - shown
    const both = {}; for (const side of SIDES) both[side] = hand(side)
    // whatever they are doing, one never goes through the other: the one that holds nothing down gives way
    if (place === 'desk') {
      const all = Object.values(hands), g = gapOf(Object.fromEntries(all.map((h) => [h.side, H.solid(H.pose(both[h.side], h.side, seat), h.side)])))[0], miss = AIR.least - g, yields = all.filter((h) => !busy(h))
      for (const h of all) if (miss > 0 && yields.includes(h)) { const more = Math.min(miss / yields.length, 0.9 * step); h.aside += more; both[h.side][0] += more } else if (miss < -0.004) h.aside = h.aside < 1e-5 ? 0 : h.aside * Math.exp(-step / 0.25)
    }
    for (const side of SIDES) { let s = both[side]; if (k >= 1) continue; if (part.w) { const p = jerk(part.w); s = mixed(s, played(side, part.t), p); s[1] += 0.02 * 4 * p * (1 - p) } s[1] -= 0.27 * jerk((k - 0.2) / 0.8); s[2] += 0.29 * jerk(k / 0.9); s[4] += 8 * soft(k); out[side] = H.pose(s, side, seat); out.solid[side] = H.solid(out[side], side) }
    for (const side of SIDES) for (const e of Object.values(hands[side].fingers)) if (e.h < 0) out.press.push({ name: e.target.name, hand: side, finger: DIGITS.indexOf(e.f) + 1, depth: e.target.length ? (-e.h / e.deep) * e.target.travel : -e.h })
    if (part.w === 1) for (const [hand, midi, finger, deep] of part.track.keys[((Math.round(part.t * part.track.hz) % part.track.frames) + part.track.frames) % part.track.frames]) out.press.push({ name: 'key_' + midi, hand: SIDES[hand], finger, depth: deep / 1e4 })
    return out
  }
  const ready = () => H && !calm && goal && !moving

  return {
    /** What Hands.tsx draws, or null when no arm is to be seen. The same object until something moves. */
    get now() { return now },
    /** pov.json, once it is here. Hands.tsx calls this itself. */
    setHands(data) { H = data && createHands(data, TIPS); stale = true; now = H ? draw() : null },
    get place() { return place },
    /** 'desk': the STOLEY-01. 'keys': the keyboard. The arms come up there, or go over from the other one. null: they go. `cut`: at once. */
    show(where, cut = calm) {
      queue = []; over = []
      if (where && where !== place) {
        const from = goal || shown ? place : null; if (!from || cut || !H) { place = where; seat = seated(SEATS[place]); chair = null; moving = 0; shown = 0; for (const side of SIDES) hands[side] = fresh(side) } else {
          // one calm move of chair, body and both arms
          const old = seat, was = Object.fromEntries(SIDES.map((side) => [side, { s: base(hands[side], hands[side].path.now(time - hands[side].start).p), room: null }])), c0 = chair ? chair.now(time - chairAt) : still([old.at[0], old.at[1], old.turn]); for (const side of SIDES) was[side].room = inRoom(side)(was[side].s)
          place = where; const S = SEATS[place], next = seated(S); seat = next; let T = 0.9; for (const side of SIDES) T = Math.max(T, 2.65 * size(sub(inRoom(side)(home(side)), was[side].room))); seat = old
          chair = way(c0, [S.at[0], S.at[1], S.turn], T); chairAt = time; moving = T + 0.06
          for (const side of SIDES) { const h = hands[side], n = h.path.now(time - h.start); for (const f of Object.keys(h.fingers)) letGo(h, f); h.grip = h.left = null; h.shape = { from: h.home, start: time, T }; h.home = home(side); h.path = way(n, h.home.slice(0, 6), T, 0.035, LATE); h.start = time; h.away = false; h.free = Infinity }
        }
      }
      goal = where ? 1 : 0; if (cut) shown = goal; stale = true
    },
    /** At the keyboard: both hands lie an octave lower (-1), in the middle (0) or higher (1). `wide`: nobody plays, so they rest apart. */
    octave(n, wide = false) {
      if (n === octave && wide === open) return; octave = n; open = wide; if (place !== 'keys') return
      for (const side of SIDES) { const h = hands[side], x = home(side); h.shape = { from: h.home, start: time, T: 0.45 }; h.home = x; for (const [f, e] of Object.entries(h.fingers)) if (!held(e)) letGo(h, f); if (!Object.keys(h.fingers).length) { send(h, { x: x.slice(0, 6) }); h.away = false; h.free = Infinity } }
      stale = true
    },
    /** The pointer is over this control: the nearest hand goes there and waits above it. A list: over a chord. null: over nothing. */
    hover(target) {
      over = !target ? [] : Array.isArray(target) ? target : [target]; if (!ready()) return
      if (over.length === 1 && over[0].round) pinch(over[0], false); else if (over.length) waiting = assign(over, false).length > 0; else for (const h of Object.values(hands)) if (h.free === Infinity && !h.grip?.down && !Object.values(h.fingers).some(held)) h.free = time + PLAY.stay
    },
    /** Pressed, held until up(). Several at once are taken as a chord. */
    /** `by`: which finger, as ['left', 'f3'], where the visitor's own finger says so. Taken unless that finger is busy. */
    down(target, by) { if (!H || calm || !goal) return; queue = queue.filter((q) => q.target.name !== target.name); queue.push({ target, up: false, by }) },
    up(target) { for (const q of queue) if (q.target.name === target.name) q.up = true; for (const h of Object.values(hands)) for (const e of Object.values(h.fingers)) if (e.target.name === target.name && e.down) e.down = false },
    /** A knob stands at `angle`, degrees about its own axis: a hand takes it and goes round with it, and lets go when it has stood still for a while. False: no hand is there for it. */
    turn(target, angle) { if (!ready()) return false; const g = pinch(target, true); if (!g) return false; g.last = time; g.angle = angle; return true },
    /** Plays a piece from perform.mjs: `t` is where its sound is now, in seconds, and less than 0 while the hands come to their first keys. null: he lets go and rests. */
    perform(track, t = 0) { part.on = Boolean(track) && !calm && place === 'keys'; if (track) { part.track = track; part.t = Math.max(-0.09, t) } },
    /** Both fingers are on this knob. */
    holds(name) { return (gripAt(name)?.grip.shut ?? 0) >= 1 },
    /** Once for each frame. True while something still moves, so that a page that draws on demand knows when to stop. */
    advance(dt) {
      if (!H) return false      // show() may come before the arms are here; they come up once they are
      time += dt; step = dt; if (moving) { moving = Math.max(0, moving - dt); if (!moving && over.length) this.hover(over) }
      if (shown !== goal) { shown = goal > shown ? Math.min(goal, shown + dt / PLAY.enter) : Math.max(goal, shown - dt / PLAY.enter); stale = true }
      if (place !== 'keys') part.on = false, part.w = 0; else if (part.on || part.w) { part.w = within(part.w + (part.on ? step / 0.8 : -step / 0.7), 0, 1); stale = true }
      if (waiting && !queue.length && ready()) waiting = over.length > 0 && !over[0].round && assign(over, false).length > 0
      if (queue.length && ready()) {
        const q = queue; queue = []; if (chair) { chair = null; seat = seated(SEATS[place]) }
        // presses that wait for a hand still on its way and were let go meanwhile make room for newer ones
        for (const h of Object.values(hands)) for (const [f, e] of Object.entries(h.fingers)) if (e.phase === 'wait' && !e.down) { e.group.all = e.group.all.filter((o) => o !== e); letGo(h, f) }
        // a hand that is still holding something else plays it as soon as it is free, or not at all
        const own = q.filter(({ target, by }) => { const h = by && hands[by[0]], e = h?.fingers[by[1]]; if (!h || (e && held(e) && e.target.name !== target.name)) return false; loose(h); const g = engage(h, by[1], target, true, { all: [] }); g.group.all.push(g); h.free = Infinity; send(h); return true }), rest = q.filter((x) => !own.includes(x)); for (const x of own) if (x.up) this.up(x.target)
        const no = rest.length ? assign(rest.map((x) => x.target), true).map((t) => t.name) : []; for (const x of rest) if (no.includes(x.target.name)) { x.since ??= time; if (time - x.since < 0.4) queue.push(x) } else if (x.up) this.up(x.target)
      }
      for (const h of Object.values(hands)) {
        const g = h.grip; if (g && time - g.last > GRIP.hold) g.down = false
        const busy = Object.values(h.fingers), waits = busy.some((e) => over.some((t) => t.name === e.target.name)) || (g && (g.down || g.shut > 0 || over.some((t) => t.name === g.name))); if (h.free === Infinity && !moving && !waits && !busy.some(held)) h.free = time + PLAY.stay
        if (h.away && time >= h.free && !waits && !busy.some(held)) { for (const f of Object.keys(h.fingers)) letGo(h, f); loose(h); const back = h.home.slice(0, 6); if (place === 'desk') back[0] += clear(h, back, h.side === 'left' ? hands.right : hands.left); send(h, { x: back, calmly: 1.8 }); h.away = false; h.free = Infinity }
      }
      const busy = (!calm && place && shown > 0) || stale; if (busy) { now = draw(); stale = false } return Boolean(busy)
    },
  }
}

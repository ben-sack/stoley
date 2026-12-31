// Turns a score with fingering into both hands' movement and writes public/studio/hands/demo.json for the page.
//   node art/studio/seat/perform.mjs            --rest: writes the resting hands at the keyboard to rests.json instead
// He knows what comes next, and that is what makes it look played: the hand is over the next notes, already in their shape, before they are due; the arm drops into a chord and
// gives; a held key stays under its finger. First one whole pose for each moment something is struck, then the way between them, then every finger exactly on its keys.
import fs from 'fs'
import { fileURLToPath } from 'url'
import { execFile } from 'child_process'
import * as THREE from 'three'
import { data } from './arm.mjs'
import { createHands, seated, DIGITS } from './hand.mjs'
import { SEATS } from './rests.mjs'
import { PIECE } from './piece.mjs'
const { keyOf } = await import('./seat.mjs')
const json = (f) => JSON.parse(fs.readFileSync(new URL(f, import.meta.url))), H = createHands(data, json('tips.json')), rests = json('rests.json'), seat = seated(SEATS.keys), V = (a) => new THREE.Vector3(...a), UP = V([0, 1, 0])
export const HZ = 60, DEEP = 0.01
const hinge = (x) => Math.max(0, x), some = (x) => Math.min(1, Math.max(0, x)), jerk = (x) => { x = some(x); return x * x * x * (10 - 15 * x + 6 * x * x) }, soft = (x) => { x = some(x); return x * x * (3 - 2 * x) }

function solve(A, b) { const n = b.length, m = A.map((r, i) => [...r, b[i]]); for (let i = 0; i < n; i++) { let p = i; for (let r = i + 1; r < n; r++) if (Math.abs(m[r][i]) > Math.abs(m[p][i])) p = r; [m[i], m[p]] = [m[p], m[i]]; for (let r = i + 1; r < n; r++) { const k = m[r][i] / m[i][i]; if (k) for (let c = i; c <= n; c++) m[r][c] -= k * m[i][c] } } const x = Array(n); for (let i = n - 1; i >= 0; i--) { let s = m[i][n]; for (let c = i + 1; c < n; c++) s -= m[i][c] * x[c]; x[i] = s / m[i][i] } return x }
function least(f, x, size, rounds) {
  let r = f(x), c = r.reduce((a, v) => a + v * v, 0), damp = 1e-2
  for (let n = 0; n < rounds; n++) {
    const J = x.map((_, i) => { const h = size[i] * 1e-3, y = x.slice(); y[i] += h; return f(y).map((v, k) => (v - r[k]) / h) }), A = J.map((a) => J.map((b) => a.reduce((s, v, k) => s + v * b[k], 0))), g = J.map((a) => -a.reduce((s, v, k) => s + v * r[k], 0)); let won = false, gain = 0
    for (let t = 0; t < 6 && !won; t++) { const d = solve(A.map((a, i) => a.map((v, j) => (i === j ? v * (1 + damp) + 1e-9 : v))), g), y = x.map((v, i) => v + d[i]), q = f(y), e = q.reduce((a, v) => a + v * v, 0); if (e < c) { won = true; gain = c - e; x = y; r = q; c = e; damp = Math.max(1e-6, damp / 4) } else damp *= 5 }
    if (!won || gain < c * 1e-5) break
  }
  return { x, c }
}

// a pose in the few numbers a hand moves by: wrist 0-5; spread, knuckle and middle joint of index to little finger 6-17 (the outer joint follows the middle one); thumb 18-21
const SIZE = [0.01, 0.01, 0.01, 5, 5, 5, ...Array(16).fill(10)]
const full = (x) => { const s = Array(31).fill(0); for (let i = 0; i < 6; i++) s[i] = x[i]; for (let f = 0; f < 4; f++) { s[6 + f * 4] = x[6 + f * 3]; s[7 + f * 4] = x[7 + f * 3]; s[8 + f * 4] = x[8 + f * 3]; s[9 + f * 4] = 0.55 * x[8 + f * 3] } for (let i = 0; i < 3; i++) { s[22 + i] = x[18 + i]; s[25 + i] = x[21] * H.thumb[i]; s[28 + i] = 0.7 * x[21] * H.thumb[i] } return s }
const OWN = { f1: [18, 19, 20, 21], f2: [6, 7, 8], f3: [9, 10, 11], f4: [12, 13, 14], f5: [15, 16, 17] }
/** A pianist's hand that holds nothing: arched, fingers round, thumb beside the index finger. The model's own fingers stand apart; the spreads draw them together. */
const ROUND = [13, 16, 18, 1, 17, 21, -8, 16, 20, -13, 14, 16, -8, -14, 10, 8], LOOSE = [6, 11, 12, 5, 11, 12, 5, 11, 12, 7, 11, 12, 12, 12, 12, 14]

function play(side) {
  const step = 15 / PIECE.tempo, total = PIECE.bars * 16 * step, late = (n) => (n % 2 ? (2 * PIECE.swing / 100 - 1) * step : 0), out = side === 'left' ? -1 : 1
  let seed = side === 'left' ? 7 : 3; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647 - 0.5
  const notes = PIECE[side].map(([at, len, midi, finger, loud]) => { const k = keyOf(midi), n = at + len; return { at: at * step + late(at), step: at, off: n * step + late(n) - 0.03, rings: n * step + late(n), midi, f: 'f' + finger, loud, k } })
  // a chord is never struck by all fingers at once, and the top note speaks first
  const groups = [...new Set(notes.map((n) => n.step))].sort((a, b) => a - b).map((s) => notes.filter((n) => n.step === s)); for (const g of groups) if (g.length > 1) { const top = Math.max(...g.map((n) => n.midi)); for (const n of g) n.at += n.midi === top ? 0 : 0.004 + 0.011 * (rnd() + 0.5) }
  const M = groups.map((g) => ({ at: Math.min(...g.map((n) => n.at)), g, held: notes.filter((n) => n.at < g[0].at - 0.02 && n.off > g[0].at + 0.05), loud: Math.max(...g.map((n) => n.loud)) }))

  // ---- one pose for each moment: every playing finger on the bottom of its key
  const across = seat.wayToHand([0, 0, 1], side), along = seat.wayToHand([1, 0, 0], side)
  const spot = (k, deep, x = 0) => { const b = k.black, p = seat.toHand([k.position[0] + x, k.position[1], k.position[2]], side); p.y -= deep * (k.hinge - k.position[0] - x) / k.length; return p }
  /** Height of the keys' tops under a point of the hand. */
  const ivory = (p) => 0.7945 + 0.0112 * soft((roomX(p) - 1.292) / 0.008), e = seat.M.elements, roomX = (p) => e[0] * out * p.x + e[8] * p.z + e[12]
  const LANE = { f1: -0.018, f2: 0.01, f3: 0.013, f4: 0.01, f5: -0.005 }      // how far along the keys each finger likes to land
  const EYE = seat.toHand(SEATS.keys.eyes[0], side), SHOW = [0.015, 0.012]
  function pose(on, soon, from, rounds = 40) {
    const mid = on.reduce((a, o) => a + spot(o.k, 0).x, 0) / on.length, lean = on.reduce((a, o) => a + (+o.f[1] - 3), 0) / on.length
    const like = [mid - 0.021 * lean, 0.842, null, 0, 4, side === 'left' ? -6 : -4], calm = () => -55 * (like[0] - (side === 'left' ? 0.2 : 0.12))
    const f = (x) => {
      const s = full(x), T = H.touch(s, UP), r = []
      for (const o of on) { const d = T[o.f].clone().sub(spot(o.k, o.deep, LANE[o.f] + (o.k.black ? 0.004 : 0))); r.push(d.y / 0.0003, d.dot(across) / 0.0016, hinge(Math.abs(d.dot(across)) - (o.k.black ? 0.003 : 0.006)) / 0.0004, d.dot(along) / 0.007) }
      // what was just played and what comes next: those fingers wait over their own keys, so a line is played from one position
      for (const o of soon) { const d = T[o.f].clone().sub(spot(o.k, 0, LANE[o.f])); r.push(d.dot(across) / 0.005, d.dot(along) / 0.015) }
      r.push((x[0] - like[0]) / 0.03)
      // the others wait low over their keys
      for (const g of DIGITS) if (!on.some((o) => o.f === g)) { const h = T[g].y - ivory(T[g]); r.push((h - (g === 'f1' ? 0.007 : 0.011)) / 0.006, hinge(0.004 - h) / 0.0008) }
      // from his eyes the outer half of each long finger is seen, going on where the inner one points
      for (const g of ['f2', 'f3', 'f4']) { const [a, b, c] = H.chain(s, g), ray = c.clone().sub(EYE).normalize(), flat = (v) => v.addScaledVector(ray, -v.dot(ray)), way = flat(c.clone().sub(a)).normalize(); r.push(hinge(SHOW[0] - flat(c.clone().sub(b)).dot(way)) / 0.005, hinge(SHOW[1] - flat(T[g].clone().sub(c)).dot(way)) / 0.005) }
      // knuckles arch over the keys, the palm stays clear, the wrist neither hangs nor stands
      const K = H.chain(s, 'f3')[0]; r.push((K.y - 0.857) / 0.008, (x[1] - like[1]) / 0.006, (K.y - x[1] - 0.014) / 0.01); let low = 1; for (const p of H.under(s)) low = Math.min(low, p.y - 0.7945); r.push(hinge(0.008 - low) / 0.001)
      r.push((x[3] - Math.max(-15, Math.min(15, calm()))) / 6, (x[4] - like[4]) / 6, (x[5] - like[5]) / 4)
      for (let i = 0; i < 16; i++) r.push((x[6 + i] - ROUND[i]) / LOOSE[i])
      for (let i = 0; i < 4; i++) r.push(hinge(6 - x[8 + i * 3]) / 1.5, hinge(-8 - x[7 + i * 3]) / 2); for (let i = 0; i < 3; i++) r.push((x[7 + i * 3] - x[10 + i * 3]) / 16, (x[8 + i * 3] - x[11 + i * 3]) / 14)
      r.push(hinge(-12 - x[21]) / 2, hinge(x[21] - 45) / 2)
      if (from) for (const [i, w] of [[0, 0.02], [2, 0.012], [3, 7], [5, 5]]) r.push(0.6 * (x[i] - from[i]) / w)
      return r
    }
    const tips = rests.keys[side], starts = [[0, 4, 0, 0], [8, 4, 0, 0], [-8, 4, 0, 0], [0, 10, -8, -8], [4, 0, 8, 6], [0, 6, 4, -10]].map(([yaw, pitch, a, b]) => [mid, 0.842, tips[2] + (a > 0 ? 0.012 : 0), yaw, pitch, like[5], ...ROUND.map((v, i) => v + (i > 11 ? 0 : [0, a, b][i % 3]))])
    if (from) starts.push(from.map((v, i) => (i ? v : like[0]))); let best = null; for (const x0 of starts) { const got = least(f, x0, SIZE, rounds); if (!best || got.c < best.c) best = got } best.r = f(best.x); return best
  }
  // his hands as a visitor's lie on the letters A to G and H to ;: ten white keys, one for each finger
  // and, before anybody plays, apart as the shoulders are: each three white keys further out
  if (process.argv[2] === '--rest') { const five = side === 'left' ? [60, 62, 64, 65, 67] : [69, 71, 72, 74, 76]; return Object.entries({ '-1': five.map((m) => m - 12), '': five, '+1': five.map((m) => m + 12), '-open': side === 'left' ? [55, 57, 59, 60, 62] : [74, 76, 77, 79, 81] }).map(([name, on]) => [name, full(pose(on.map((m, i) => ({ f: 'f' + (side === 'left' ? 5 - i : i + 1), k: keyOf(m), deep: -0.002 })), [], null, 80).x).map((v, i) => +v.toFixed(i < 3 ? 5 : 2))]) }
  const near = (m) => { const out = []; for (const f of DIGITS) { if ([...m.g, ...m.held].some((o) => o.f === f)) continue; let best = null, d = 0.6; for (const o of notes) { const z = Math.abs(o.at - m.at); if (o.f === f && z < d) { d = z; best = o } } if (best) out.push(best) } return m.g.length > 1 ? [] : out }
  let last = null, sum = 0; for (const m of M) { const on = [...m.g, ...m.held].map((n) => ({ f: n.f, k: n.k, deep: DEEP })), got = pose(on, near(m), last); m.x = got.x; m.c = got.c; last = got.x; sum += got.c }
  // the loop closes: once more with what came before the first
  for (const m of M.slice(0, 4)) { const got = pose([...m.g, ...m.held].map((n) => ({ f: n.f, k: n.k, deep: DEEP })), near(m), last); m.x = got.x; m.c = got.c; last = got.x }

  // ---- the way between them
  const wrap = (t) => ((t % total) + total) % total, n = M.length, N = Math.round(total * HZ), knot = (i) => { const q = Math.floor(i / n), m = M[((i % n) + n) % n]; return { ...m, at: m.at + q * total, end: Math.max(...m.g.map((o) => o.off)) + q * total } }
  /** From one moment to the next: when it leaves, when it is there. */
  function leg(a, b) { const gap = b.at - a.at, far = Math.abs(a.x[0] - b.x[0]), ready = b.at - Math.min(0.075, 0.2 * gap), need = Math.min(0.8 * gap, 0.2 + 2.2 * far); return { gap, far, ready, go: Math.max(a.at + 0.09, Math.min(a.end - 0.02, ready - need)) } }
  // a hand that has to travel lets go first; the pedal keeps the sound
  for (let i = 0; i < n; i++) { const a = knot(i), l = leg(a, knot(i + 1)); if (l.far > 0.006) for (const o of a.g) o.off = Math.min(o.off, l.go + 0.025) }
  /** Where the hand is as a whole: it leaves when the last note lets go, or early under a legato line, and is there before the next is due. */
  function ground(t) {
    let i = -1; while (knot(i + 1).at <= t) i++; const a = knot(i), b = knot(i + 1), { gap, far, ready, go } = leg(a, b), k = jerk((t - go) / (ready - go)), x = a.x.map((v, j) => v + (b.x[j] - v) * k)
    // the arm: up before a chord, into it, a little deeper, and out
    const heavy = (m) => (m.g.length > 1 ? 1 : 0.45) * (0.5 + 0.7 * m.loud), up = Math.min(1, gap / 0.5), rise = (0.004 + 0.011 * up) * heavy(b), T = Math.min(0.17, 0.5 * gap), u = (b.at + 0.012 - t) / T, v = (t - a.at - 0.012) / 0.13
    const bump = (z) => (z <= 0 || z >= 1 ? 0 : 64 * (z * (1 - z)) ** 3), lift = u > 0 && u < 2 ? rise * bump(some(u / 2) ** 0.8) : 0, give = 0.0045 * heavy(a) * (v > 0 ? Math.min(1, v * 2.2) * Math.exp(-2.2 * Math.max(0, v - 0.45)) * soft(v * 2.2) : 0)
    const arc = 0.09 * far * bump(k); x[1] += lift + arc - give; x[4] += -330 * lift * 0.9 + 420 * give; x[2] += 0.25 * lift
    // fingers open a little as the hand comes up, and round again as it lands
    const open = lift / 0.015; for (let f = 0; f < 4; f++) { x[7 + f * 3] -= 6 * open; x[8 + f * 3] -= 3 * open }
    return { x, a, b, k }
  }
  const byFinger = Object.fromEntries(DIGITS.map((f) => [f, notes.filter((o) => o.f === f).sort((a, b) => a.at - b.at)]))
  const STRIKE = 0.07, LET = 0.1
  /** How this finger stands to its key at a moment: how far its tip should be over the key's rest height, and how strictly. */
  function touchOf(f, t) {
    let best = null
    for (const o of byFinger[f]) for (const q of [-total, 0, total]) {
      const on = o.at + q, off = o.off + q; if (t < on - 0.13 || t > off + 0.12) continue
      const next = byFinger[f].find((p) => p !== o && p.midi === o.midi && p.at > o.at && p.at - o.off < 0.12); let h, w
      if (t < on - STRIKE) { h = 0.006; w = 0.25 * soft((t - on + 0.13) / 0.06) } else if (t < on) { const z = (t - on + STRIKE) / STRIKE; h = 0.006 - (0.006 + DEEP) * z ** 1.7 * (1.7 - 0.7 * z); w = 0.25 + 0.75 * soft(z * 2.2) } else if (t < off) { h = -DEEP; w = 1 } else { const z = (t - off) / LET; h = -DEEP + (DEEP + 0.005) * soft(z); w = 1 - soft((z - 0.45) / 0.55) }
      if (!best || w > best.w) best = { o, h, w }
    }
    return best
  }
  const frames = []
  for (let i = 0; i < N; i++) {
    const t = i / HZ, g = ground(t), x = g.x, act = Object.fromEntries(DIGITS.map((f) => [f, touchOf(f, t)])), base = H.touch(full(x), UP), was = frames[i - 1]
    for (const f of DIGITS) {
      const a = act[f], own = OWN[f], from = own.map((j) => x[j]), tip = base[f]; let aim, w = [0.0011, 0.0011, 0.004], easy = 1
      if (a) { const p = spot(a.o.k, 0, 0); a.o.lane ??= {}; const z = LANE[f]; p.addScaledVector(along, z); const r = (a.o.k.hinge - a.o.k.position[0] - z) / a.o.k.length; aim = tip.clone().lerp(p.clone().setY(p.y + (a.h < 0 ? a.h * r : a.h)), a.w); w = [0.0002, 0.0011, 0.004] }
      // a finger beside one that strikes goes down with it a little, and none ever dips into the keys
      else { const q = DIGITS.indexOf(f), by = Math.max(...[q - 1, q + 1].filter((v) => v >= (f === 'f1' ? 9 : 1) && v < 5).map((v) => some(-(act[DIGITS[v]]?.h ?? 0) / DEEP)), 0); aim = tip.clone(); aim.y -= 0.0018 * by; aim.y = Math.max(aim.y, ivory(aim) + 0.0035); w = [0.0008, 0.002, 0.006]; if (aim.distanceTo(tip) < 1e-5) continue }
      const put = (v) => { const y = x.slice(); own.forEach((j, q) => { y[j] = v[q] }); return y }, thumb = f === 'f1'
      const got = least((v) => { const d = H.touch(full(put(v)), UP, [f])[f].sub(aim); return [d.y / w[0], d.dot(across) / w[1], d.dot(along) / w[2], ...v.map((q, j) => (q - from[j]) / (thumb ? 14 : j ? 12 : 9)), ...(thumb ? [hinge(-15 - v[3]) / 2] : [hinge(4 - v[2]) / 1.5, hinge(-20 - v[1]) / 3])] }, was ? own.map((j, q) => 0.5 * (was[j] + from[q])) : from, own.map(() => 10), 6)
      own.forEach((j, q) => { x[j] = got.x[q] })
    }
    frames.push(x)
  }
  // joints have mass: nothing changes its speed within one frame
  const soften = (F, r) => F.map((x, i) => x.map((_, j) => { let s = 0, w = 0; for (let k = -r; k <= r; k++) { const g = Math.exp(-(k * k) / (0.5 * r * r)); s += g * F[(i + k + N) % N][j]; w += g } return s / w }))
  const smooth = soften(frames, 3)
  // what the keys do is what the skin does to them
  const press = {}, miss = []; smooth.forEach((x, i) => { const t = i / HZ, T = H.touch(full(x), UP); for (const f of DIGITS) { const a = touchOf(f, t); if (!a || a.h > 0) continue; const tip = T[f], k = a.o.k, r = (k.hinge - roomX(tip)) / k.length, deep = Math.min(DEEP, Math.max(0, (k.position[1] - tip.y) / r)); if (t > a.o.at + 0.03 && t < a.o.off - 0.03) miss.push([Math.abs(k.position[1] - DEEP * r - tip.y), Math.abs(tip.clone().sub(spot(k, 0)).dot(across)), t, f]); if (deep > 2e-4) (press[i] ??= []).push([a.o.midi, +f[1], +(deep * 1e4).toFixed(0)]) } })
  const speed = smooth.map((x, i) => { const y = smooth[(i + 1) % N]; return Math.hypot(x[0] - y[0], x[1] - y[1], x[2] - y[2]) * HZ }), turn = Math.max(...smooth.flatMap((x, i) => x.slice(6).map((v, j) => Math.abs(v - smooth[(i + 1) % N][j + 6]) * HZ)))
  if (process.env.WHY) { const seen = {}; for (const [d, b, t, f] of miss) { const k = f + '@' + (t / step).toFixed(1); if (d > 0.0015 || b > 0.008) seen[k] = (d * 1000).toFixed(1) + '/' + (b * 1000).toFixed(0) } console.log(Object.entries(seen).map((x) => x.join(' ')).join(' | ')); console.log(M.map((m, i) => { const l = leg(knot(i), knot(i + 1)); return (m.at / step).toFixed(1) + ' far' + (l.far * 1000).toFixed(0) + ' go' + (l.go / step).toFixed(1) + ' off' + m.g.map((o) => (o.off / step).toFixed(1)).join(',') }).join(' ; ')) }
  const worst = (q) => miss.reduce((a, b) => (b[q] > a[q] ? b : a)), A = worst(0), B = worst(1)
  console.log(side, 'poses', n, 'cost each', (sum / n).toFixed(1), 'worst', M.map((m) => [m.c, m.g.map((o) => o.midi).join('+')]).sort((a, b) => b[0] - a[0]).slice(0, 3).map(([c, k]) => k + ':' + c.toFixed(0)).join(' '), '| held keys: skin off the key by at most', (A[0] * 1000).toFixed(2), 'mm (', A[3], A[2].toFixed(2), 's ), beside its middle', (B[1] * 1000).toFixed(1), 'mm (', B[3], B[2].toFixed(2), 's ) | fastest wrist', Math.max(...speed).toFixed(2), 'm/s, joint', turn.toFixed(0), 'deg/s | wrist', M[0].x.slice(0, 6).map((v) => v.toFixed(3)).join(' '), '| fingers', M[0].x.slice(6).map((v) => v.toFixed(0)).join(' '))
  return { frames: smooth.map((x) => full(x).map((v, j) => Math.round(v * (j < 3 ? 1e5 : 100)))), press, notes: notes.map((o) => [+o.at.toFixed(4), +(o.rings - o.at).toFixed(3), o.midi, +o.loud.toFixed(2)]) }
}
if (process.argv[2] === '--rest') { const f = new URL('rests.json', import.meta.url), R = json('rests.json'); for (const side of ['left', 'right']) play(side).forEach(([name, x]) => { (R['keys' + name] ??= { seat: 'keys' })[side] = x }); fs.writeFileSync(f, '{\n' + Object.entries(R).map(([k, v]) => ` ${JSON.stringify(k)}: ${JSON.stringify(v)}`).join(',\n') + '\n}\n'); console.log(R.keys) } else if (process.argv[2] === '--one') process.stdout.write('\n#' + JSON.stringify(play(process.argv[3]))); else {
  const got = await Promise.all(['left', 'right'].map((side) => new Promise((ok, no) => execFile(process.execPath, [fileURLToPath(import.meta.url), '--one', side], { maxBuffer: 1e9 }, (e, o) => { if (e) return no(e); const [log, x] = o.split('\n#'); console.log(log); ok(JSON.parse(x)) }))))
  const N = got[0].frames.length, keys = Array.from({ length: N }, (_, i) => [...(got[0].press[i] ?? []).map((p) => [0, ...p]), ...(got[1].press[i] ?? []).map((p) => [1, ...p])])
  // numbers change little from frame to frame: only the change is written
  const pack = (F) => F[0].map((_, j) => F.map((x, i) => x[j] - (i ? F[i - 1][j] : 0)))
  const file = new URL('../../../public/studio/hands/demo.json', import.meta.url); fs.writeFileSync(file, JSON.stringify({ tempo: PIECE.tempo, hz: HZ, frames: N, length: PIECE.bars * 240 / PIECE.tempo, notes: [...got[0].notes, ...got[1].notes].sort((a, b) => a[0] - b[0]), left: pack(got[0].frames), right: pack(got[1].frames), keys })); console.log(N, 'frames,', (fs.statSync(file).size / 1024).toFixed(0), 'kB')
}

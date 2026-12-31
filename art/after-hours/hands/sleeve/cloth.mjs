// The black long sleeve on one first-person arm: where every point of the cloth is for a pose of the arm. Pure: the same pose and objects give the
// same cloth, in any order of calls. Shared by the browser layer, by the script that sews the sleeve and by the checks. Runtime axes, metres.
// The cloth is a grid of rows round the arm. Each row has a place on the arm's middle line, and Blender's settled folds are kept as offsets from there,
// once for a raised arm (at the shelf) and once for a lowered one (at the deck). A left arm is computed mirrored, as a right one, with folds of its own.
const mul = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]]
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
const unit = (a) => { const n = Math.hypot(...a); return a.map((x) => x / n) }, turn = (q, v) => { const t = cross(q, v).map((x) => 2 * x), u = cross(q, t); return [0, 1, 2].map((i) => v[i] + q[3] * t[i] + u[i]) }
const spin = (axis, a) => [...axis.map((x) => x * Math.sin(a / 2)), Math.cos(a / 2)], between = (a, b) => unit([...cross(a, b), 1 + dot(a, b)]), conj = (q) => [-q[0], -q[1], -q[2], q[3]]
const slerp = (a, b, k) => { let c = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]; const s = c < 0 ? -1 : 1; c = Math.min(1, c * s); const o = Math.acos(c), d = Math.sin(o); const u = d < 1e-5 ? 1 - k : Math.sin((1 - k) * o) / d, v = (d < 1e-5 ? k : Math.sin(k * o) / d) * s; return unit(a.map((x, i) => x * u + b[i] * v)) }
export const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t) }
const near = (a) => Math.atan2(Math.sin(a), Math.cos(a))

/** The wrist turns inside a loose cuff: only this share of its turn reaches the cloth. */
const DRAG = 0.35
/** The elbow bends over this stretch of cloth, before and after the joint. */
const ELBOW = [0.065, 0.075]
/** How low the wrist hangs, as gravity along the forearm: at the first value the folds are those of the shelf, at the second those of the deck. */
const RAISED = 0.3, LOWERED = -0.3

/** What never changes: the arm at rest, from pov.json. */
export function sewing(data) {
  const X = unit(data.axis), E = unit(data.palm.map((v, i) => v - dot(data.palm, X) * X[i])), Z = cross(X, E), W = unit(data.upperAxis)
  // a row's own axes: x along the arm away from the hand, y out of the palm, z the third
  const m = [X, E, Z], t = X[0] + E[1] + Z[2], q = unit(t > 0 ? [E[2] - Z[1], Z[0] - X[2], X[1] - E[0], 1 + t] : (() => { const i = [X[0], E[1], Z[2]].indexOf(Math.max(X[0], E[1], Z[2])), j = (i + 1) % 3, k = (i + 2) % 3, o = [0, 0, 0, 0], M = (r, c) => m[c][r]; o[i] = 1 + M(i, i) - M(j, j) - M(k, k); o[j] = M(j, i) + M(i, j); o[k] = M(k, i) + M(i, k); o[3] = M(k, j) - M(j, k); return o })())
  return { X, L: data.forearm, fore: q, upper: mul(between(X, W), q) }
}
/** A pose from the change, as plain numbers of a right arm. */
export function plain(bones, side) {
  const m = side === 'left' ? -1 : 1, P = (v) => [v.x * m, v.y, v.z], Q = (q) => [q.x, q.y * m, q.z * m, q.w]
  return { wrist: P(bones.cuff.p), cuff: Q(bones.cuff.q), middle: P(bones.mid.p), elbow: P(bones.fore.p), fore: Q(bones.fore.q), upper: Q(bones.upper.q) }
}
/** The rows' places and directions for one pose. `s`: distance from the wrist along the arm. `hang`: where gravity pulls, round the arm, in the poses the folds were made in. */
export function frames(cut, pose, s, hang = null) {
  const { X, L } = cut, F = mul(pose.fore, cut.fore), U = mul(pose.upper, cut.upper), C1 = mul(pose.cuff, cut.fore), I = [1, 0, 0]
  const f = turn(F, I), c = turn(C1, I), u = turn(U, I), C0 = mul(between(f, c), F), rel = mul(conj(C0), C1), twist = near(2 * Math.atan2(rel[0], rel[3])) * DRAG
  const g = turn(conj(F), [0, -1, 0]), along = -g[0], round = Math.atan2(g[2], g[1]), low = ss(RAISED, LOWERED, g[0]), off = hang ? near(round - (hang[0] + near(hang[1] - hang[0]) * low)) : 0, roll = 0.7 * Math.tanh(0.8 * off / 0.7)
  const out = [], C = mul(C0, spin(I, twist)), hung = (d) => roll * (1 - ss(L, L + 0.15, d))
  for (const d of s) {
    const a = ss(0.02, L * 0.5, d), b = ss(L * 0.5, L * 0.92, d), e = ss(L - ELBOW[0], L + ELBOW[1], d), p = [0, 1, 2].map((i) => (1 - e) * ((1 - a) * (pose.wrist[i] + c[i] * d) + a * (1 - b) * (pose.middle[i] + f[i] * (d - L / 2)) + a * b * (pose.elbow[i] + f[i] * (d - L))) + e * (pose.elbow[i] + u[i] * (d - L)))
    out.push({ p, q: mul(slerp(slerp(C, F, ss(0.015, L * 0.9, d)), U, e), spin(I, hung(d))), hung: hung(d) })
  }
  return { rows: out, low, round, along, twist }
}

// ---- what the cloth must stay out of. Every one is convex: `nearest` gives its closest point to a given one.
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), RAD = Math.PI / 180, SPINDLE = [-0.655, 0.8463, -1.7], PIVOT = [-0.44, 0.8675, -1.785], LEAN = -8 * RAD
const placed = (q, p, near_) => { const back = conj(q); return (c) => { const o = near_(turn(back, c.map((v, i) => v - p[i]))); return turn(q, o).map((v, i) => v + p[i]) } }
const box = (a, b) => (c) => c.map((v, i) => clamp(v, a[i], b[i]))
const disc = (r, low, high) => (c) => { const d = Math.hypot(c[0], c[2]), k = d > r ? r / d : 1; return [c[0] * k, clamp(c[1], low, high), c[2] * k] }
const rod = (a, b, r) => { const e = b.map((v, i) => v - a[i]), l = dot(e, e); return (c) => { const t = clamp(dot(c.map((v, i) => v - a[i]), e) / l, 0, 1), m = a.map((v, i) => v + e[i] * t), d = c.map((v, i) => v - m[i]), n = Math.hypot(...d), k = n > r ? r / n : 1; return m.map((v, i) => v + d[i] * k) } }
const COVER = box([-0.1575, 0, -0.0024], [0.1575, 0.315, 0.0024]), RECORD = disc(0.1508, 0, 0.0021), I = [0, 0, 0, 1]
const DECK = { name: 'deck', nearest: box([-0.825, 0.72, -1.875], [-0.375, 0.8187, -1.525]) }, PLATTER = { name: 'platter', nearest: placed(I, SPINDLE, disc(0.1535, -0.0263, 0)) }
const LAMP = { name: 'lamp', nearest: placed(I, [-1.14, 0, -1.72], disc(0.14, 0.93, 1.125)) }, CONSOLE = { name: 'console', nearest: box([-1.38, 0.2, -2], [0.38, 0.72, -1.5]) }, LEDGE = { name: 'ledge', nearest: box([-1.42, 1.18, -2], [0.4, 1.212, -1.914]) }
/** The things around the hands at one moment of the change. `nodes` as from buildChange(); `ids`: the covers on the shelf, from left to right. */
export function things(nodes, ids) {
  const out = [DECK, PLATTER, LAMP, CONSOLE, LEDGE], a = nodes.arm ?? { x: 0, y: 0 }, q = mul(spin([0, 1, 0], a.y), spin([1, 0, 0], a.x)), at = (v) => turn(q, v).map((x, i) => x + PIVOT[i])
  out.push({ name: 'tonearm', nearest: rod(at([0, 0.001, -0.07]), at([0.01, -0.004, 0.19]), 0.009) }, { name: 'tonearm', nearest: rod(at([0.004, -0.011, 0.19]), at([-0.002, -0.011, 0.245]), 0.011) }, { name: 'tonearm', nearest: rod([-0.44, 0.816, -1.785], [-0.44, 0.88, -1.785], 0.024) })
  ids.forEach((id, i) => { const n = nodes['sleeve_' + id], x = n ?? { position: [-0.5 + (i - 2) * 0.345, 1.212, -1.937], rotation: spin([1, 0, 0], LEAN) }; out.push({ name: n && Math.abs(n.position[2] + 1.937) + Math.abs(n.position[1] - 1.212) > 1e-4 ? 'cover' : 'cover on the shelf', nearest: placed(x.rotation, x.position, COVER) }) })
  for (const [k, n] of Object.entries(nodes)) if (k.startsWith('record_') && n.visible) out.push({ name: 'record', nearest: placed(n.rotation, n.position.map((v, i) => v + SPINDLE[i]), RECORD) })
  if (!Object.keys(nodes).some((k) => k.startsWith('record_'))) out.push({ name: 'record', nearest: placed(I, SPINDLE, RECORD) })        // only the needle is set down: the record lies there
  return out
}
/** Mirrors a thing, for the left arm. */
const mirrored = (o) => ({ ...o, nearest: (c) => { const n = o.nearest([-c[0], c[1], c[2]]); return [-n[0], n[1], n[2]] } })

// ---- the cloth itself
/** Space kept to things, and how gently the cloth begins to give way before it gets there. */
const GAP = 0.004, SOFT = 0.004
/** Opens sleeve.bin: a line of JSON, then for each arm its two shapes as whole numbers. */
export function unpack(buffer) {
  const n = new DataView(buffer).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, n))), from = 4 + n, size = head.rows * head.around * 3, out = { ...head, sides: {} }
  head.shapes.forEach(({ side, name }, i) => { const a = new Int16Array(buffer, from + i * size * 2, size); (out.sides[side] ??= {})[name] = Float32Array.from(a, (v) => v * head.unit) })
  return out
}
/** Points, normals and texture places for one arm, and the triangles, which never change. `split`: the first triangle index past the elbow. */
export function weave(sleeve, side) {
  const { rows, around, v } = sleeve, w = around + 1, n = rows * w, uv = new Float32Array(n * 2), index = []; let split = 0
  for (let i = 0; i < rows; i++) for (let j = 0; j < w; j++) { uv[(i * w + j) * 2] = j / around; uv[(i * w + j) * 2 + 1] = v[i] }
  for (let i = 0; i + 1 < rows; i++) { if (sleeve.s[i] < sleeve.elbow) split = i * around * 6 + around * 6; for (let j = 0; j < around; j++) { const a = i * w + j, b = a + 1, c = a + w, d = c + 1; index.push(...(side === 'left' ? [a, c, b, b, c, d] : [a, b, c, b, d, c])) } }
  return { position: new Float32Array(n * 3), normal: new Float32Array(n * 3), shade: new Float32Array(n), uv, index, split }
}
/** A wrist's half widths, metres: across, towards the back of the hand and towards the palm, at the hem and 4 cm up. */
const WRIST = [[0.0332, 0.0258, 0.0282], [0.0322, 0.0292, 0.0294]]
/**
 * What a worn sleeve does and the settled shapes do not hold: the cuff lies down on the back of the wrist and hangs a little below it, and the cloth folds in the crook of the elbow, the
 * more the further the elbow bends. Gives a function that moves one point `o` of row `i`, in the row's own axes. Only for drape()'s `worn`.
 */
function wear(cut, sleeve, pose, f) {
  const { X, L } = cut, I = [1, 0, 0], F = mul(pose.fore, cut.fore), C = mul(pose.cuff, cut.fore), U = mul(pose.upper, cut.upper), fore = turn(F, I), up = turn(U, I), bend = Math.acos(Math.min(1, Math.max(-1, dot(fore, up)))), much = ss(0.35, 1.9, bend)
  return f.rows.map(({ q }, i) => {
    const s = sleeve.s[i], v = sleeve.v[i], back = conj(q), down = turn(back, [0, -1, 0]), dl = Math.hypot(down[1], down[2]) || 1, dy = down[1] / dl, dz = down[2] / dl, lies = v < -0.03 ? 0 : 1 - ss(0.012, 0.095, s), h = ss(0, 0.04, s)
    // the skin under it: an ellipse that turns with the wrist, not with the cloth
    const E = turn(back, turn(slerp(C, F, ss(0.02, L * 0.5, s)), [0, 1, 0])), el = Math.hypot(E[1], E[2]) || 1, ey = E[1] / el, ez = E[2] / el, [A, B, D] = WRIST[0].map((w, k) => w + (WRIST[1][k] - w) * h), thick = 0.0006 + 0.0026 * ss(-0.0045, 0.004, v)
    // the crook: folds run across the inside of the elbow and slant away round the arm; `e` is how close the row is to it, less far down the forearm than up the arm
    const fold = v > 0.075, d = s - L, e = Math.exp(-((d / (d < 0 ? 0.085 : 0.075)) ** 2)) * much, inside = turn(back, d < 0 ? [0, 1, 2].map((k) => up[k] - fore[k] * dot(up, fore)) : [0, 1, 2].map((k) => -fore[k] + up[k] * dot(up, fore))), il = Math.hypot(inside[1], inside[2]) || 1, iy = inside[1] / il, iz = inside[2] / il, long = ss(0.075, 0.12, s) * (1 - ss(L - 0.03, L + 0.02, s)) * (0.35 + 0.65 * much)
    return (o) => {
      let [x, y, z] = o; const r = Math.hypot(y, z) || 1e-6
      if (fold) {
        const c = (y * iy + z * iz) / r, t = (z * iy - y * iz) / r, turnAt = Math.atan2(t, c), near_ = ss(-0.35, 0.9, c), w = d * 190 + 1.5 * Math.abs(turnAt) + 0.5 * Math.sin(turnAt * 2 + 0.7), ridge = 1.9 * Math.pow(Math.abs(Math.sin(w / 2)), 0.75) - 1.15 + 0.2 * Math.sin(2.3 * w + t)
        // pressed together inside, drawn tight outside; then long shallow folds that wind from the crook down to the cuff
        const push = e * near_ * (0.0092 * ridge - 0.002) - e * 0.003 * ss(0.2, 1, -c) + long * 0.0028 * (Math.sin(2 * turnAt + s * 34 + 0.8) + 0.6 * Math.sin(3 * turnAt - s * 21 + 2.4)) * (0.6 + 0.4 * near_)
        y += (y / r) * push; z += (z / r) * push; x -= e * near_ * 0.0035 * Math.cos(w)
      }
      if (lies > 0) {
        y += dy * 0.0074 * lies; z += dz * 0.0074 * lies
        const a = y * ey + z * ez, b = z * ey - y * ez, l = Math.hypot(a, b) || 1e-6, skin = 1 / Math.hypot(a / l / (a > 0 ? D : B), b / l / A) + thick, over = skin - l, keep = lies * ((over + Math.sqrt(over * over + 4e-7)) / 2 - 0.4 * Math.max(0, -over - 0.006))       // never into the arm, and not far below it
        y += (y / l) * keep; z += (z / l) * keep
      }
      o[0] = x; o[1] = y; o[2] = z
    }
  })
}
/** Lays the cloth on the arm: fills `position` and `normal` of what weave() gave. The folds hang from the arm, so they travel round it when it turns; the cotton itself does not.
 *  So the texture places move against the folds, and print, ribs and knit stay where they are on the arm. `worn`: see wear(). */
export function drape(cut, sleeve, side, bones, objects, out, worn = false) {
  const { rows, around } = sleeve, w = around + 1, m = side === 'left' ? -1 : 1, { raised, lowered } = sleeve.sides[side], pose = plain(bones, side), f = frames(cut, pose, sleeve.s, sleeve.hang[side]), P = out.position, N = out.normal, S = out.shade, U = out.uv, k = f.low, near_ = m < 0 ? objects.map(mirrored) : objects, moved = worn ? wear(cut, sleeve, pose, f) : null, own = [0, 0, 0]
  for (let i = 0; i < rows; i++) {
    for (let j = 0; j < w; j++) U[(i * w + j) * 2] = j / around + f.rows[i].hung / (2 * Math.PI)
    const { p, q } = f.rows[i], [x, y, z, u] = q, A = [1 - 2 * (y * y + z * z), 2 * (x * y - z * u), 2 * (x * z + y * u), 2 * (x * y + z * u), 1 - 2 * (x * x + z * z), 2 * (y * z - x * u), 2 * (x * z - y * u), 2 * (y * z + x * u), 1 - 2 * (x * x + y * y)], walls = []
    for (const o of near_) { const c = o.nearest(p), d = p.map((v, e) => v - c[e]), l = Math.hypot(...d); if (l < 0.115 && l > 1e-4) walls.push({ o, l, c, n: d.map((v) => v / l) }) }
    for (let j = 0; j < around; j++) {
      const e = (i * around + j) * 3, t = (i * w + j) * 3; let a = raised[e] + (lowered[e] - raised[e]) * k, b = raised[e + 1] + (lowered[e + 1] - raised[e + 1]) * k, c = raised[e + 2] + (lowered[e + 2] - raised[e + 2]) * k
      if (moved) { own[0] = a; own[1] = b; own[2] = c; moved[i](own); [a, b, c] = own }
      const v = [p[0] + A[0] * a + A[1] * b + A[2] * c, p[1] + A[3] * a + A[4] * b + A[5] * c, p[2] + A[6] * a + A[7] * b + A[8] * c]
      for (const { o, l, c: at, n } of walls) {
        const d = (v[0] - at[0]) * n[0] + (v[1] - at[1]) * n[1] + (v[2] - at[2]) * n[2], gap = Math.min(GAP, l * 0.5), h = gap - d; if (h < -0.02) continue
        // only where the thing really is: the way from the arm to this point must meet it
        const r = clamp((l - gap) / Math.max(l - d, 1e-5), 0, 1), meet = [p[0] + (v[0] - p[0]) * r, p[1] + (v[1] - p[1]) * r, p[2] + (v[2] - p[2]) * r], s = o.nearest(meet), far = Math.hypot(meet[0] - s[0], meet[1] - s[1], meet[2] - s[2]), push = (h + Math.sqrt(h * h + SOFT * SOFT)) / 2 * ss(-0.02, -0.01, h) * (1 - ss(gap + 0.006, gap + 0.035, far))
        v[0] += n[0] * push; v[1] += n[1] * push; v[2] += n[2] * push
      }
      P[t] = v[0]; P[t + 1] = v[1]; P[t + 2] = v[2]
    }
    for (let c = 0; c < 3; c++) P[(i * w + around) * 3 + c] = P[i * w * 3 + c]
  }
  for (let i = 0; i < rows; i++) for (let j = 0; j < w; j++) {
    const r = (a, b) => (a * w + b) * 3, l = r(i, (j + around - 1) % around), g = r(i, (j + 1) % around), d = r(Math.max(0, i - 1), j), u = r(Math.min(rows - 1, i + 1), j), o = r(i, j)
    const ax = P[g] - P[l], ay = P[g + 1] - P[l + 1], az = P[g + 2] - P[l + 2], bx = P[u] - P[d], by = P[u + 1] - P[d + 1], bz = P[u + 2] - P[d + 2], nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx, s = 1 / (Math.hypot(nx, ny, nz) || 1)
    // a valley between folds gets less light from the room, a ridge a little more, and the inside of the cuff hardly any
    const e = [0, 1, 2].map((c) => (P[l + c] + P[g + c] + P[d + c] + P[u + c]) / 4 - P[o + c]), deep = (e[0] * nx + e[1] * ny + e[2] * nz) * s, edge = sleeve.v[i]
    S[i * w + j] = clamp(1 - deep * 650, 0.4, 1.4) * (edge < -0.002 ? 1 - 0.85 * ss(0, 0.03, -edge) : 1)
    N[o] = nx * s * m; N[o + 1] = ny * s; N[o + 2] = nz * s
  }
  if (m < 0) for (let i = 0; i < P.length; i += 3) P[i] = -P[i]
  return out
}

/** The knit of the cotton, made here rather than downloaded: rows of fine stitches, a little uneven. Normal in the first three parts, `size` x `size`, repeats. */
export function knit(size = 256) {
  const h = new Float32Array(size * size), T = 2 * Math.PI, out = new Uint8Array(size * size * 4)
  const wave = (x, y) => Math.sin(T * (x * 2 + y * 3) + 1.3) * 0.5 + Math.sin(T * (x * 5 - y * 2) + 0.4) * 0.3 + Math.sin(T * (y * 7 + x) + 2.2) * 0.3 + Math.sin(T * (x * 11 + y * 13)) * 0.2
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) { const a = x / size, b = y / size, n = wave(a, b), c = a * 22 + 0.06 * n, f = Math.abs(c - Math.floor(c) - 0.5) * 2, st = Math.sin(T * (b * 28 + f * 0.55 + 0.05 * n)); h[y * size + x] = (1 - f * f) * 0.7 + st * 0.3 * (1 - f * 0.5) + n * 0.12 }
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) { const at = (i, j) => h[((j + size) % size) * size + (i + size) % size], dx = (at(x - 1, y) - at(x + 1, y)) * 1.1, dy = (at(x, y - 1) - at(x, y + 1)) * 1.1, n = 1 / Math.hypot(dx, dy, 1); out.set([dx * n, dy * n, n].map((v) => Math.round(v * 127.5 + 127.5)), (y * size + x) * 4); out[(y * size + x) * 4 + 3] = 255 }
  return out
}

/** The print: one fire round the outside of the forearm. Our own drawing: each stroke is a row of circles, x round the arm towards its top, y up the arm from the cuff, and a radius,
 *  in millimetres. The eyes see it from about x = 40 on at the shelf, from 12 with a record over the deck and from -20 at the tonearm. It grows from a foot at the cuff's seam: the first stroke
 *  and the last two stay out of sight, the second comes over the edge at a slant and the third parts from it just inside x = 40, so that the notch between them shows. On top they run
 *  along the arm and away from each other: a stroke straight across it looks like a stripe. A phone's picture ends at x = 47 at y = 40 and x = 80 at y = 80. */
const FLAMES = [
[[-18, 0, 0.3], [-19, 9, 3.6], [-27, 23, 9.6], [-37, 40, 12.6], [-45, 58, 12.4], [-49, 77, 11.4], [-45, 96, 10.4], [-38, 114, 9.4], [-39, 132, 8], [-47, 150, 6.6], [-51, 167, 4.9], [-47, 184, 2.9], [-48, 198, 1.1], [-53, 208, 0.3]],
  [[-18, 11, 4.6], [-6, 11, 5.4], [7, 14.5, 6.2], [20, 21, 7.2], [31, 30, 8.2], [38, 44, 8.6], [40, 60, 8.6], [45, 77, 8.2], [55, 92, 7.4], [62, 107, 6], [61, 121, 4.3], [65, 133, 2.4], [74, 140, 1.1], [84, 140, 0.3]],
  [[24, 22, 6.8], [41, 28, 6.8], [57, 35.5, 7.2], [68, 46.5, 6.8], [74, 59, 5.5], [82, 70, 3.7], [93, 76, 1.9], [104, 75, 0.3]],
  [[-43, 50, 12], [-30, 63, 9.8], [-15, 77, 8.6], [-7, 93, 6.9], [-10, 109, 4.8], [-5, 123, 2.4], [5, 128, 0.3]],
  [[-46, 66, 11], [-63, 80, 8.8], [-74, 96, 7.2], [-75, 112, 5.4], [-72, 126, 3.5], [-77, 138, 1.7], [-86, 142, 0.3]],
]
/** The piece of cloth that the print covers, in metres: half its width, its height, how far a full step of the picture is, and the picture's size in points. */
export const PRINT = { half: 0.12, height: 0.22, reach: 0.008, w: 304, h: 280 }
/** The flames as a distance field, made here rather than downloaded: 128 is the edge, more is inside. One byte each, `w` x `h`, the first row at the cuff. */
export function flames(w = PRINT.w, h = PRINT.h) {
  const out = new Uint8Array(w * h), K = 11, FAR = 24, line = (p) => { const o = []; for (let i = 0; i + 1 < p.length; i++) { const [a, b, c, d] = [p[Math.max(0, i - 1)], p[i], p[i + 1], p[Math.min(p.length - 1, i + 2)]]; for (let k = 0; k < 8; k++) { const t = k / 8; o.push(b.map((v, e) => v + 0.5 * t * (c[e] - a[e] + t * (2 * a[e] - 5 * v + 4 * c[e] - d[e] + t * (3 * (v - c[e]) + d[e] - a[e]))))) } } o.push(p.at(-1)); return o }
  // each stroke as short pieces: start, way, one over its squared length, radius and how that changes
  const strokes = FLAMES.map(line).map((s) => s.slice(1).map((q, i) => { const p = s[i], ex = q[0] - p[0], ey = q[1] - p[1]; return [p[0], p[1], ex, ey, 1 / (ex * ex + ey * ey), p[2], q[2] - p[2]] }))
  for (let j = 0; j < h; j++) {
    const y = (j + 0.5) / h * PRINT.height * 1000, close = strokes.map((s) => s.filter((p) => Math.min(p[1], p[1] + p[3]) - p[5] < y + FAR && Math.max(p[1], p[1] + p[3]) + p[5] > y - FAR)).filter((s) => s.length)
    for (let i = 0; i < w; i++) {
      const x = ((i + 0.5) / w * 2 - 1) * PRINT.half * 1000; let d = FAR
      for (const s of close) {
        let best = FAR; for (const p of s) { const dx = x - p[0], dy = y - p[1], t = clamp((dx * p[2] + dy * p[3]) * p[4], 0, 1), ax = dx - p[2] * t, ay = dy - p[3] * t, e = Math.sqrt(ax * ax + ay * ay) - p[5] - p[6] * t; if (e < best) best = e }
        const m = Math.max(K - Math.abs(d - best), 0) / K; d = Math.min(d, best) - m * m * K / 4      // where two part, the notch is round
      }
      out[j * w + i] = clamp(Math.round(128 - d / (PRINT.reach * 1000) * 127), 0, 255)
    }
  }
  return out
}

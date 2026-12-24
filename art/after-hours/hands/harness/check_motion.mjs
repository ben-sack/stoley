// Frame by frame, on the skinned vertices the browser really draws: grip slip, what the hand passes through, wrist angles, speed.
// node check_motion.mjs <port> <out.json> [frames per second]        Run from the harness folder.
import fs from 'fs'
import { open } from './browser.mjs'
const [port, out, fps = 60] = process.argv.slice(2)
const s = await open({ base: `http://localhost:${port}`, w: 640, h: 400 }), T = await s.start(), rows = []

// Runs in the page. Depths are in millimetres, with the bone that goes deepest.
function measure() {
  const { rig, state, THREE } = window.__hand, p = state.pose, goal = window.__afterHoursTimeline.get().goal
  rig.root.updateMatrixWorld(true)
  let top = rig.root; while (top.parent) top = top.parent
  const node = (n) => top.getObjectByName(n), local = (o) => new THREE.Matrix4().copy(o.matrixWorld).invert()
  const v = new THREE.Vector3(), q = new THREE.Vector3(), camera = new THREE.Vector3(-0.36, 1.13, -1.16)
  const rec = local(node('record_' + goal)), jacket = local(node('sleeve_' + goal)), res = {}, gap = {}
  const box = (v, a, b) => Math.min(v.x - a[0], b[0] - v.x, v.y - a[1], b[1] - v.y, v.z - a[2], b[2] - v.z)
  const worst = (k, d, at) => { if (d > (res[k]?.mm ?? 0) / 1000 + 1e-9) res[k] = { mm: +(d * 1000).toFixed(1), at } }
  for (const m of rig.meshes) {
    const kind = m.material.name === 'hand_skin' ? 'skin' : 'sleeve', { position, skinIndex } = m.geometry.attributes
    m.skeleton.update()
    for (let i = 0; i < position.count; i++) {
      m.getVertexPosition(i, v); m.localToWorld(v)
      const bone = m.skeleton.bones[skinIndex.getX(i)].name
      q.copy(v).applyMatrix4(rec); worst(kind + ' in record', Math.min(0.1508 - Math.hypot(q.x, q.z), q.y, 0.0021 - q.y), bone)
      // the thumb belongs above the record and the fingers below it: how far does each come out on the wrong side?
      const deep = bone.startsWith('finger1') ? 0.0021 - q.y : bone.startsWith('finger') ? q.y : 0
      if (deep < 0.03) worst(kind + ' through record', Math.min(0.1508 - Math.hypot(q.x, q.z), deep), bone)
      if (kind === 'skin' && Math.hypot(q.x, q.z) < 0.1508 && /^finger\d/.test(bone)) { const f = bone[6], d = (f === '1' ? q.y - 0.0021 : -q.y) * 1000; if (d < (gap[f] ?? 99)) gap[f] = +d.toFixed(2) }
      worst(kind + ' in platter', Math.min(0.1535 - Math.hypot(v.x + 0.655, v.z + 1.7), v.y - 0.80, 0.8445 - v.y), bone)
      worst(kind + ' in plinth', box(v, [-0.835, 0.72, -1.885], [-0.365, 0.8175, -1.515]), bone)
      worst(kind + ' in console', box(v, [-1.38, 0.2, -2], [0.38, 0.72, -1.5]), bone)
      q.copy(v).applyMatrix4(jacket); worst(kind + ' in jacket', box(q, [-0.1575, 0, -0.0024], [0.1575, 0.315, 0.0024]), bone)
      res.camera = Math.min(res.camera ?? 9, +v.distanceTo(camera).toFixed(3))
    }
  }
  const tip = {}        // last joint of each finger in the record's own space: it must not move while the record is held
  for (const f of [1, 2, 3, 4, 5]) tip[f] = rig.bones[`finger${f}-3`].getWorldPosition(v).applyMatrix4(rec).toArray().map((x) => +(x * 1000).toFixed(2))
  const { flex, side, twist } = p.wrist
  return { open: +p.open.toFixed(3), flex: Math.round(flex), side: Math.round(side), twist: Math.round(twist), wrist: p.bones.hand.p.toArray().map((x) => +x.toFixed(4)), elbow: p.elbow.toArray().map((x) => +x.toFixed(4)), turn: Object.fromEntries(['hand', 'cuff', 'fore', 'upper', 'finger3-2'].map((n) => [n, p.bones[n].q.toArray()])), tip, gap, ...res }
}

for (let t = T.start; t <= T.end + 1e-6; t += 1 / fps) { await s.seek(t); rows.push({ t: +t.toFixed(4), ...(await s.page.evaluate(measure)) }) }
await s.browser.close()
fs.writeFileSync(out, JSON.stringify({ T, fps: +fps, rows }))
console.log(T, 'console:', [...new Set(s.log)])
const held = rows.filter((r) => r.t >= T.grab && r.t <= T.drop)
const slip = Math.max(...[1, 2, 3, 4, 5].flatMap((f) => held.map((r) => Math.hypot(...r.tip[f].map((x, i) => x - held[0].tip[f][i])))))
console.log('slip while held, mm', slip.toFixed(3))
// per frame at this rate: how far each part moves and turns, and how much that changes from one frame to the next (a pop shows as a spike)
const angle = (a, b) => 2 * Math.acos(Math.min(1, Math.abs(a.reduce((n, x, i) => n + x * b[i], 0)))) * 180 / Math.PI
const series = { 'wrist mm': (a, b) => Math.hypot(...a.wrist.map((x, k) => x - b.wrist[k])) * 1000, 'elbow mm': (a, b) => Math.hypot(...a.elbow.map((x, k) => x - b.elbow[k])) * 1000 }
for (const n of Object.keys(rows[0].turn)) series[n + ' degrees'] = (a, b) => angle(a.turn[n], b.turn[n])
for (const [n, f] of Object.entries(series)) {
  const d = rows.slice(1).map((r, i) => f(r, rows[i])), dd = d.slice(1).map((x, i) => Math.abs(x - d[i])), top = (a) => a.indexOf(Math.max(...a))
  console.log(n.padEnd(18), 'per frame, most', Math.max(...d).toFixed(1), 'at', rows[top(d) + 1].t.toFixed(2), '| change between frames, most', Math.max(...dd).toFixed(2), 'at', rows[top(dd) + 1].t.toFixed(2))
}
console.log('gap to the record while held, mm (1 is the thumb, minus is overlap)', held[5].gap)
const most = {}
for (const r of rows) for (const [k, x] of Object.entries(r)) if (/ in | through /.test(k) && x.mm > (most[k]?.mm ?? 0)) most[k] = { ...x, t: r.t }
console.log('deepest overlaps', most)
const span = (k, a) => `${Math.min(...a.map((r) => r[k]))} to ${Math.max(...a.map((r) => r[k]))}`
for (const [n, a] of [['held', held], ['whole movement', rows]]) console.log(`wrist, ${n}: bend ${span('flex', a)}, sideways ${span('side', a)}, forearm twist ${span('twist', a)}`)

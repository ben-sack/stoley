// How well thumb and index finger hold each knob, from the arm's real skin and the knob's real shape: node art/studio/seat/knobs.mjs
// For either finger: `gap` mm between its skin and the knob's side (less than 0: inside it), at which height under the knob's top, and how far the two stand from facing each other. `over`: mm of a finger's end that lies over the knob's top.
import * as THREE from 'three'
import { data, points, owner } from './arm.mjs'
import { box, names, outline } from './box.mjs'
const { createSeat, targetOf } = await import('./seat.mjs')
{
  const ends = { f1: [], f2: [], rest: [] }; owner.forEach((o, i) => { (/^f1[23]$/.test(o) ? ends.f1 : /^f2[23]$/.test(o) ? ends.f2 : /^f[1-5]/.test(o) ? ends.rest : []).push(i) })
  let bad = 0
  for (const name of names) {
    const node = box.getObjectByName(name), t = targetOf(node), R = outline(node), up = new THREE.Vector3(...t.up), top = new THREE.Vector3(...t.position), x = new THREE.Vector3(up.y, -up.x, 0), z = new THREE.Vector3(0, 0, 1)
    console.log('\n' + name, 'radius by mm under the top', [0, 1, 2, 4, 6, 8, 10, 12, 14].map((h) => h + ':' + ((R[h * 2] ?? 0) * 1000).toFixed(1)).join(' '))
    const seat = createSeat(); seat.setHands(data); seat.show('desk', true); seat.advance(0); const run = (s) => { for (let i = 0; i < s * 120; i++) seat.advance(1 / 120) }
    run(0.5); let angle = 0
    for (const to of [0, 15, 30, 0, -15, -30]) {
      while (Math.abs(to - angle) > 0.1) { angle += Math.sign(to - angle); seat.turn(t, angle); seat.advance(1 / 60) } seat.turn(t, angle); run(0.55)
      const side = t.position[2] > -0.05 ? 'right' : 'left', P = points(seat.now[side], side).arm, see = (list) => {
        let gap = 9, h = 0, way = 0, over = 0
        for (const i of list) { const p = new THREE.Vector3(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]).sub(top), d = -p.dot(up) * 1000, a = p.dot(x), b = p.dot(z), r = Math.hypot(a, b); if (d < 0) { if (r < R[2] && d > -12) over++; continue } const wide = R[Math.round(d * 2)]; if (!wide) continue; const g = (r - wide) * 1000; if (g < gap) { gap = g; h = d; way = Math.atan2(b, a) * 57.3 } }
        return { gap, h, way, over }
      }, A = see(ends.f1), B = see(ends.f2), C = see(ends.rest), face = Math.abs(((A.way - B.way + 540) % 360) - 180), ok = Math.abs(A.gap) < 0.8 && Math.abs(B.gap) < 0.8 && face > 145; if (!ok) bad++
      console.log(String(to).padStart(4), ok ? 'ok ' : 'BAD', ['thumb', A, 'index', B].map((q) => typeof q === 'string' ? q : `gap ${q.gap.toFixed(1)} at ${q.h.toFixed(1)} way ${q.way.toFixed(0)} over ${q.over}`).join('  '), 'facing', face.toFixed(0), 'others', C.gap.toFixed(1), 'wrist', seat.now[side].bones.hand.p.toArray().map((v) => v.toFixed(3)).join(' '))
    }
  }
  console.log('\n' + bad, 'of', names.length * 6, 'do not hold')
}

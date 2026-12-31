// Writes tip.json: the skin points at the end of the index finger that can touch something first, in the arm model's own frame. node art/studio/seat/tip.mjs
import fs from 'fs'
import { data, rest, owner } from './arm.mjs'
const P = [], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], pick = new Set(); owner.forEach((o, i) => { if (o === 'f23') P.push(Array.from(rest.right.slice(i * 3, i * 3 + 3))) })
// every way the finger may point at a control: from straight ahead to straight down, and 40 degrees to each side
for (let a = -10; a <= 110; a += 6) for (let b = -40; b <= 40; b += 8) { const c = Math.cos(a / 57.2958), s = Math.sin(a / 57.2958), k = Math.tan(b / 57.2958), d = [0, 1, 2].map((i) => data.fwd[i] * c + data.palm[i] * s + data.side[i] * k); let best = 0; P.forEach((p, i) => { if (dot(p, d) > dot(P[best], d)) best = i }); pick.add(best) }
fs.writeFileSync(new URL('tip.json', import.meta.url), JSON.stringify([...pick].map((i) => P[i].map((x) => +x.toFixed(5)))) + '\n'); console.log(pick.size, 'of', P.length, 'points')

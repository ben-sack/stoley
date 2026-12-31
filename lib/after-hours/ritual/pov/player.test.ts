import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import * as builders from '@/art/after-hours/hands/pov/change.mjs'
import { ITEMS } from '../../content'
import { TONEARM } from '../../scene-manifest'
import type { NodeState } from '../../timeline'
import { disc, jacket, sleeved } from '../paths'
import { rest } from '../timeline'
import { ChangePlayer, PACE } from './player'
import { POV_SOUNDS } from './sounds'

const HOME = { x: 0, y: 0 }, DT = 1 / 60, ids = ITEMS.map((i) => i.id)
const near = (a: NodeState, b: NodeState, what: string, by = 1e-4) => {
  assert.ok(Math.max(...a.position!.map((v, i) => Math.abs(v - b.position![i]))) < by, `${what}: ${a.position} is not ${b.position}`)
  assert.ok(1 - Math.abs(a.rotation!.reduce((s, v, i) => s + v * b.rotation![i], 0)) < by, `${what}: turned`); assert.equal(a.visible ?? true, b.visible ?? true, `${what}: visible`)
}
/** What the room shows, as RecordRitual puts it together: the ritual's resting state with the change on top. */
const shown = (p: ChangePlayer, goal: string) => ({ ...rest(goal).nodes, ...p.nodes(0) })
function setup(pace = PACE) { const cues: string[] = [], p = new ChangePlayer(builders, pace); p.onCue = (c) => cues.push(c.id); return { p, cues } }
const run = (p: ChangePlayer, seconds: number, each?: () => void) => { for (let t = 0; t < seconds - 1e-9; t += DT) { p.advance(DT); each?.() } }
const tick = () => new Promise((f) => setImmediate(f))

test('every change starts and ends exactly in the resting states, and takes the approved time', () => {
  for (const from of ids) for (const to of ids) {
    if (from === to) continue
    const { p } = setup(); p.start(to, { from, yaw: 0, arm: HOME }); const a = shown(p, to), b = rest(from).nodes
    for (const n of [disc(from), ...(sleeved(to) ? [jacket(to)] : [])]) near(a[n], b[n], `${from} -> ${to}, start, ${n}`)
    p.seek(p.duration); const z = shown(p, to), y = rest(to).nodes
    for (const n of [disc(to), ...(sleeved(to) ? [jacket(to)] : []), ...(sleeved(from) ? [jacket(from)] : [])]) near(z[n], y[n], `${from} -> ${to}, end, ${n}`); assert.equal(z[disc(from)].visible, false)
    p.resume(); p.advance(DT); assert.equal(p.active, false); assert.equal(p.nodes(0), null); assert.equal(p.eyes, null)
  }
  const whole = builders.buildChange({ from: { id: 'annie', slotX: -0.845 }, to: { id: 'yesu', slotX: 0.19 } }).duration, { p } = setup(); p.start('yesu', { from: 'annie', yaw: 0, arm: HOME })
  const both = p.duration + builders.buildNeedle().duration; assert.ok(Math.abs(whole - 12) < 0.1 && Math.abs(both - whole) < 0.1, `${whole} s in one, ${both} s with the needle on Play`)
})
test('skip at any moment, or leaving, shows the resting state and never a record in the air', () => {
  for (let t = 0.05; t < 13; t += 0.37) { const { p, cues } = setup(); p.start('annie', { from: 'yesu', yaw: 1, arm: { x: 0, y: -0.7 } }); run(p, t); cues.length = 0; p.skip(); assert.equal(p.active, false); assert.equal(p.arm, null); assert.deepEqual(shown(p, 'annie'), rest('annie').nodes); run(p, 1); assert.deepEqual(cues, []) }
})
test('another record before anything was touched: the first one stays, and only the new one is fetched', () => {
  const { p } = setup(); p.start('annie', { from: 'yesu', yaw: 0.4, arm: { x: 0, y: -0.7 } }); run(p, 1.0); const y = p.arm!.y; p.start('push-that', { from: 'annie', yaw: 0, arm: p.arm! })
  const n = p.nodes(0)!; assert.ok(disc('yesu') in n && !(disc('annie') in n) && !(jacket('annie') in n)); assert.ok(Math.abs(p.arm!.y - y) < 1e-6, 'the arm jumps')
  p.start('yesu', { from: 'push-that', yaw: 0, arm: p.arm! }); assert.equal(p.active, false) // back to what lies there
})
test('another record in the middle: the first change is over, the next one starts from its end, one at a time', () => {
  const { p } = setup(); p.start('annie', { from: 'yesu', yaw: 0, arm: HOME }); run(p, 6); p.start('push-that', { from: 'annie', yaw: 0, arm: HOME })
  const n = p.nodes(0)!; assert.deepEqual(Object.keys(n).sort(), [disc('annie'), disc('push-that'), jacket('annie'), jacket('push-that')].sort()); near(n[disc('annie')], rest('annie').nodes[disc('annie')], 'the first record lies on the platter')
})
test('hammering: any order of picks, plays, skips and pauses ends at rest, with one record on the platter and nobody left waiting', async () => {
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  for (let round = 0; round < 60; round++) {
    const { p } = setup(); let goal = 'test-loop-a', asked = 0, answered = 0
    for (let k = 0; k < 14; k++) {
      const what = rnd()
      if (what < 0.5) { const to = ids[Math.floor(rnd() * ids.length)]; if (to !== goal) { const from = goal; goal = to; p.forget(); p.start(to, { from, yaw: 0, arm: p.arm ?? HOME }) } }
      else if (what < 0.75) { asked++; void p.needle(p.arm ?? HOME).then(() => { answered++ }) } else if (what < 0.85) p.skip(); else p.forget()
      run(p, rnd() * 5, () => { const n = shown(p, goal), up = Object.keys(n).filter((x) => x.startsWith('record_') && n[x].visible !== false && Math.hypot(...n[x].position!) < 0.01); assert.ok(up.length <= 1, `two records on the platter: ${up}`) })
      p.settle('playing', DT)
    }
    run(p, 20); p.settle('playing', DT); await tick(); assert.equal(p.active, false); assert.equal(p.arm, null); assert.equal(answered, asked); assert.deepEqual(shown(p, goal), rest(goal).nodes)
  }
})
test('Play waits for the needle: at rest, in the middle of a change, after a pause, and with skip', async () => {
  const down = (p: ChangePlayer) => Math.abs(p.arm!.y - TONEARM.outer) < 1e-3 && p.arm!.x > -1e-3
  { const { p, cues } = setup(); let at: number | null = null; void p.needle(HOME).then(() => { at = p.time }); let ok = false
    for (let i = 0; i < 200 && at === null; i++) { p.advance(DT); ok = p.needleDown && down(p); await tick() } assert.ok(ok, 'music before the needle'); assert.ok(at! > 1 && at! < 1.6, `${at} s`); assert.deepEqual(cues, ['needle-drop'])
    run(p, 2); assert.equal(p.active, false); assert.ok(down(p)); p.settle('loading', 5); assert.ok(down(p), 'let go while the music loads'); p.settle('playing', DT); assert.equal(p.arm, null) }
  { const { p } = setup(); let played = false; p.start('annie', { from: 'yesu', yaw: 0, arm: HOME }); run(p, 3); void p.needle(HOME).then(() => { played = true }); run(p, p.duration - 3 - 0.1); await tick(); assert.equal(played, false); assert.equal(p.kind, 'change'); run(p, 0.2); assert.equal(p.kind, 'needle'); run(p, 1.5); await tick(); assert.ok(played && p.needleDown) }
  { const { p } = setup(); let played = false; void p.needle({ x: -0.035, y: -0.8 }).then(() => { played = true }); assert.equal(p.kind, 'lower'); assert.equal(p.eyes, null); run(p, 0.2); await tick(); assert.equal(played, false); run(p, 0.2); await tick(); assert.ok(played); assert.deepEqual(p.arm, { x: 0, y: -0.8 }); p.settle('paused', 0.5); assert.ok(p.arm); p.settle('paused', 0.5); assert.equal(p.arm, null) }
  { const { p, cues } = setup(); let played = false; p.start('annie', { from: 'yesu', yaw: 0, arm: HOME }); run(p, 1); void p.needle(HOME).then(() => { played = true }); p.skip(); await tick(); assert.ok(played && down(p) && p.needleDown); assert.ok(!cues.includes('needle-drop')) }
  { const { p } = setup(); let played = false; void p.needle(HOME, true).then(() => { played = true }); await tick(); assert.ok(played && down(p)) } // less motion
})
test('a record chosen before the movement has arrived: Play waits with it, and is let go if it never comes', async () => {
  const p = new ChangePlayer(); let played = false; assert.equal(p.ready, false); p.blocked = true; void p.needle(HOME).then(() => { played = true }); await tick(); assert.equal(played, false)
  p.setBuilders(builders); p.start('annie', { from: 'yesu', yaw: 0, arm: HOME }); await tick(); assert.equal(played, false); run(p, 14); await tick(); assert.ok(played && p.needleDown)
  const q = new ChangePlayer(); let free = false; q.blocked = true; void q.needle(HOME).then(() => { free = true }); q.giveUp(); await tick(); assert.ok(free)
})
test('sounds: each once, at its beat, in order; none after a skip; none for a jacket that is not there', () => {
  const { p, cues } = setup(); p.start('annie', { from: 'yesu', yaw: 0, arm: { x: 0, y: -0.7 } }); run(p, 14); assert.deepEqual(cues, ['record-lift', 'sleeve-out', 'sleeve-out', 'record-land', 'sleeve-in'])
  const t = setup(); t.p.start('test-loop-b', { from: 'test-loop-a', yaw: 0, arm: HOME }); run(t.p, 14); assert.deepEqual(t.cues, ['record-lift', 'record-land']); assert.equal(POV_SOUNDS.length, 5)
  // the record makes its sound when it touches, not before
  const l = setup(); l.p.start('annie', { from: 'yesu', yaw: 0, arm: HOME }); let y = 1; while (!l.cues.includes('record-land')) { l.p.advance(DT); y = l.p.nodes(0)![disc('annie')].position![1] } assert.ok(y < 0.004, `${y} m up`)
})
test('one number sets the pace, for movement and sounds alike', () => {
  const time = (pace: number) => { const { p, cues } = setup(pace); p.start('annie', { from: 'yesu', yaw: 0, arm: HOME }); let t = 0, land = 0; while (p.active) { p.advance(DT); t += DT; if (!land && cues.includes('record-land')) land = t } return [t, land] }
  const [a, la] = time(1), [b, lb] = time(1.5); assert.ok(Math.abs(a / b - 1.5) < 0.02 && Math.abs(la / lb - 1.5) < 0.02, `${a} and ${b}, landing ${la} and ${lb}`)
})
test('the label keeps its angle until the record is taken, and the platter may still be turning', () => {
  const { p } = setup(); p.start('annie', { from: 'yesu', yaw: 1, arm: HOME }); p.advance(DT, -0.1); near(p.nodes(0)![disc('yesu')], rest('yesu', 0.9).nodes[disc('yesu')], 'label'); run(p, 1.2); const before = p.nodes(0)![disc('yesu')].rotation; p.seek(1.2); p.resume(); p.advance(0.0001, -0.5); assert.ok(1 - Math.abs(before!.reduce((s, v, i) => s + v * p.nodes(0)![disc('yesu')].rotation![i], 0)) < 1e-3, 'it turns in the hands')
})
test('records, sleeves, arm and eyes are the same with hands, without them, and when they come late; both hands leave the picture', () => {
  const data = JSON.parse(readFileSync('public/after-hours/hands/pov.json', 'utf8')), now = { from: 'yesu', yaw: 0.3, arm: { x: 0, y: -0.7 } }
  const bare = setup().p, full = setup().p, late = setup().p; full.setHands(data); let seen = 0, joined = 0
  for (const p of [bare, full, late]) p.start('annie', now)
  while (bare.active) {
    for (const p of [bare, full, late]) p.advance(DT)
    if (Math.abs(bare.time - 5) < DT) late.setHands(data)
    for (const p of [full, late]) { assert.deepEqual(p.nodes(0), bare.nodes(0)); assert.deepEqual(p.arm, bare.arm); assert.deepEqual(p.eyes, bare.eyes) }
    assert.ok(!bare.now?.left && !bare.now?.right); if (full.now?.left && full.now.right) seen++
    if (late.now?.left || late.now?.right) { if (!joined) joined = late.time }
  }
  assert.ok(seen > 200, `${seen} frames with two hands`); assert.ok(joined > 5 && joined < 9, `late hands joined at ${joined}`)
})

test('Stop lifts the needle from where it is: the music may go on until then, and the arm ends on its rest', async () => {
  const { p } = setup(); let free = false, frames = 0, last = -0.8
  void p.lift({ x: 0, y: -0.8 }).then(() => { free = true })
  assert.equal(p.kind, 'lift'); assert.ok(p.needleDown); assert.ok(Math.abs(p.arm!.y + 0.8) < 1e-6 && Math.abs(p.arm!.x) < 1e-6)
  while (p.active && frames++ < 400) { run(p, 1 / 60); await tick(); if (p.needleDown) assert.equal(free, false); const y = p.arm?.y ?? 0; assert.ok(Math.abs(y - last) < 0.05, `the arm jumps from ${last} to ${y}`); last = y }
  assert.ok(free); assert.equal(p.arm, null); assert.ok(!p.needleDown); assert.ok(Math.abs(last) < 1e-6)
  // on its rest there is nothing to lift; skip, or another record, lets go at once; and Play afterwards puts it down again
  await p.lift(HOME); assert.equal(p.kind, null)
  free = false; void p.lift({ x: 0, y: -0.6 }).then(() => { free = true }); p.skip(); await tick(); assert.ok(free); assert.equal(p.arm, null)
  free = false; void p.lift({ x: 0, y: -0.6 }).then(() => { free = true }); p.start('annie', { from: 'yesu', yaw: 0, arm: p.arm! }); await tick(); assert.ok(free); assert.equal(p.kind, 'change'); p.skip()
  let down = false; void p.lift({ x: 0, y: -0.6 }); void p.needle(HOME).then(() => { down = true }); run(p, p.duration + 0.02); assert.equal(p.kind, 'needle'); run(p, 2); await tick(); assert.ok(down && p.needleDown)
})

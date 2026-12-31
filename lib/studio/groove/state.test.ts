import test from 'node:test'
import assert from 'node:assert/strict'
import { claim, current, release, subscribe } from '../sound'
import { edit, initial, interval, knobs, retime, schedule, start, steps, type Knob } from './state'

const near = (a: number, b: number) => assert.ok(Math.abs(a - b) < 1e-9, `${a} ≠ ${b}`)

import { presses } from './show'

test('two editable bars, no edits leak across patterns or visits', () => {
  const a = initial()
  for (const bar of a.patterns) {
    assert.deepEqual(bar.map(row => row.length), [16, 16, 16, 16])
  }
  const b = edit(edit(a, { pad: 0, step: 0 }), { mute: 3 })
  assert.equal(b.patterns[0][0][0], false)
  assert.equal(b.muted[3], true)
  assert.equal(edit(b, { pattern: 1 }).patterns[1][0][0], true)
  assert.deepEqual(a, initial())
})

test('all controls clamp to the physical stops', () => {
  for (const knob of Object.keys(knobs) as Knob[]) {
    for (const value of [-1, 1000]) {
      assert.equal(edit(initial(), { knob, value }).values[knob], knobs[knob][Number(value > 0)])
    }
  }
})

test('swing splits eighths without changing bar length', () => {
  for (const tempo of [60, 128, 180]) for (const swing of [50, 54, 75]) {
    const times = steps.map(step => interval(step, { tempo, swing }))
    near(times[0] / (times[0] + times[1]), swing / 100)
    near(times.reduce((a, b) => a + b), 240 / tempo)
  }
})

test('clock advances once per hit across overlapping lookaheads, restart resets position', () => {
  const s = initial()
  let clock = start(1, s.values)
  const all = []
  for (let i = 0; i < 200; i++) {
    const now = 1 + i * .02
    const batch = schedule(clock, now, s)
    for (const t of batch.ticks) {
      assert.ok(t.time >= now && t.time < now + .085)
      assert.equal(t.step, all.length % 16)
      all.push(t)
    }
    clock = batch.clock
  }
  assert.deepEqual(all[0].hits, [true, false, false, false])
  near(all[32].time, 1.025 + 480 / 128)
  assert.equal(schedule(start(9, s.values), 9, s).ticks[0].step, 0)
})

test('changes preserve committed hits and fractional progress of the next interval', () => {
  const s = initial()
  const first = schedule(start(0, s.values), 0, s)
  const t = first.ticks[0].time, half = (t + first.clock.time) / 2
  const faster = { tempo: 160, swing: 60 }
  near(retime(first.clock, 0, faster).time, t + interval(0, faster))
  const changed = retime(first.clock, half, faster)
  near(changed.time, half + interval(0, faster) / 2)
  assert.equal(schedule(changed, half, s).ticks[0].step, 1)
  near(retime(changed, half, s.values).time, first.clock.time)
})

test('delayed callbacks skip missed bars and never burst', () => {
  const s = initial(), now = 1000 * 240 / s.values.tempo
  const batch = schedule(start(0, s.values), now, s)
  assert.equal(batch.ticks.length, 1)
  near(batch.ticks[0].time, now + .025)
})

test('a provider can release during takeover or late without silencing the new owner', () => {
  const seen: (string | null)[] = []
  const off = subscribe(name => seen.push(name))
  let stops = 0
  const stop = () => { stops++; release('record') }
  claim('record', stop)
  claim('record', stop)
  claim('groove', () => { stops++ })
  release('record')
  assert.equal(current(), 'groove')
  claim('clip', () => {})
  release('clip')
  off()
  assert.equal(stops, 2)
  assert.deepEqual(seen, ['record', 'groove', 'clip', null])
})

test('what he presses one by one is the demo beat', () => {
  const want = initial().patterns[0]
  let s = edit(initial(), { clear: true })
  assert.ok(s.patterns[0].flat().every(on => !on))
  assert.deepEqual(s.patterns[1], initial().patterns[1])
  for (const { row, step } of presses()) s = edit(s, { pad: row, step })
  assert.deepEqual(s.patterns[0], want)
})

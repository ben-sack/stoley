import { test } from 'node:test'
import assert from 'node:assert/strict'
import { PoolGame } from './pool/game'
import { poolSounds } from './pool/sounds'
import { RitualPlayer } from './ritual/player'

const listen = () => { const heard: { id: string; gain: number }[] = []; return { heard, effects: { play: (id: string, o?: { gain?: number }) => { heard.push({ id, gain: o?.gain ?? 1 }) }, setMuted: () => {}, prepare: () => {} } } }
function change(from: string, to: string, steps: (p: RitualPlayer) => void) {
  const p = new RitualPlayer(from), heard: [string, number][] = []
  p.onCue = (c) => heard.push([c.id, c.gain])
  p.interrupt(to); steps(p)
  return heard
}
const run = (p: RitualPlayer, seconds: number, dt = 1 / 60) => { for (let t = 0; t < seconds; t += dt) p.advance(dt, 0) }

test('a full change is heard once per beat, in order, with the agreed gains', () => {
  assert.deepEqual(change('annie', 'yesu', (p) => run(p, 6)), [['sleeve-out', 0.65], ['sleeve-out', 0.95], ['record-lift', 0.9], ['sleeve-in', 0.85], ['record-land', 1], ['sleeve-in', 0.6]])
})
test('a test pressing has no jacket to rustle', () => {
  assert.deepEqual(change('annie', 'test-loop-a', (p) => run(p, 6)).map(([id]) => id), ['record-lift', 'sleeve-in', 'record-land'])
})
test('seek, skip and reduced motion are silent, and a long pause does not play stale sounds', () => {
  assert.deepEqual(change('annie', 'yesu', (p) => { p.seek(3); p.skip() }), [])
  assert.deepEqual(change('annie', 'yesu', (p) => p.setReduced(true)), [])
  assert.deepEqual(change('annie', 'yesu', (p) => p.advance(30, 0)), [])
})
test('a record that turns back in mid-air never lands', () => {
  const heard = change('annie', 'yesu', (p) => { while (!p.get().frame.active.some((a) => a.name === 'record-out' && a.progress > 0.5)) p.advance(1 / 60, 0); p.interrupt('annie'); run(p, 6) })
  assert.ok(!heard.some(([id]) => id === 'record-land' || id === 'record-lift'), JSON.stringify(heard))
  assert.equal(heard.filter(([id]) => id === 'sleeve-in').length, 2)
})
test('a break sounds: one strike, one roll, varied contacts, nothing over the agreed gain', async () => {
  const { heard, effects } = listen(), g = new PoolGame(), stop = poolSounds(g, effects)
  g.shoot(); for (let i = 0; i < 60 * 12 && g.busy; i++) { g.advance(1 / 60); if (i === 40) await new Promise((r) => setTimeout(r, 40)) }
  const n = (id: string) => heard.filter((h) => h.id.startsWith(id)).length
  assert.equal(n('cue-strike'), 1); assert.equal(n('ball-roll'), 1); assert.ok(n('ball-contact-1') && n('ball-contact-2') && n('ball-contact-3')); assert.ok(heard.every((h) => h.gain > 0 && h.gain <= 1))
  stop(); const before = heard.length; g.rackAgain(); g.shoot(); for (let i = 0; i < 60; i++) g.advance(1 / 60)
  assert.equal(heard.length, before)
})
test('racking again at once cancels the roll; reduced motion plays the shot in silence', async () => {
  const a = listen(), g = new PoolGame(); poolSounds(g, a.effects); g.shoot()
  while (!a.heard.length) g.advance(1 / 60)
  g.rackAgain(); await new Promise((r) => setTimeout(r, 40)); assert.ok(!a.heard.some((h) => h.id === 'ball-roll'))
  const b = listen(), q = new PoolGame(); poolSounds(q, b.effects); q.setReduced(true); q.shoot(); await new Promise((r) => setTimeout(r, 40)); assert.deepEqual(b.heard, [])
})

import assert from 'node:assert/strict'
import test from 'node:test'
import { Stalls, STALLED, UNANSWERED } from './stalls'

/** Looks until `id` is given up. `arrive(t)` says what has arrived for each by look t. */
function until(id: string, ids: string[], arrive: (t: number) => Record<string, number>, most = 300) {
  const s = new Stalls<string>()
  for (let t = 0; t < most; t++) { const c = arrive(t), dead = s.look(ids, (i) => c[i] ?? 0, Object.values(c).reduce((a, b) => a + b, 0)); if (dead.includes(id)) return { t, dead } }
  return null
}
test('a request nobody answers is given up while other zones keep arriving', () => {
  const r = until('lounge', ['bar', 'lounge'], (t) => ({ bar: t })); assert.deepEqual(r, { t: UNANSWERED, dead: ['lounge'] })
})
test('one that stops halfway is given up sooner, whatever the others do', () => { assert.deepEqual(until('lounge', ['bar', 'lounge'], (t) => ({ bar: t, lounge: Math.min(t, 5) + 1 })), { t: 5 + STALLED, dead: ['lounge'] }) })
test('when nothing moves at all, nobody waits longer than before', () => { assert.deepEqual(until('lounge', ['bar', 'lounge'], () => ({})), { t: STALLED, dead: ['bar', 'lounge'] }) })
test('a slow line loses nothing: each in turn, with long waits before its first byte', () => {
  const ids = ['bar', 'wall', 'games', 'lounge'], c: Record<string, number> = {}, s = new Stalls<string>()
  for (let t = 0; t < 56; t++) { const i = Math.floor(t / 14); c[ids[i]] = (c[ids[i]] ?? 0) + 1; assert.deepEqual(s.look(ids.slice(i), (x) => c[x] ?? 0, t), []) }
})
test('asking again starts the count anew', () => { const s = new Stalls<string>(); for (let t = 0; t < 15; t++) s.look(['a'], () => 0, 0); s.look([], () => 0, 1); for (let t = 0; t < STALLED - 1; t++) assert.deepEqual(s.look(['a'], () => 0, 1).length, 0) })

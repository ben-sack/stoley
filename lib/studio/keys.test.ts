import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { chords, createKeys, noteFor, range } from './keys'

test('letters follow the piano, chords stay on the keyboard', () => {
  assert.equal(noteFor('a'), 60)
  assert.equal(noteFor('W'), 61)
  assert.equal(noteFor('k', 1), 84)
  assert.equal(noteFor(';'), 76)
  assert.equal(noteFor('Tab'), undefined)
  assert.equal(noteFor(' '), undefined)
  for (const { notes } of chords) assert.ok(notes.length <= 4 && notes.every(n => n >= range[0] && n <= range[1]))
})

test('a key goes up when its last finger leaves', () => {
  const keys = createKeys(), log: string[] = []
  keys.subscribe((note, down) => log.push(note + (down ? '+' : '-')))
  keys.press(60, 'finger')
  keys.press(60, 'letter')
  keys.lift(60, 'finger')
  assert.deepEqual(keys.down(), [60])
  keys.lift(60, 'finger')
  keys.lift(60, 'letter')
  keys.press(12, 'finger')
  keys.press(64, 'finger')
  keys.stop()
  assert.deepEqual(log, ['60+', '60-', '64+', '64-'])
})

test('the piece he plays is on the keyboard and its hands press what sounds', () => {
  const p = JSON.parse(readFileSync('public/studio/hands/demo.json', 'utf8'))
  assert.equal(p.left.length, 31)
  assert.ok([...p.left, ...p.right].every(row => row.length === p.frames))
  for (const [at, length, note] of p.notes) {
    assert.ok(note >= range[0] && note <= range[1] && length > 0)
    // Within 50 ms of the sound his finger has the key most of the way down.
    const deep = [0, 1, 2, 3].map(i => p.keys[(Math.round(at * p.hz) + i) % p.frames].find((k: number[]) => k[1] === note)?.[3] ?? 0)
    assert.ok(Math.max(...deep) > 70, note + ' at ' + at + ': ' + deep)
  }
})

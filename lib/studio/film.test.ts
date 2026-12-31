import { test } from 'node:test'
import assert from 'node:assert/strict'
import { follow, mixFor, start, stop } from './film'
import { sound } from './sound'

test('the opening is full on the stage, small in the television and gone at the records', () => {
  const stage = mixFor({ pull: 0, room: 0, listen: 0 }), tv = mixFor({ pull: 1, room: 0, listen: 0 })
  assert.deepEqual(stage, { gain: 1, tone: 18000, low: 20 })
  assert.ok(tv.gain > .5 && tv.gain < .8 && tv.tone < 4000 && tv.low > 100)
  assert.ok(mixFor({ pull: 1, room: 1, listen: 0 }).gain < tv.gain)
  assert.equal(mixFor({ pull: 1, room: 1, listen: .6 }).gain, 0)
})

test('the sound comes back at the television, but not over a record or after it was turned off', async () => {
  const param = () => ({ value: 0, setTargetAtTime(v: number) { this.value = v }, cancelScheduledValues() {} })
  class Node { gain = param(); frequency = param(); connect<T>(to: T) { return to } start() {} }
  const g = globalThis as Record<string, unknown>
  g.AudioContext = class { currentTime = 0; destination = {}; decodeAudioData = async () => ({}); close = async () => {} }
  g.BiquadFilterNode = g.GainNode = g.AudioBufferSourceNode = Node
  g.fetch = async () => ({ ok: true, arrayBuffer: async () => new ArrayBuffer(0) })
  const heard: boolean[] = [], tv = { pull: 1, room: 0, listen: 0 }, records = { pull: 1, room: 1, listen: 1 }
  follow(tv)
  await start(on => heard.push(on))
  follow(records)
  assert.equal(sound.current(), null)
  follow(tv)
  assert.equal(sound.current(), 'film')
  follow(records)
  sound.claim('record', () => {})
  follow(tv)
  assert.equal(sound.current(), 'record')
  sound.release('record')
  follow(tv)
  assert.equal(sound.current(), 'film')
  sound.claim('groove', () => {})
  assert.equal(sound.current(), 'groove')
  await start(on => heard.push(on))
  assert.equal(sound.current(), 'film')
  stop()
  follow(records)
  follow(tv)
  assert.equal(sound.current(), null)
  assert.deepEqual(heard, [true, false, true, false, true, false, true, false])
})

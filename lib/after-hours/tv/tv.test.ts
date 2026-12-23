import { test } from 'node:test'
import assert from 'node:assert/strict'
import type { SoundOwner, SoundState } from '../sound'
import { channels } from './channels'
import { Television } from './player'
import { cold, initial, tune } from './timeline'

const names = { power: 'switch', channel: 'dial', volume: 'gain' }
function fixture() {
  const calls: string[] = []
  const state: SoundState = { programme: 'record', id: '', status: 'playing', muted: true, effectsMuted: false, error: null }
  const sound: SoundOwner = {
    get: () => state, subscribe: () => () => {}, unlock: () => {},
    tv: {
      attach: el => {
        assert.equal(el.muted, true)
        calls.push('attach')
        return () => calls.push('detach')
      },
      setVolume: v => calls.push('volume ' + v),
      play: async () => { calls.push('play'); return false },
      pause: () => calls.push('pause'),
    },
    effects: { play: id => calls.push(id), setMuted: () => assert.fail() },
  }
  const tv = new Television(names, sound, [
    ...channels.slice(0, 2),
    { kind: 'clip', title: 'Fake', src: '/after-hours/video/fake.mp4', clearance: 'test double only' },
  ], () => ({ removeAttribute: () => calls.push('clear'), load: () => calls.push('load') } as unknown as HTMLVideoElement))
  return { tv, calls }
}

test('pure, clamped timeline with named pivots and a single grip', () => {
  const t = tune(names, cold(names), { ...initial, power: true })
  const a = t.at(0.09)
  assert.equal(a.grips[0].node, names.power)
  assert.deepEqual(t.at(-1), t.at(0))
  assert.deepEqual(t.at(10), t.at(t.duration))
  assert.equal(t.at(10).heat, 1)
  assert.deepEqual(t.at(10).grips, [])
  assert.deepEqual(t.at(0.09), a)
})

test('rapid tuning coalesces bursts, preserves the current picture and ends on the latest goal', () => {
  const { tv, calls } = fixture()
  tv.toggle()
  tv.skip()
  tv.step(1)
  tv.advance(0.06)
  const before = tv.get().frame
  tv.step(-1)
  assert.deepEqual(tv.get().frame.nodes, before.nodes)
  assert.equal(tv.get().frame.snow, before.snow)
  tv.step(1)
  tv.advance(0.12)
  assert.equal(tv.get().frame.snow, 1)
  tv.volume(0.7)
  tv.advance(1)
  assert.equal(tv.get().frame.picture, 1)
  assert.equal(tv.get().frame.level, 0.7)
  assert.equal(tv.get().frame.snow, 0)
  assert.deepEqual(calls, ['tv-switch', 'tv-static', 'volume 0.7'])
})

test('power off halfway through warm-up and tuning, seek, hold and skip', () => {
  const { tv, calls } = fixture()
  tv.toggle()
  tv.advance(0.6)
  tv.step(1)
  tv.advance(0.08)
  const { heat, snow } = tv.get().frame
  tv.toggle()
  assert.equal(tv.get().frame.heat, heat)
  assert.equal(tv.get().frame.snow, snow)
  tv.seek(0.1)
  const frozen = tv.get()
  tv.advance(100)
  assert.deepEqual(tv.get(), frozen)
  tv.resume()
  tv.advance(2)
  assert.equal(tv.get().frame.heat, 0)
  assert.equal(tv.get().frame.snow, 0)
  tv.skip()
  assert.deepEqual(calls, ['tv-switch', 'tv-static', 'tv-switch'])
})

test('reduced motion cuts, never publishes grips and freezes the picture clock', () => {
  const { tv } = fixture()
  tv.setReduced(true)
  tv.subscribe(() => assert.deepEqual(tv.get().frame.grips, []))
  tv.toggle()
  tv.step(1)
  tv.seek(0)
  tv.advance(2)
  assert.equal(tv.get().frame.picture, 1)
  assert.equal(tv.get().frame.snow, 0)
  assert.equal(tv.seconds, 0)
})

test('no sound before Play, never unmutes or retries, detaches on static, power loss and removal', async () => {
  const { tv, calls } = fixture()
  tv.play({ ...initial, power: true, channel: 2 })
  tv.seek(0.1)
  tv.skip()
  assert.deepEqual(calls, ['attach', 'volume 0.5'])
  assert.equal(await tv.playClip(), false)
  assert.equal(tv.video?.muted, true)
  tv.step(-1)
  assert.equal(tv.video, null)
  tv.step(1)
  tv.toggle()
  tv.toggle()
  tv.dispose()
  tv.dispose()
  assert.equal(await tv.playClip(), false)
  assert.equal(calls.filter(c => c === 'play').length, 1)
  assert.deepEqual(calls.filter(c => ['pause', 'detach', 'clear', 'load'].includes(c)),
    Array(3).fill(['pause', 'detach', 'clear', 'load']).flat())
})

test('switching views silences the old zone and preserves the controls until the last unmount', () => {
  const { tv, calls } = fixture()
  const leaveRoom = tv.mount(false)
  tv.toggle()
  tv.step(-1)
  const leaveSimple = tv.mount(true)
  const active = tv.video
  assert.ok(active)
  leaveRoom()
  assert.equal(tv.video, active)
  tv.volume(0.1)
  assert.equal(tv.get().status, 'idle')
  leaveSimple()
  assert.equal(tv.video, null)
  assert.equal(calls.filter(c => c === 'detach').length, 2)
  assert.ok(!calls.includes('play'))
})

test('fast retuning holds a single static field instead of flashing the picture between presses', () => {
  const { tv, calls } = fixture()
  tv.toggle()
  tv.skip()
  for (let i = 0; i < 9; i++) {
    tv.step(i % 2 === 0 ? 1 : -1)
    tv.advance(0.25)
    assert.equal(tv.get().frame.snow, 1)
  }
  tv.advance(0.3)
  assert.equal(tv.get().frame.snow, 0)
  assert.equal(tv.get().frame.picture, 1)
  assert.deepEqual(calls, ['tv-switch', 'tv-static'])
})

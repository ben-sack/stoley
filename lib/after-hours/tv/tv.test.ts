import { test } from 'node:test'
import assert from 'node:assert/strict'
import type { SoundOwner, SoundState } from '../sound'
import { channels as real } from './channels'
import type { Station } from './clip'
import { Television } from './player'
import { cold, initial, tune } from './timeline'

const channels: Station[] = [{ kind: 'pattern', title: 'Test pattern' }, { kind: 'static', title: 'Static' }]
test('the set comes on with a live clip; test pattern and static come last', () => {
  assert.equal(real[initial.channel].kind, 'clip')
  assert.deepEqual(real.slice(-2).map(c => c.kind), ['pattern', 'static'])
  const calls: string[] = [], tv = new Television(names, { get: () => ({}), subscribe: () => () => {}, unlock: () => {}, effects: { play: () => {} }, tv: { setVolume: () => {} } } as unknown as SoundOwner, real, () => { calls.push('made'); return new FakeVideo(calls) as unknown as HTMLVideoElement })
  tv.mount(false); tv.setSeen(false); tv.setSeen(true); assert.deepEqual(calls, []) // nothing loads for a set that is off
  tv.toggle(); assert.deepEqual(calls.slice(0, 2), ['made', 'src'])
})

const names = { power: 'switch', channel: 'dial', volume: 'gain' }
class FakeVideo {
  muted = false; loop = false; playsInline = false; preload = ''; poster = ''; paused = true; error: unknown = null
  private url = ''; readonly order: string[] = []; private on = new Map<string, (() => void)[]>()
  constructor(private log: string[], private refuse?: string) {}
  get src() { return this.url }
  set src(v: string) { this.url = v; this.log.push('src'); this.order.push(`src after poster ${this.poster}`) }
  addEventListener(n: string, f: () => void) { this.on.set(n, [...(this.on.get(n) ?? []), f]) }
  fire(n: string) { this.on.get(n)?.forEach(f => f()) }
  async play() {
    this.log.push('start')
    if (this.refuse) throw Object.assign(new Error(), { name: this.refuse })
    this.paused = false; this.fire('playing')
  }
  pause() { if (this.paused) return; this.paused = true; this.log.push('rest'); this.fire('pause') }
  removeAttribute() { this.log.push('clear') }
  load() {}
}
/** A set with one silent clip, standing in for the real ones, on channel 2. */
function silentSet(refuse?: string) {
  const calls: string[] = [], touched: string[] = [], made: FakeVideo[] = []
  const never = (what: string) => () => { touched.push(what); return () => {} }
  const state: SoundState = { programme: 'record', id: 'annie', status: 'playing', muted: false, effectsMuted: false, error: null }
  const sound = { get: () => state, subscribe: () => () => {}, unlock: () => {}, effects: { play: () => {}, setMuted: () => {}, prepare: () => {} },
    tv: { attach: never('attach'), play: never('play'), pause: never('pause'), setVolume: () => {} } } as unknown as SoundOwner
  const tv = new Television(names, sound, [channels[0], channels[1], { kind: 'clip', title: 'Stand-in', src: '/after-hours/video/stand-in.mp4', poster: '/after-hours/video/stand-in.jpg', clearance: 'test double only', silent: true }],
    () => { const v = new FakeVideo(calls, refuse); made.push(v); return v as unknown as HTMLVideoElement })
  return { tv, calls, touched, made, settle: () => new Promise(r => setImmediate(r)) }
}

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
    effects: { play: id => calls.push(id), setMuted: () => assert.fail(), prepare: () => assert.fail() },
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

test('a silent clip loads when chosen, starts muted by itself and leaves the record alone', async () => {
  const { tv, calls, touched, made, settle } = silentSet()
  tv.mount(false)
  tv.toggle(); tv.step(1)
  assert.equal(made.length, 0)
  tv.step(1); await settle()
  assert.equal(made.length, 1)
  assert.ok(made[0].muted && made[0].loop && made[0].playsInline)
  assert.deepEqual(made[0].order, ['src after poster /after-hours/video/stand-in.jpg'])
  assert.equal(tv.clip(), 'playing')
  tv.pauseClip(); assert.equal(tv.clip(), 'paused')
  assert.equal(await tv.playClip(), true)
  tv.toggle(); assert.equal(tv.video, null); assert.equal(tv.clip(), 'none'); assert.ok(made[0].paused)
  tv.dispose()
  assert.deepEqual(touched, [])
  assert.equal(calls.filter(c => c === 'src').length, 1)
})

test('a refused start keeps the poster and waits for Play; a missing file is unavailable', async () => {
  const refused = silentSet('NotAllowedError')
  refused.tv.interrupt({ ...initial, power: true, channel: 2 }); await refused.settle()
  assert.equal(refused.tv.clip(), 'waiting')
  refused.tv.setSeen(false); refused.tv.setSeen(true); await refused.settle()
  assert.equal(refused.calls.filter(c => c === 'start').length, 1)
  const gone = silentSet('NotSupportedError')
  gone.tv.interrupt({ ...initial, power: true, channel: 2 }); await gone.settle()
  assert.equal(gone.tv.clip(), 'unavailable')
  const late = silentSet()
  late.tv.interrupt({ ...initial, power: true, channel: 2 }); await late.settle()
  late.made[0].error = {}; late.made[0].fire('error')
  assert.equal(late.tv.clip(), 'unavailable')
  assert.deepEqual([...refused.touched, ...gone.touched, ...late.touched], [])
})

test('reduced motion holds the poster until Play', async () => {
  const { tv, calls, made, settle } = silentSet()
  tv.setReduced(true); tv.interrupt({ ...initial, power: true, channel: 2 }); await settle()
  assert.equal(tv.clip(), 'waiting'); assert.equal(made[0].preload, 'none'); assert.ok(!calls.includes('start'))
  assert.equal(await tv.playClip(), true); assert.equal(tv.clip(), 'playing')
  tv.setReduced(true); assert.equal(tv.clip(), 'playing')
})

test('nobody looking: nothing loads, a running clip rests and goes on afterwards, unless the visitor stopped it', async () => {
  const { tv, made, settle } = silentSet()
  tv.setSeen(false); tv.interrupt({ ...initial, power: true, channel: 2 }); await settle()
  assert.equal(made.length, 0); assert.equal(tv.clip(), 'idle')
  tv.setSeen(true); await settle(); assert.equal(tv.clip(), 'playing')
  tv.setSeen(false); assert.ok(made[0].paused); assert.equal(tv.clip(), 'paused')
  tv.setSeen(true); await settle(); assert.equal(tv.clip(), 'playing')
  tv.pauseClip(); tv.setSeen(false); tv.setSeen(true); await settle()
  assert.equal(tv.clip(), 'paused'); assert.equal(made.length, 1)
})

test('less motion asked for while a clip is still loading: the poster stays and Play is offered', async () => {
  const { tv, calls, settle } = silentSet('AbortError') // what play() answers when a pause comes before the first frame
  tv.interrupt({ ...initial, power: true, channel: 2 }); await settle(); assert.equal(tv.clip(), 'loading')
  let told = 0; tv.subscribe(() => { told++ })
  tv.setReduced(true); assert.equal(tv.clip(), 'waiting'); assert.ok(told > 0)
  const starts = calls.filter(c => c === 'start').length
  tv.setReduced(false); tv.setSeen(false); tv.setSeen(true); await settle(); assert.equal(calls.filter(c => c === 'start').length, starts)
})

test('less motion: changing channel cuts the picture at once and keeps its short sound', () => {
  const { tv, calls } = fixture()
  tv.setReduced(true); tv.toggle(); calls.length = 0
  tv.step(1); assert.equal(tv.get().status, 'idle'); assert.equal(tv.get().frame.snow, 0); assert.equal(tv.get().frame.picture, tv.settings().channel)
  assert.deepEqual(calls, ['tv-static'])
})

test('a pause by the visitor outlives the change to the simple view and back; Play and another channel end it', async () => {
  const { tv, made, calls, settle } = silentSet()
  const room = tv.mount(false); tv.interrupt({ ...initial, power: true, channel: 2 }); await settle(); tv.pauseClip()
  const starts = () => calls.filter(c => c === 'start').length, before = starts()
  const flat = tv.mount(true); room(); await settle(); assert.equal(starts(), before); assert.equal(tv.clip(), 'waiting')
  tv.setSeen(false); tv.setSeen(true); await settle(); assert.equal(starts(), before)
  tv.mount(false); flat(); await settle(); assert.equal(starts(), before)
  assert.equal(await tv.playClip(), true); assert.equal(tv.clip(), 'playing'); assert.ok(made.length > 1)
  tv.pauseClip(); tv.step(1); tv.step(-1); await settle(); assert.equal(tv.clip(), 'playing')
})

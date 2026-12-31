import { channel, tracks, type Settings, type Tick } from './state'

const tau = 2 * Math.PI
const decay = (t: number, seconds: number) => Math.exp(-t / seconds)
const sine = (cycles: number) => Math.sin(tau * cycles)

// Short, deterministic one-shots built on the first Play. A pitched body
// and a little upper-mid attack keep the kick present on small speakers.
function sample(ctx: BaseAudioContext, row: number, pitch = 55, open = false) {
  const rate = ctx.sampleRate
  const duration = [.41, open ? .235 : .075, .32, .21][row]
  const buffer = ctx.createBuffer(1, Math.ceil(duration * rate), rate)
  const data = buffer.getChannelData(0)
  let seed = 3359, low = 0, high = 0
  const pole = (hz: number) => 1 - Math.exp(-tau * hz / rate)
  const slow = pole(row === 1 ? 6300 : 780), fast = pole(3200)
  for (let i = 0; i < data.length; i++) {
    const t = i / rate
    seed = (seed * 16807) % 2147483647
    const noise = seed / 1073741824 - 1
    low += (noise - low) * slow
    high += (noise - high) * fast
    const band = high - low
    let x: number
    if (row === 0) {
      const phase = 50 * t + 1.88 * (1 - decay(t, .015)) + .85 * (1 - decay(t, .061))
      const body = sine(phase) + .20 * sine(phase * 2) * decay(t, .09)
      x = .86 * Math.tanh(1.55 * body) * decay(t, .098) + .72 * band * decay(t, .006)
    } else if (row === 1) {
      const ring = sine(6123 * t) * sine(1760 * t) + .5 * sine(9321 * t)
      x = (.43 * (noise - low) + .075 * ring) * decay(t, open ? .055 : .015)
    } else if (row === 2) {
      // Three staggered palms with a diffuse tail.
      let palms = 0
      for (const offset of [0, .012, .026]) {
        const s = t - offset
        if (s >= 0) palms += (1 - decay(s, .0007)) * decay(s, .006)
      }
      x = (1.95 * palms + .61 * decay(t, .065)) * (band + .065 * sine(t * 1060))
    } else {
      const phase = pitch * t + .065 * (1 - decay(t, .012))
      const pluck = decay(t, .066)
      const harmonics = .46 * sine(2 * phase) + .32 * sine(3 * phase) + .12 * sine(5 * phase)
      x = .68 * Math.tanh(1.4 * (sine(phase) + pluck * harmonics)) * decay(t, .121)
    }
    const attack = row === 3 ? .005 : .001
    data[i] = x * Math.min(1, t / attack) * Math.min(1, (data.length - 1 - i) / (.012 * rate))
  }
  return buffer
}

export function synth(ctx: BaseAudioContext, state: Settings) {
  const kit = tracks.map((_, i) => sample(ctx, i))
  const open = sample(ctx, 1, 55, true)
  const octave = sample(ctx, 3, 110)
  const fifth = sample(ctx, 3, 82.407)
  const mix = ctx.createGain(), limit = ctx.createWaveShaper(), out = ctx.createGain(), far = ctx.createGain()
  // Reserve input headroom for all four rows retriggered at maximum
  // swing. Linear through .55, then a soft knee bounded at .84.
  const curve = new Float32Array(4097)
  for (let i = 0; i < curve.length; i++) {
    const x = (i / 2048 - 1) * 8
    const a = Math.abs(x)
    curve[i] = a <= .55 ? x : Math.sign(x) * (.55 + .29 * Math.tanh((a - .55) / .29))
  }
  limit.curve = curve
  mix.connect(limit).connect(out).connect(far).connect(ctx.destination)
  const buses = tracks.map(() => {
    const bus = ctx.createGain()
    bus.connect(mix)
    return bus
  })
  function levels(settings: Settings, immediate = false) {
    function set(node: GainNode, v: number) {
      if (immediate) node.gain.value = v
      else node.gain.setTargetAtTime(v, ctx.currentTime, .004)
    }
    set(mix, settings.values.level / 800)
    buses.forEach((bus, i) => set(bus, settings.muted[i] ? 0 : settings.values[channel(i)] / 100))
  }
  levels(state, true)
  const active = new Map<AudioBufferSourceNode, () => void>()
  function play({ step, time, hits }: Tick) {
    hits.forEach((on, i) => {
      if (!on) return
      const source = ctx.createBufferSource()
      const accent = ctx.createGain()
      let buffer = kit[i]
      if (i === 1) {
        if (step % 4 === 2) buffer = open
        else accent.gain.value = step % 4 === 1 ? .45 : .66
      } else if (i === 3) {
        if (step === 9 || step === 13) buffer = octave
        if (step === 14 || step === 15) buffer = fifth
        if (step % 4 === 0) accent.gain.value = .56
      } else if (step % 4) accent.gain.value = .72
      source.buffer = buffer
      source.connect(accent).connect(buses[i])
      const cleanup = () => {
        active.delete(source)
        source.onended = null
        source.disconnect()
        accent.disconnect()
      }
      active.set(source, cleanup)
      source.onended = cleanup
      source.start(time)
    })
  }

  /** How much of it is heard from where the page stands, 0 to 1. */
  function fade(share: number, immediate = false) {
    if (immediate) far.gain.value = share
    else far.gain.setTargetAtTime(share, ctx.currentTime, .18)
  }

  function dispose() {
    const time = ctx.currentTime
    const end = ctx.state === 'running' ? time + .009 : time
    out.gain.setValueAtTime(1, time)
    out.gain.linearRampToValueAtTime(0, end)
    active.forEach((_, source) => source.stop(end))
    function disconnect() {
      active.forEach(cleanup => cleanup())
      buses.forEach(bus => bus.disconnect())
      mix.disconnect()
      limit.disconnect()
      out.disconnect()
      far.disconnect()
    }
    if (end === time) disconnect()
    else window.setTimeout(disconnect, 30)
  }
  return { play, levels, fade, dispose }
}

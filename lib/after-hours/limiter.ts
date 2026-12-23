/**
 * The last thing before the speakers. Music, television and six loud effects can add up to more than full scale.
 *
 * Two parts. A fast compressor holds back whatever goes over -1 dB; it passes everything below that unchanged. It cannot catch the first
 * fraction of a millisecond of a hard click, so a curve follows that is exactly straight up to 0.92 and then bends towards 0.99, which it
 * never passes, whatever comes in. art/after-hours/limiter.mjs renders the worst case and measures both claims.
 */
const THRESHOLD = -1 // dB
const RATIO = 20
const STRAIGHT = 0.92, CEILING = 0.99
const RANGE = 8 // the curve covers inputs up to this many times full scale

export function limiter(ctx: BaseAudioContext): { input: AudioNode; output: AudioNode } {
  const hold = ctx.createDynamicsCompressor()
  hold.threshold.value = THRESHOLD; hold.knee.value = 0; hold.ratio.value = RATIO; hold.attack.value = 0.001; hold.release.value = 0.12
  // The Web Audio standard makes this node add make-up gain: the full-scale reduction to the power of 0.6. Take it off again.
  const level = ctx.createGain()
  const fullScale = 10 ** ((THRESHOLD - THRESHOLD / RATIO) / 20)
  level.gain.value = fullScale ** 0.6 / RANGE
  const n = 2 ** 14 + 1, curve = new Float32Array(n)
  for (let i = 0; i < n; i++) {
    const x = ((i / (n - 1)) * 2 - 1) * RANGE, a = Math.abs(x), room = CEILING - STRAIGHT
    curve[i] = a <= STRAIGHT ? x : Math.sign(x) * (STRAIGHT + room * Math.tanh((a - STRAIGHT) / room))
  }
  const bend = ctx.createWaveShaper()
  bend.curve = curve; bend.oversample = 'none' // oversampling filters would ring past the ceiling
  hold.connect(level).connect(bend)
  return { input: hold, output: bend }
}

// Renders the loudest thing the site could play through lib/after-hours/limiter.ts, in Chrome and offline, so nothing is heard.
// usage: node limiter.mjs        Exits 1 if a sample passes full scale, or if quiet material is changed.
import { readFileSync, readdirSync } from 'fs'
import { fileURLToPath } from 'url'
import { chromium } from 'playwright-core'
import ts from 'typescript'
const root = fileURLToPath(new URL('../../', import.meta.url)), sfx = root + 'public/after-hours/audio/sfx/'
const code = ts.transpileModule(readFileSync(root + 'lib/after-hours/limiter.ts', 'utf8'), { compilerOptions: { module: 'none', target: 'es2021' } }).outputText.replace(/^export /gm, '')
const files = Object.fromEntries(readdirSync(sfx).filter((f) => f.endsWith('.m4a')).map((f) => [f.slice(0, -4), readFileSync(sfx + f).toString('base64')]))
const music = readFileSync(root + 'public/after-hours/audio/test-loop-a.m4a').toString('base64')
const b = await chromium.launch({ channel: 'chrome', headless: true }), p = await b.newPage()
const out = await p.evaluate(async ({ code, files, music }) => {
  const limiter = new Function('exports', code + '; return limiter')({})
  const SR = 48000, N = SR * 3, bytes = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0)).buffer
  const deck = new OfflineAudioContext(2, 1, SR), clip = {}
  for (const [k, v] of Object.entries(files)) clip[k] = await deck.decodeAudioData(bytes(v))
  const loop = await deck.decodeAudioData(bytes(music))
  // `from`: Chrome's compressor fades itself in over the first milliseconds of its life, once per visit, so comparisons start after that
  const peak = (r, from = 0) => { let m = 0; for (let c = 0; c < r.numberOfChannels; c++) for (const x of r.getChannelData(c).subarray(from)) m = Math.max(m, Math.abs(x)); return m }
  // as in playback.ts: every voice through its panner into a 0.8 bus, six at most
  async function render(limited, { scale = 1, full = false, effects = true }) {
    const c = new OfflineAudioContext(2, N, SR), end = limited ? limiter(c) : null, into = end ? end.input : c.destination
    if (end) end.output.connect(c.destination)
    const programme = c.createGain(); programme.connect(into)
    if (full) { // a mastered record: a low note and noise, held at exactly full scale
      const buf = c.createBuffer(2, N, SR); let seed = 7
      for (const ch of [0, 1]) { const d = buf.getChannelData(ch); for (let i = 0; i < N; i++) { seed = (seed * 16807) % 2147483647; d[i] = Math.max(-1, Math.min(1, 1.2 * Math.sin((i / SR) * 2 * Math.PI * 55) + 0.5 * (seed / 1073741823 - 1))) } }
      const s = c.createBufferSource(); s.buffer = buf; s.connect(programme); s.start()
    } else { programme.gain.value = scale; const s = c.createBufferSource(); s.buffer = loop; s.loop = true; s.connect(programme); s.start() }
    if (effects) { // six copies of the loudest clip together, hard to one side, five times over
      const bus = c.createGain(); bus.gain.value = 0.8 * scale; bus.connect(into)
      const loudest = Object.values(clip).reduce((a, x) => (peak(x) > peak(a) ? x : a))
      for (let hit = 0; hit < 5; hit++) for (let v = 0; v < 6; v++) { const s = c.createBufferSource(), pan = c.createStereoPanner(); s.buffer = loudest; pan.pan.value = hit % 2 ? 1 : -1; s.connect(pan).connect(bus); s.start(0.4 + hit * 0.45) }
    }
    return c.startRendering()
  }
  // difference from the untouched signal, after lining the two up: the compressor looks a few milliseconds ahead
  function change(a, b) {
    const x = a.getChannelData(0), y = b.getChannelData(0); let best = { lag: 0, e: Infinity }
    for (let lag = 0; lag <= 600; lag++) { let e = 0; for (let i = 24000; i < 30000; i++) e += (x[i - lag] - y[i]) ** 2; if (e < best.e) best = { lag, e } }
    let d = 0, s = 0; for (let i = 6000; i < N; i++) { d += (x[i - best.lag] - y[i]) ** 2; s += y[i] ** 2 }
    return { delayMs: +((best.lag / SR) * 1000).toFixed(2), differenceDb: +(10 * Math.log10(d / s)).toFixed(1) }
  }
  const dry = await render(false, { full: true }), wet = await render(true, { full: true })
  const plain = await render(false, { full: false }), plainWet = await render(true, { full: false })
  const quiet = await render(false, { scale: 0.7, effects: false }), quietWet = await render(true, { scale: 0.7, effects: false })
  return { clips: Object.fromEntries(Object.entries(clip).map(([k, v]) => [k, +peak(v).toFixed(3)])), worst: { before: +peak(dry).toFixed(3), after: +peak(wet).toFixed(4) }, testLoopWithSixHits: { before: +peak(plain).toFixed(3), after: +peak(plainWet).toFixed(4) }, musicAlone: { peak: +peak(quiet, 6000).toFixed(3), peakAfter: +peak(quietWet, 6000).toFixed(3), ...change(quiet, quietWet) } }
}, { code, files, music })
await b.close()
console.log(JSON.stringify(out, null, 1))
const ok = out.worst.before > 1 && out.worst.after < 1 && out.testLoopWithSixHits.after < 1 && out.musicAlone.differenceDb < -60
console.log(ok ? 'PASS nothing clips and normal levels pass unchanged' : 'FAIL'); process.exit(ok ? 0 : 1)

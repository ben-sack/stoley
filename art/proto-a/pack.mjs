// Website prototype A: turns the raw renders, bakes and supplied pictures into what the page loads.
//   node art/proto-a/pack.mjs <dir with bakes and final/ renders> <stoley-assets dir> [part]
import sharp from 'sharp'
import { execFileSync } from 'node:child_process'
import { copyFileSync, mkdirSync, existsSync, readdirSync } from 'node:fs'
const [B, ASSETS, part] = process.argv.slice(2), OUT = 'public/proto-a', PACK = `${ASSETS}/gen/briefs/2026-12-24/pack`
for (const d of ['objects', 'covers', 'photos', 'clips', 'door', 'press', 'stills']) mkdirSync(`${OUT}/${d}`, { recursive: true })
const webp = (src, dst, w, q = 76, h, more = {}) => sharp(src).resize(w, h, { withoutEnlargement: true, ...more }).webp({ quality: q, effort: 6, smartSubsample: true }).toFile(`${OUT}/${dst}`)
const want = (n) => !part || part === n
const jobs = []

if (want('objects')) {
  for (const n of ['deck', 'crate', 'tv']) {
    execFileSync(process.execPath, ['node_modules/@gltf-transform/cli/bin/cli.js', 'optimize', `${B}/${n}.glb`, `${OUT}/objects/${n}.glb`, '--compress', 'meshopt', '--texture-compress', 'false', '--flatten', 'false', '--join', 'false', '--simplify', 'false', '--instance', 'false', '--palette', 'false', '--prune-attributes', 'false'], { stdio: 'inherit' })
    jobs.push(sharp(`${B}/${n}-ao.png`).toColourspace('b-w').resize(768).webp({ quality: 70 }).toFile(`${OUT}/objects/${n}-ao.webp`))
  }
  // shadows on the page: black, as strong as the light that is missing
  for (const n of ['deck-shadow', 'crate-shadow', 'tv-shadow-up', 'tv-shadow-side']) jobs.push((async () => {
    const { data, info } = await sharp(`${B}/${n}.png`).toColourspace('b-w').resize(320).blur(1).raw().toBuffer({ resolveWithObject: true })
    const px = Buffer.alloc(info.width * info.height * 4); for (let i = 0; i < info.width * info.height; i++) px[i * 4 + 3] = Math.max(0, data[i * info.channels] - 3)
    await sharp(px, { raw: { width: info.width, height: info.height, channels: 4 } }).webp({ quality: 60, alphaQuality: 85 }).toFile(`${OUT}/objects/${n}.webp`)
  })())
  jobs.push(webp(`${ASSETS}/tex/walnut_veneer/diffuse.jpg`, 'objects/walnut.webp', 1024, 58), webp(`${ASSETS}/tex/walnut_veneer/nor_gl.jpg`, 'objects/walnut-nor.webp', 512, 60),
    webp(`${ASSETS}/gen/vinyl_col.png`, 'objects/vinyl.webp', 768, 60), webp(`${ASSETS}/gen/vinyl_rough.png`, 'objects/vinyl-rough.webp', 768, 60), webp(`${ASSETS}/gen/tv_panel.png`, 'objects/tv-panel.webp', 512, 80))
}
if (want('covers')) {
  for (const f of readdirSync('public/covers')) jobs.push(webp(`public/covers/${f}`, `covers/${f.replace('.jpg', '.webp')}`, 512, 74))
  jobs.push(webp(`${PACK}/twilight-zone.jpg`, 'covers/twilight-zone.webp', 512, 78))
}
if (want('photos')) {
  const p = (n) => `${PACK}/photos/${n}.webp`
  jobs.push(sharp(p('sound-portrait')).extract({ left: 0, top: 700, width: 1600, height: 1700 }).resize(1300).webp({ quality: 74 }).toFile(`${OUT}/photos/portrait.webp`),
    sharp(p('sound-portrait')).extract({ left: 0, top: 860, width: 1600, height: 1500 }).resize(860).webp({ quality: 68 }).toFile(`${OUT}/photos/portrait-small.webp`),
    webp(p('pinnacle-stage'), 'photos/pinnacle.webp', 2000, 66), sharp(p('pinnacle-stage')).extract({ left: 560, top: 60, width: 1230, height: 1538 }).resize(900).webp({ quality: 64 }).toFile(`${OUT}/photos/pinnacle-small.webp`),
    webp(p('sound-jackie-hollander'), 'photos/jackie.webp', 900, 72))
  for (const n of ['brooklyn-blue', 'brooklyn-side', 'daytrip-portrait', 'gunnersbury-park', 'pinnacle-bw', 'pinnacle-stage', 'sound-portrait', 'roadrunner-red']) { jobs.push(sharp(p(n)).jpeg({ quality: 88, mozjpeg: true }).toFile(`${OUT}/press/stoley-${n}.jpg`), webp(p(n), `press/${n}-thumb.webp`, 520, 70, 520, { fit: 'inside' })) }
  copyFileSync(`${PACK}/stoley-epk.pdf`, `${OUT}/press/stoley-epk.pdf`)
  const alpha = await sharp(`${PACK}/logo.png`).ensureAlpha().extractChannel(3).toBuffer()
  for (const [n, c] of [['cream', '#FFF1DC'], ['ink', '#1A100B']]) jobs.push(sharp({ create: { width: 1000, height: 468, channels: 3, background: c } }).joinChannel(alpha).webp({ quality: 80, alphaQuality: 90 }).toFile(`${OUT}/photos/logo-${n}.webp`))
}
if (want('clips')) for (const f of readdirSync('.review/clips').filter((f) => /-(\d)\.jpg$/.test(f))) { // one good frame each
  const pick = { bridge: 3, brooklyn: 1, daytrip: 1, echostage: 1, pinnacle: 2, roadrunner: 2, sound: 0, 'clubview-wurstkuche-1': 1, 'clubview-wurstkuche-2': 1 }, [, n, i] = /(.+)-(\d)\.jpg$/.exec(f)
  if (pick[n] === +i) jobs.push(webp(`.review/clips/${f}`, `clips/${n}.webp`, 540, 70))
}
if (want('stills') && existsSync(`${B}/final`)) {
  // the shadow catcher leaves a faint veil all over: take it off, or its edge shows on a pale page
  const trim = async (n, w) => {
    const { data, info } = await sharp(`${B}/final/${n}.png`).ensureAlpha().raw().toBuffer({ resolveWithObject: true })
    for (let i = 3; i < data.length; i += 4) data[i] = Math.max(0, Math.round(((data[i] - 14) * 255) / 241))
    const clean = await sharp(data, { raw: info }).trim({ background: { r: 0, g: 0, b: 0, alpha: 0 }, threshold: 1 }).png().toBuffer()
    return sharp(clean).resize(w).webp({ quality: 78, alphaQuality: 80, effort: 6 }).toFile(`${OUT}/stills/${n}.webp`)
  }
  jobs.push(trim('single', 760), trim('book', 1000))
  for (const n of ['wide-on', 'wide-off', 'tall-on', 'tall-off']) jobs.push(webp(`${B}/final/lamp-${n}.png`, `stills/lamp-${n}.webp`, 1600, 72))
}
if (want('door')) for (const f of readdirSync(`${B}/final`).filter((f) => f.startsWith('door-'))) jobs.push(webp(`${B}/final/${f}`, `door/${f.slice(5).replace('.png', '.webp')}`, 1440, 62))
await Promise.all(jobs)

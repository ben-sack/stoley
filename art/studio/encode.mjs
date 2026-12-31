// The stills for the page. STUDIO_NODE=<checkout with node_modules> node art/studio/encode.mjs <folder of png> public/studio/stills
import { createRequire } from 'module'; import path from 'path'; import fs from 'fs'
const sharp = createRequire(path.resolve(process.env.STUDIO_NODE || '.', 'package.json'))('sharp'), [src, out] = process.argv.slice(2)
fs.mkdirSync(out, { recursive: true })
for (const [n, name, sizes] of [['start-wide', 'start-wide', [2880, 1600]], ['start-tall', 'start-tall', [1170, 780]], ['room-wide', 'room-wide', [2880, 1600]], ['room-tall', 'room-tall', [1170, 780]], ['instrument-wide', 'instrument', [2880, 1600]]].filter(([n]) => fs.existsSync(`${src}/${n}.png`))) for (const w of sizes) {
  const f = `${out}/${name}${w === sizes[0] ? '' : `-${w}`}`, im = () => sharp(`${src}/${n}.png`).resize(w, null, { kernel: 'lanczos3' }).removeAlpha()
  await im().avif({ quality: 58, effort: 6, chromaSubsampling: '4:4:4' }).toFile(`${f}.avif`); await im().webp({ quality: 82, effort: 6 }).toFile(`${f}.webp`); console.log(f, fs.statSync(`${f}.avif`).size, fs.statSync(`${f}.webp`).size)
}

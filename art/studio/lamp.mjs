// The lamp for the page: STUDIO_NODE=<checkout with node_modules> node art/studio/lamp.mjs <folder with lamp-on.png, lamp-off.png, 16 bit> <out> [only width]
// AVIF with 10 bits, so that the slow dark greens keep their in-between steps, and a grain of about one 8-bit step, which a browser that shows 8 bits needs to hide them. Below quality 94 the grain is lost and the wall falls into plates.
import { createRequire } from 'module'; import path from 'path'; import fs from 'fs'
const sharp = createRequire(path.resolve(process.env.STUDIO_NODE || '.', 'package.json'))('sharp'), [src, out, only] = process.argv.slice(2), Q = +(process.env.LAMP_Q || 94), GRAIN = +(process.env.LAMP_GRAIN || 1.6)
fs.mkdirSync(out, { recursive: true })
let seed = 20261230; const rnd = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 2 ** 32)
async function grained(name, w) {
  const h = (w * 5) / 8, { data } = await sharp(`${src}/lamp-${name}.png`).removeAlpha().resize(w, h, { kernel: 'lanczos3' }).toColourspace('rgb16').raw({ depth: 'ushort' }).toBuffer({ resolveWithObject: true })
  const a = new Uint16Array(data.buffer, data.byteOffset, data.length / 2); seed = 20261230 + w // the same grain on and off: the fade does not crawl
  for (let i = 0; i < a.length; i += 3) { const g = (rnd() - rnd()) * 257 * GRAIN; for (let k = 0; k < 3; k++) a[i + k] = Math.max(0, Math.min(65535, a[i + k] + g * .8 + (rnd() - rnd()) * 257 * .35 * GRAIN)) }
  return () => sharp(a, { raw: { width: w, height: h, channels: 3, premultiplied: false } })
}
await Promise.all(['on', 'off'].flatMap((n) => [1600, 2400, 3200, 3840].filter((w) => !only || w === +only).map(async (w) => {
  const im = await grained(n, w), f = `${out}/lamp-${n}-${w}`
  await im().toColourspace('rgb16').avif({ quality: Q, effort: 5, bitdepth: 10, chromaSubsampling: '4:4:4' }).toFile(`${f}.avif`); console.log(f, 'avif', fs.statSync(`${f}.avif`).size)
  if (w === 2400) { await im().toColourspace('srgb').webp({ quality: 95, effort: 6, smartSubsample: true }).toFile(`${f}.webp`); console.log(f, 'webp', fs.statSync(`${f}.webp`).size) }
})))

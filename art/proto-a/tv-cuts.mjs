// The clips for the television, cut from the supplied originals to its own 4:3 shape, without sound. Only steady shots; every shot has its own frame.
//   node art/proto-a/tv-cuts.mjs [folder with the originals] [only this id]
import { execFile } from 'node:child_process'
import { readdirSync, mkdirSync } from 'node:fs'
import { promisify } from 'node:util'
import { createRequire } from 'node:module'
const sharp = createRequire(import.meta.url)('sharp'), run = promisify(execFile), OUT = 'public/proto-a/tv'
const from = process.argv[2] ?? `${process.env.HOME}/Projects/stoley-assets/stoley-media/clips`, only = process.argv[3]
// number of the original, then its shots: start, end, middle of the frame (from the left or the top, whichever is cut)
export const CUTS = {
  brooklyn: [12, [6.4, 12.7, 0.64]],
  roadrunner: [8, [10.5, 17.6, 0.46]],
  'clubview-wurstkuche-1': [9, [3.5, 7.35, 0.5], [10.95, 13.05, 0.56]],
  daytrip: [3, [6.8, 9.3, 0.42], [15.3, 18.8, 0.52], [11.6, 15, 0.52]],
  pinnacle: [5, [0.2, 4.2, 0.32], [4.8, 9.8, 0.68]],
  echostage: [6, [3.6, 8.5, 0.52]],
  sound: [14, [11.6, 17.8, 0.5]],
  bridge: [2, [6.4, 9.8, 0.43], [10.1, 13.5, 0.45], [13.8, 17.1, 0.43]],
  'clubview-wurstkuche-2': [10, [5.05, 8.65, 0.5], [14.3, 16, 0.5], [16.15, 17.35, 0.5]],
}
mkdirSync(OUT, { recursive: true })
await Promise.all(Object.entries(CUTS).filter(([id]) => !only || id === only).map(async ([id, [n, ...shots]]) => {
  const src = `${from}/${readdirSync(from).find((f) => f.startsWith(`${n}. `))}`
  const crop = (m) => `crop='min(iw,ih*4/3)':'min(ih,iw*3/4)':'max(0,min(iw-ow,iw*${m}-ow/2))':'max(0,min(ih-oh,ih*${m}-oh/2))'`
  const graph = shots.map(([, , m], i) => `[${i}:v]${crop(m)},scale=800:600:flags=lanczos,setsar=1,fps=30,format=yuv420p,setpts=PTS-STARTPTS[s${i}]`).join(';') + ';' + shots.map((_, i) => `[s${i}]`).join('') + `concat=n=${shots.length}:v=1:a=0[v]`
  await run('ffmpeg', ['-v', 'error', '-y', ...shots.flatMap(([a, b]) => ['-ss', a, '-t', (b - a).toFixed(2), '-i', src]), '-filter_complex', graph, '-map', '[v]', '-an', '-map_metadata', '-1', '-c:v', 'libx264', '-preset', 'slow', '-crf', '27', '-maxrate', '1500k', '-bufsize', '3000k', '-g', '60', '-movflags', '+faststart', `${OUT}/${id}.mp4`].map(String))
  const { stdout } = await run('ffmpeg', ['-v', 'error', '-ss', '1', '-i', `${OUT}/${id}.mp4`, '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'], { encoding: 'buffer', maxBuffer: 3e7 })
  await sharp(stdout).webp({ quality: 68, effort: 5 }).toFile(`${OUT}/${id}.webp`)
}))

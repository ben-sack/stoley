// The clips under Shows and on the room's television, cut from the supplied originals as large as those are, without sound, at their own frame rate.
//   node art/studio/shows/cut.mjs [folder with the originals] [only this name]
// The shots are those of art/proto-a/tv-cuts.mjs and art/after-hours/make_poster_media.py, which make the small copies for the live pages.
import { execFile } from 'node:child_process'
import { mkdirSync, readdirSync, statSync } from 'node:fs'
import { homedir } from 'node:os'
import { promisify } from 'node:util'
import { createRequire } from 'node:module'
const sharp = createRequire(import.meta.url)('sharp'), run = promisify(execFile), OUT = 'public/studio/shows'
const from = process.argv[2] ?? homedir() + '/Projects/stoley-assets/stoley-media/clips', only = process.argv[3]
// number of the original, size, then its shots: start, end and, for 4:3, the middle of the frame
const CUTS = {
  brooklyn: [12, 1080, 810, [6.4, 12.7, .64]],
  roadrunner: [8, 1920, 1440, [10.5, 17.6, .46]],
  daytrip: [3, 1080, 810, [6.8, 9.3, .42], [15.3, 18.8, .52], [11.6, 15, .52]],
  pinnacle: [5, 1080, 810, [.2, 4.2, .32], [4.8, 9.8, .68]],
  echostage: [6, 1920, 1440, [3.6, 8.5, .52]],
  sound: [14, 1920, 1440, [11.6, 17.8, .5]],
  bridge: [2, 1080, 810, [6.4, 9.8, .43], [10.1, 13.5, .45], [13.8, 17.1, .43]],
  // upright, in a night's own window
  'brooklyn-full': [12, 1080, 1920, [2.6, 13]],
  'roadrunner-full': [8, 1080, 1920, [10.5, 17.6]],
  'pinnacle-full': [5, 1080, 1350, [24.5, 28.4], [39.4, 42.9], [54.2, 58]],
  'echostage-full': [6, 1080, 1920, [3.6, 8.5]],
  'sound-full': [14, 1080, 1920, [10.4, 20.2]],
  'bridge-full': [2, 1080, 1920, [10, 13.55], [13.7, 17.15], [21.2, 24.8]],
}
// Lamps that flicker are softened as in the small copy.
const calm = 'tmix=frames=3:weights=1 3 1,eq=contrast=0.88:brightness=-0.03,', SOFT = { sound: calm, 'sound-full': calm }
mkdirSync(OUT, { recursive: true })
async function cut([name, [n, w, h, ...shots]]) {
  const src = `${from}/${readdirSync(from).find(f => f.startsWith(n + '. '))}`, file = `${OUT}/${name}`
  const crop = m => m === undefined ? '' : `crop='min(iw,ih*4/3)':'min(ih,iw*3/4)':'max(0,min(iw-ow,iw*${m}-ow/2))':'max(0,min(ih-oh,ih*${m}-oh/2))',`
  const graph = shots.map(([, , m], i) => `[${i}:v:0]${SOFT[name] ?? ''}${crop(m)}scale=${w}:${h}:flags=lanczos:out_color_matrix=bt709:out_range=tv,setsar=1,fps=24000/1001,format=yuv420p10le,setpts=PTS-STARTPTS[s${i}]`).join(';')
    + ';' + shots.map((_, i) => `[s${i}]`).join('') + `concat=n=${shots.length}:v=1:a=0,split[a][b]`
  const common = ['-an', '-map_metadata', '-1', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart']
  await run('ffmpeg', ['-v', 'error', '-y', ...shots.flatMap(([a, b]) => ['-ss', a, '-t', (b - a).toFixed(2), '-i', src]), '-filter_complex', graph,
    '-map', '[a]', '-c:v', 'libsvtav1', '-preset', '5', '-crf', '25', '-g', '96', '-svtav1-params', 'tune=0', ...common, file + '-av1.mp4',
    '-map', '[b]', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'slow', '-crf', '21', '-maxrate', '9000k', '-bufsize', '18000k', '-g', '96', ...common, file + '-h264.mp4'].map(String))
  const { stdout } = await run('ffmpeg', ['-v', 'error', '-i', file + '-h264.mp4', '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'], { encoding: 'buffer', maxBuffer: 6e7 })
  await sharp(stdout).webp({ quality: 78, effort: 5 }).toFile(file + '.webp')
  console.log(name, ...['-av1.mp4', '-h264.mp4', '.webp'].map(x => (statSync(file + x).size / 1e6).toFixed(2)))
}
const jobs = Object.entries(CUTS).filter(([name]) => !only || name === only)
await Promise.all([0, 1].map(async () => { while (jobs.length) await cut(jobs.shift()) }))

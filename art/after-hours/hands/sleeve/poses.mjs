// First step: the two arms in the poses in which their sleeves are settled, for sew.py. node poses.mjs <arm data folder> <work folder>
import fs from 'fs'
import { RUNS, build, data } from './runs.mjs'
import { frames, plain, sewing } from './cloth.mjs'
import { skinned } from './skin.mjs'
const [dir, out] = process.argv.slice(2), { skin } = skinned(dir), change = build(RUNS[0]), cut = sewing(data); fs.mkdirSync(out, { recursive: true })
const s = Array.from({ length: 121 }, (_, i) => -0.05 + i * 0.005), poses = []
for (const [side, name, t] of [['right', 'raised', 4.8], ['right', 'lowered', 9.0], ['left', 'raised', 4.8], ['left', 'lowered', 9.0]]) {
  const pose = plain(change.at(t)[side].bones, side), f = frames(cut, pose, s); fs.writeFileSync(`${out}/${side}-${name}.f32`, skin(change.at(t)[side].bones, side)); poses.push({ side, name, pose, round: f.round, s, rows: f.rows }); console.log(side, name, 'low', f.low, 'round', f.round.toFixed(2), 'twist', f.twist.toFixed(2))
}
fs.writeFileSync(`${out}/poses.json`, JSON.stringify({ L: data.forearm, poses })); fs.copyFileSync(`${dir}/arm.index.bin`, `${out}/index.u32`)

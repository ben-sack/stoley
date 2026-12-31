// The whole change of a record in first person, one pure function of time. The objects and the eyes come from the tracks alone; hands are drawn on top
// when `data` is there. It starts and ends exactly in the states of ritual/timeline.ts: rest(from) and rest(to).
import * as T from './track.mjs'
import * as pov from './pov.mjs'
import arm from './tonearm-pov.json'
import off from './old-record-off-pov.json'
import fetch_ from './sleeve-and-record-out-pov.json'
import down from './record-down-pov.json'
import home from './sleeve-home-pov.json'

const SPIN = [-0.655, 0.8463, -1.7], LEAN = (-8 * Math.PI) / 180, rad = Math.PI / 180
/** in, out: when the first hand can be seen and when the last has gone, in the step's own time. rate: how much faster it plays than it was authored. */
const STEPS = {
  'tonearm-off': { track: arm, plan: pov.ARM, in: 0.36, out: 3.12, rate: 1.48 }, 'old-record-off': { track: off, plan: pov.LIFT, in: 0.36, out: 2.68, rate: 1.36 },
  'sleeve-and-record-out': { track: fetch_, plan: pov.FETCH, in: 0.1, out: 3.84, rate: 1.34 }, 'record-down': { track: down, plan: pov.MOTION, in: 0.05, out: 4.0, rate: 1 },
  'sleeve-home': { track: home, plan: pov.HOME, in: 0.38, out: 2.3, rate: 1.36 }, 'tonearm-on': { track: arm, plan: pov.ARM, in: 0.34, out: 3.1, rate: 1.48 },
}
/** With `carry` the record goes from the sleeve to the platter in one movement, in the picture all the way. The step before it comes to rest `slow` seconds
 *  after `from`, both held up for `beat`; then `takes` seconds to `join`, where record-down has it over the spindle. `aside`: the sleeve's share of that. */
const CARRY = { from: 3.12, slow: 0.34, beat: 0.3, takes: 1.55, join: 1.25, aside: 0.72 }
/** Where a sleeve lives, as in ritual/paths.ts. */
export const shelved = (slotX) => ({ position: [slotX, 1.212, -1.937], rotation: [Math.sin(LEAN / 2), 0, 0, Math.cos(LEAN / 2)], visible: true })
/** from, to: { id, slotX }, where slotX is null for a test pressing; from may be null: an empty platter. needle: the arm's angle if it is on the old record, else null.
 *  play: put the needle down at the end, which the site does only once the music has started. */
export function buildChange({ from, to, needle = null, play = true, carry = false, aspect = 1.6 }, data = null) {
  const names = [...(from && needle !== null ? ['tonearm-off'] : []), ...(from ? ['old-record-off'] : []), ...(to.slotX === null ? [] : ['sleeve-and-record-out']), 'record-down', ...(to.slotX === null ? [] : ['sleeve-home']), ...(play ? ['tonearm-on'] : [])]
  const steps = []; let gone = 0
  let way = null
  for (const name of names) {
    if (carry && name === 'record-down' && to.slotX !== null) {
      const g = steps.at(-1), still = g.start + CARRY.from / g.rate, start = still + CARRY.slow + CARRY.beat, end = start + CARRY.takes, rest = CARRY.from + g.rate * CARRY.slow / 2
      way = { still, start, end, rest, last: fetch_.duration - 0.1 }
      steps.push({ name: 'carry', track: { duration: CARRY.takes }, rate: 1, start, takes: start, hands: data && pov.createCarry(data, g.hands, { gone: CARRY.aside * 0.72, there: 0.95 }) })
      steps.push({ name, ...STEPS[name], start: end - CARRY.join, takes: end, hands: data && pov.createPov(data, down, pov.MOTION, { slotX: to.slotX, aspect }) }); gone = end - CARRY.join + STEPS[name].out
      continue
    }
    const s = STEPS[name], start = Math.max(steps.length ? steps.at(-1).start : 0, gone - s.in / s.rate), how = name === 'tonearm-off' ? { reverse: true, needle } : name === 'tonearm-on' ? {} : { slotX: to.slotX, aspect }
    steps.push({ name, ...s, start, takes: gone, hands: data && pov.createPov(data, s.track, s.plan, how) }); gone = start + s.out / s.rate
  }
  const duration = gone + 0.05, local = (s, t) => (s.name === 'sleeve-and-record-out' ? fetched(s, t) : (t - s.start) * s.rate), find = (n) => steps.find((s) => s.name === n), beats = steps.map((s) => ({ name: 'pov-' + s.name, start: +s.start.toFixed(3), duration: +(s.track.duration / s.rate).toFixed(3) }))
  // the time of the step with the sleeve: as authored until the record is out, then to rest, and on while the sleeve is put down
  function fetched(s, t) {
    if (!way || t <= way.still) return (t - s.start) * s.rate
    const x = Math.min(1, (t - way.still) / CARRY.slow), k = Math.min(1, Math.max(0, (t - way.start) / (CARRY.takes * CARRY.aside)))
    return CARRY.from + s.rate * CARRY.slow * (x - x * x / 2) + (way.last - way.rest) * k * k * (3 - 2 * k)
  }
  const share = (t) => (t - way.start) / CARRY.takes, bring = (t) => pov.carried(T.sleeveAt(fetch_, way.rest, to.slotX).record, T.recordAt(down, CARRY.join), share(t))
  function nodes(t) {
    const out = {}, seated = { position: [0, 0, 0], rotation: [0, 0, 0, 1], visible: true }, before = find('tonearm-off'), after = find('tonearm-on'), lift = find('old-record-off'), get = find('sleeve-and-record-out'), lay = find('record-down'), put = find('sleeve-home')
    // the tonearm
    if (after && t >= after.start) out.arm = T.armAt(arm, local(after, t), pov.NEEDLE.outer); else if (before) out.arm = T.armAt(arm, arm.duration - Math.max(0, local(before, t)), needle); else out.arm = { x: 0, y: 0 }
    // the old record: off the platter, out of the picture, and from there in its own sleeve on the shelf, where nobody sees it
    if (from) {
      const l = local(lift, t), inside = from.slotX === null ? { position: [-0.1 - SPIN[0], 0.18 - SPIN[1], -1.34 - SPIN[2]], rotation: [Math.SQRT1_2, 0, 0, Math.SQRT1_2] } : { position: [from.slotX - SPIN[0], 1.212 + 0.1575 * Math.cos(LEAN) - SPIN[1], -1.937 + 0.1575 * Math.sin(LEAN) - SPIN[2]], rotation: [Math.sin(Math.PI / 4 + LEAN / 2), 0, 0, Math.cos(Math.PI / 4 + LEAN / 2)] }
      out['record_' + from.id] = l >= off.duration || t >= duration ? { ...inside, visible: false } : { ...T.recordAt(off, l), visible: true }
      if (from.slotX !== null) out['sleeve_' + from.id] = shelved(from.slotX)
    }
    // the new one and its sleeve
    const d = local(lay, t); let sleeve = null, record = { ...seated, visible: false }
    if (get) { const s = T.sleeveAt(fetch_, Math.max(0, local(get, t)), to.slotX); sleeve = s.sleeve; record = s.record }
    if (way && t < way.start) record = { ...pov.carried(record, record, 0), visible: record.visible }
    if (way && t >= way.start && t < way.end) record = { ...bring(t), visible: true }
    if (way ? t >= way.end : d >= 0) record = { ...T.recordAt(down, d), visible: true }
    if (put && t >= put.start) sleeve = T.sleeveAt(home, local(put, t), to.slotX).sleeve
    if (t >= duration) { record = seated; if (get) sleeve = shelved(to.slotX) }
    out['record_' + to.id] = record; if (sleeve) out['sleeve_' + to.id] = { ...sleeve, visible: true }
    return out
  }
  function eyes(t) {
    const w = { shelf: [0], hold: [0], step: 1 }
    for (const s of steps) if (s.track.shelf) { const i = Math.min(s.track.shelf.length - 1, Math.max(0, local(s, t) / s.track.step)), a = Math.floor(i), b = Math.min(a + 1, s.track.shelf.length - 1), mix = (x) => x[a] + (x[b] - x[a]) * (i - a); w.shelf[0] += mix(s.track.shelf); w.hold[0] += mix(s.track.hold) }
    return T.eyesAt({ step: 1, shelf: [w.shelf[0], w.shelf[0]], hold: [w.hold[0], w.hold[0]] }, 0, aspect, to.slotX ?? 0, pov.povCamera(aspect))
  }
  function at(time) {
    const t = Math.min(duration, Math.max(0, time)), out = { time: t, nodes: nodes(t), eyes: eyes(t), left: null, right: null, step: null }
    if (data && t < duration) {
      // a step has the hands from the moment the ones before it have left the picture
      const s = steps.findLast((x) => t >= x.takes) ?? steps[0], l = local(s, t), f = s.name === 'carry' ? s.hands.at(share(t), bring(t), local(find('sleeve-and-record-out'), t), out.eyes.position) : l > 0 && l < s.track.duration ? s.hands.at(l) : null
      out.step = s.name; if (f && f.visible !== false) { out.left = f.left ?? null; out.right = f.right ?? null; out.held = f.held }
    }
    return out
  }
  return { at, duration, beats, carry: way && { start: way.start, takes: CARRY.takes }, steps: steps.map(({ name, start, takes, rate }) => ({ name, start, takes, rate })) }
}
/** With `carry` the new record lies turned by this much: start its own angle there. */
export const LAID = -pov.TURN
/** Only the last step, for a record that already lies there: the needle goes down when the visitor presses Play. Starts where the hand comes into the picture.
 *  `down` is when the needle is on the record. Same shape as buildChange(). */
export function buildNeedle({ aspect = 1.6 } = {}, data = null) {
  const s = STEPS['tonearm-on'], hands = data && pov.createPov(data, s.track, s.plan, {}), duration = (s.out - s.in) / s.rate + 0.05, local = (t) => s.in + t * s.rate, lower = arm.beats.find((b) => b.name === 'pov-arm-lower'), eyes = T.eyesAt({ step: 1 }, 0, aspect, 0, pov.povCamera(aspect))
  function at(time) {
    const t = Math.min(duration, Math.max(0, time)), f = hands && t < duration ? hands.at(local(t)) : null, seen = f && f.visible !== false
    return { time: t, nodes: { arm: t < duration ? T.armAt(arm, local(t), pov.NEEDLE.outer) : { x: 0, y: pov.NEEDLE.outer } }, eyes, left: null, right: seen ? f.right ?? null : null, step: 'tonearm-on' }
  }
  return { at, duration, down: (lower.start + lower.duration - s.in) / s.rate, beats: [{ name: 'pov-tonearm-on', start: 0, duration }], steps: [{ name: 'tonearm-on', start: -s.in / s.rate, takes: 0, rate: s.rate }] }
}
/** The way back: the visitor presses Stop, the hand lifts the needle where it is and puts the arm on its rest. `up` is when it leaves the record. */
export function buildLift({ needle, aspect = 1.6 }, data = null) {
  const s = STEPS['tonearm-off'], hands = data && pov.createPov(data, s.track, s.plan, { reverse: true, needle }), duration = (s.out - s.in) / s.rate + 0.05, local = (t) => s.in + t * s.rate, lower = arm.beats.find((b) => b.name === 'pov-arm-lower'), eyes = T.eyesAt({ step: 1 }, 0, aspect, 0, pov.povCamera(aspect))
  function at(time) {
    const t = Math.min(duration, Math.max(0, time)), f = hands && t < duration ? hands.at(local(t)) : null, seen = f && f.visible !== false
    return { time: t, nodes: { arm: t < duration ? T.armAt(arm, arm.duration - local(t), needle) : { x: 0, y: 0 } }, eyes, left: null, right: seen ? f.right ?? null : null, step: 'tonearm-off' }
  }
  return { at, duration, up: (arm.duration - lower.start - lower.duration - s.in) / s.rate, beats: [{ name: 'pov-tonearm-off', start: 0, duration }], steps: [{ name: 'tonearm-off', start: -s.in / s.rate, takes: 0, rate: s.rate }] }
}

// The record changes that the sleeve is judged on, as plain bones and objects. Used by poses.mjs and check.mjs.
import fs from 'fs'
import { register } from 'module'
register('data:text/javascript,' + encodeURIComponent("export async function load(u,c,n){ if(u.endsWith('.json')) return {format:'module',shortCircuit:true,source:'export default '+(await import('fs')).readFileSync(new URL(u),'utf8')}; return n(u,c)}"))
const { buildChange } = await import('../pov/change.mjs')
export const data = JSON.parse(fs.readFileSync(new URL('../../../../public/after-hours/hands/pov.json', import.meta.url)))
const SLOT = { kilimanjaro: -1.19, annie: -0.845, 'seeking-pleasure': -0.5, 'push-that': -0.155, yesu: 0.19 }, id = (n) => ({ id: n, slotX: SLOT[n] ?? null })
/** The needle is on the old record, so all six steps are played. */
export const RUNS = [[1.6, 'annie', 'push-that'], [1.6, 'annie', 'kilimanjaro'], [1.6, 'annie', 'yesu'], [390 / 844, 'annie', 'push-that'], [390 / 844, 'annie', 'kilimanjaro'], [390 / 844, 'annie', 'yesu'], [1.6, 'test-loop-a', 'push-that'], [21 / 9, 'annie', 'push-that'], [844 / 390, 'annie', 'kilimanjaro']]
export const build = ([aspect, from, to]) => ({ aspect, from, to, slots: SLOT, ...buildChange({ from: id(from), to: id(to), needle: -0.75, aspect }, data) })

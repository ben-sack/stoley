// Before launch, not part of the build: lists every date and credit in the poster panels that is still a placeholder, and fails while there are any.
// From the repo root, Node 22.18 or newer:  node lib/after-hours/posters/check-placeholders.mjs
import { POSTERS } from './content.ts'

const open = []
const walk = (value, path) => {
  if (!value || typeof value !== 'object') return
  if ('toCome' in value) open.push([path, value.toCome])
  else for (const [k, v] of Object.entries(value)) walk(v, path ? `${path}.${k}` : k)
}
walk(POSTERS, '')
for (const [path, words] of open) console.log(`${path.padEnd(20)} ${words}`)
console.log(open.length ? `${open.length} placeholders are still open in lib/after-hours/posters/content.ts` : 'No placeholders are left in the poster panels')
process.exitCode = open.length ? 1 : 0

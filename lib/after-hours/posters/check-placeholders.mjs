// Before launch, list missing dates and credits in the poster panels and books.
// From the repo root, Node 22.18 or newer:  node lib/after-hours/posters/check-placeholders.mjs
import { POSTERS } from './content.ts'
import { credit } from '../books/content.ts'

const open = []
const walk = (value, path) => {
  if (!value || typeof value !== 'object') return
  if ('toCome' in value) open.push([path, value.toCome])
  else for (const [k, v] of Object.entries(value)) walk(v, path ? `${path}.${k}` : k)
}
walk(POSTERS, 'posters')
walk(credit, 'books.credit')
for (const [path, words] of open) console.log(`${path.padEnd(20)} ${words}`)
console.log(open.length ? `${open.length} placeholders remain in the poster and book content files` : 'No placeholders remain in posters or books')
process.exitCode = open.length ? 1 : 0

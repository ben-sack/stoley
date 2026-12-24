import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, statSync } from 'node:fs'
import { POSTERS } from '../posters/content'
import { releases, road } from './content'
import { photos } from './photos'
import { spread, swipe, turn } from './pages'

test('each photograph has the supplied caption, a description, a web copy and a thumbnail', () => {
  const boston = 'Roadrunner, Boston, FISHER Tour'
  const daytrip = 'DayTrip In the Park with SIDEPIECE & LOVRA, Los Angeles'
  assert.deepEqual(road.map(p => [p.id, p.caption]), [
    ['boston-1', boston], ['boston-2', boston], ['daytrip-1', daytrip], ['daytrip-2', daytrip],
    ['exchange-1', 'Night Trip, Exchange LA'], ['cruise-1', 'Friendship Cruise Festival, Miami to Belize'],
  ])
  for (const p of photos) {
    assert.ok(p.alt.length && p.alt !== p.caption)
    const size = statSync('public' + p.thumb).size
    assert.ok(size > 0 && size < statSync('public' + p.src).size)
  }
})

test('all eight poster photos appear once, grouped by venue and retaining their original captions', () => {
  const prints = Object.values(POSTERS).flatMap(p => p.media).filter(m => m.kind === 'photo')
  assert.equal(photos.length, 14)
  assert.equal(new Set(photos.map(p => p.src)).size, 14)
  assert.deepEqual(photos.map(p => p.src.split('/').pop()!.split('-')[0]),
    ['boston', 'boston', 'daytrip', 'daytrip', 'sound', 'sound', 'sound', 'exchange',
      'brooklyn', 'brooklyn', 'pinnacle', 'pinnacle', 'london', 'cruise'])
  for (const m of prints) {
    const p = photos.find(p => p.src === m.src)!
    assert.deepEqual([p.caption, p.alt, p.thumb], [m.caption, m.alt, m.thumb])
  }
})

test('releases follow the roadmap in order, with individual links and only supplied artwork', () => {
  const table = readFileSync('docs/after-hours/roadmap.md', 'utf8').split('## Releases')[1]
  const rows = table.split('\n').filter(line => /^\| \d+ \|/.test(line))
  assert.equal(releases.length, 15)
  assert.equal(rows.length, releases.length)
  assert.equal(new Set(releases.map(r => r.href)).size, releases.length)
  rows.forEach((line, i) => {
    const [, title, year, type, label, link, local] = line.slice(2).split(' | ')
    const r = releases[i]
    assert.deepEqual([r.title, String(r.year), r.type, r.label, `[${r.site}](${r.href})`],
      [title, year, type, label.split(' (Ben')[0], link])
    if (title === 'Twilight Zone') assert.equal(r.cover, '/after-hours/books/twilight-zone.webp')
    else if (local.startsWith('**No**')) assert.equal(r.cover, undefined)
    else assert.equal(r.cover, '/covers/' + title.toLowerCase().replace(/!/g, '').replace(/ /g, '-') + '.jpg')
    if (r.cover) assert.ok(statSync('public' + r.cover).size)
  })
})

test('a book can be read both ways, without turning past either end or losing an odd last page', () => {
  for (const length of [photos.length, releases.length]) for (const width of [1, 2] as const) {
    const seen: number[] = []
    let page = 0
    for (let i = 0; i < length; i++) {
      const s = spread(page, width, length)
      assert.equal(s.previous, page !== 0)
      for (let n = s.first; n <= s.last; n++) seen.push(n)
      const after = turn(page, width, length, 1)
      if (!s.next) { assert.equal(after, page); break }
      assert.equal(turn(after, width, length, -1), page)
      page = after
    }
    assert.deepEqual(seen, Array.from({ length }, (_, i) => i))
    assert.equal(turn(0, width, length, -1), 0)
  }
})

test('a spread contains the current phone page after rotating, then advances by a spread', () => {
  assert.deepEqual(spread(3, 2, 6), { first: 2, last: 3, previous: true, next: true })
  assert.equal(turn(3, 2, 6, 1), 4)
  assert.equal(turn(3, 2, 6, -1), 0)
  assert.equal(turn(5, 2, 6, 1), 5)
})

test('a swipe turns one page in its direction, ignoring taps and vertical swipes', () => {
  assert.equal(swipe(-60, 2), 1)
  assert.equal(swipe(40, -20), -1)
  assert.equal(swipe(-8, 1), null)
  assert.equal(swipe(50, -60), null)
})

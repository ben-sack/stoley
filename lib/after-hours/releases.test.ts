import { test } from 'node:test'
import assert from 'node:assert/strict'
import { releases } from '../releases'

test('labels as Ben gave them (docs/after-hours/roadmap.md, Releases)', () => {
  const label = (id: string) => releases.find((r) => r.id === id)?.label
  assert.equal(label('seeking-pleasure'), "Insomniac's In / Rotation"); assert.equal(label('annie'), 'ClubView Records')
  assert.equal(releases.length, 13)
})

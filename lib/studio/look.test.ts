import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createLook, enters, reach, EDGE } from './look'
import type { View } from '../after-hours/scene-manifest'

const { cameras } = JSON.parse(readFileSync('public/studio/scene.json', 'utf8'))
const yaw = (v: View) => Math.atan2(v.target[0] - v.position[0], v.position[2] - v.target[2])

test('dragging never shows more bare wall than the view one came to', () => {
  const to = (v: View, [x, z]: number[]) => Math.atan2(x - v.position[0], v.position[2] - z)
  for (const [shape, aspect] of [['wide', 1.6], ['tall', .46]] as const) for (const id of [null, 'photo', 'computer', 'notebook', 'tv', 'console', 'keys', 'pads'] as const) {
    const look = createLook(cameras)
    look.step(.016, shape, aspect, false)
    look.visit(id)
    let first!: number
    for (const way of [0, -9, 18]) {
      look.drag(way, 0)
      let view!: View
      for (let i = 0; i < 200; i++) view = look.step(.03, shape, aspect, false).view
      const half = Math.atan(Math.tan(view.fov * Math.PI / 360) * aspect), now = yaw(view)
      if (!way) first = now
      assert.ok(now <= Math.max(first, to(view, EDGE.right) - half) + 1e-6, shape + ' ' + id)
      assert.ok(now >= Math.min(first, to(view, EDGE.left) + half) - 1e-6, shape + ' ' + id)
    }
  }
})

test('the gaze points at the nearest thing and a visit ends where its picture is', () => {
  const look = createLook(cameras)
  const { view } = look.step(.016, 'wide', 1.6, false)
  for (const s of look.all) {
    const middle = s.box[0].map((n, i) => (n + s.box[1][i]) / 2 - view.position[i]) as [number, number, number]
    assert.equal(look.hit([...view.position], middle), s.id)
    look.visit(s.id)
    let last = look.step(.03, 'wide', 1.6, false)
    for (let i = 0; i < 200; i++) last = look.step(.03, 'wide', 1.6, false)
    assert.equal(last.moving, false)
    s.view.wide.position.forEach((n, i) => assert.ok(Math.abs(n - last.view.position[i]) < 1e-6))
    look.visit(null)
  }
})

test('he stays on the free part of the floor', () => {
  const look = createLook(cameras)
  look.step(.016, 'wide', 1.6, false)
  look.walk(5, -9)
  let view!: View
  for (let i = 0; i < 300; i++) view = look.step(.03, 'wide', 1.6, false).view
  assert.ok(view.position[0] <= .2 && view.position[2] >= -.95)
  assert.equal(enters([0, 0, 0], [0, 0, -1], [[-1, -1, 1], [1, 1, 2]]), undefined)
})

test('wherever he walks, both ends of the picture stay in the room', () => {
  for (const aspect of [1.6, 1.33]) for (const x of [-1.9, -.5, .2]) for (const z of [-.95, .3, 1.6]) for (const way of [-9, 0, 9]) {
    const look = createLook(cameras)
    look.step(.016, 'wide', aspect, false)
    look.drag(way, 0)
    for (let i = 0; i < 100; i++) look.step(.03, 'wide', aspect, false)
    look.walk(x, z)
    let view!: View
    for (let i = 0; i < 400; i++) view = look.step(.03, 'wide', aspect, false).view
    const [left, right] = reach(view.position, view.fov, aspect), now = yaw(view)
    assert.ok(now >= left - 1e-3 && now <= right + 1e-3, [aspect, x, z, way, now, left, right].join(' '))
  }
})

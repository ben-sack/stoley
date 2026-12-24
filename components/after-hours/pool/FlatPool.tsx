'use client'

import { useCallback, useRef, type PointerEvent } from 'react'
import { corner, cue, cushion, halfLength as l, halfWidth as w,
  pocket, pockets, Point, radius, side, table } from '@/lib/after-hours/pool/table'
import type { PoolGame } from '@/lib/after-hours/pool/game'
import { objectTip } from '@/lib/after-hours/pool/guide'
import { sampleDrop } from '@/lib/after-hours/pool/drop'
import { step } from '@/lib/after-hours/pool/physics'
import { colorOf, PoolProps, usePoolDriver } from './driver'
import styles from './pool.module.css'

function layout(width: number, height: number) {
  const wide = width > height
  const scale = Math.min((wide ? width : height) / table.outerLength,
    (wide ? height : width) / table.outerWidth) * 0.95
  return { wide, scale }
}

function draw(canvas: HTMLCanvasElement, game: PoolGame) {
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  const dpr = Math.min(2, window.devicePixelRatio)
  const width = Math.round(canvas.clientWidth * dpr), height = Math.round(canvas.clientHeight * dpr)
  if (!width || !height) return
  if (width !== canvas.width || height !== canvas.height) {
    canvas.width = width
    canvas.height = height
  }
  const { wide, scale } = layout(width, height)
  ctx.resetTransform()
  ctx.clearRect(0, 0, width, height)
  ctx.translate(width / 2, height / 2)
  if (wide) ctx.rotate(Math.PI / 2)
  ctx.scale(scale, scale)
  function disc(x: number, z: number, r: number, color: string) {
    ctx!.fillStyle = color
    ctx!.beginPath()
    ctx!.arc(x, z, r, 0, 2 * Math.PI)
    ctx!.fill()
  }
  const depth = cushion.depth
  ctx.fillStyle = '#70452b'
  ctx.beginPath()
  ctx.roundRect(-table.outerWidth / 2, -table.outerLength / 2, table.outerWidth, table.outerLength, depth)
  ctx.fill()
  ctx.fillStyle = '#185548'
  ctx.fillRect(-w - depth, -l - depth, 2 * (w + depth), 2 * (l + depth))
  ctx.fillStyle = '#29715e'
  for (const s of [-1, 1]) {
    ctx.fillRect(-w + corner, s * l, 2 * (w - corner), s * depth)
    for (const t of [-1, 1]) ctx.fillRect(s * w, t * side, s * depth, t * (l - side - corner))
  }
  for (const { x, z } of pockets) disc(x, z, pocket.dropRadius, '#110f0d')
  const b = game.balls[0]
  if (!game.busy && !game.cleared) {
    const { end, object, trail } = game.guide()
    const line = (a: Point, b: Point, color: string, ring: boolean) => {
      ctx.strokeStyle = color
      ctx.lineWidth = Math.max(1.5 * dpr / scale, 0.004)
      ctx.beginPath()
      ctx.moveTo(a.x, a.z)
      ctx.lineTo(b.x, b.z)
      ctx.stroke()
      if (ring) {
        ctx.beginPath()
        ctx.arc(b.x, b.z, radius, 0, 2 * Math.PI)
        ctx.stroke()
      }
    }
    line(b, end, '#fff3d5cc', true)
    if (object) line(object.start, objectTip(object), '#ffb24a', false)
    for (const p of trail) disc(p.x, p.z, Math.max(1.25 * dpr / scale, 0.005), '#fff3d5cc')
  }
  const node = game.frame.nodes.pool_cue
  if (!game.cleared && node.visible && node.position) {
    ctx.save()
    ctx.translate(node.position[0], node.position[2])
    ctx.rotate(game.aim.angle)
    ctx.fillStyle = '#edc48a'
    ctx.beginPath()
    ctx.moveTo(-cue.tipDiameter / 2, 0)
    ctx.lineTo(cue.tipDiameter / 2, 0)
    ctx.lineTo(cue.buttDiameter / 2, cue.length)
    ctx.lineTo(-cue.buttDiameter / 2, cue.length)
    ctx.fill()
    ctx.restore()
  }
  for (const a of game.balls) {
    if (a.drop) {
      const drop = sampleDrop(a.drop, step)
      disc(drop.x, drop.z, radius * drop.scale, colorOf(a.id))
      continue
    }
    if (a.down) continue
    disc(a.x, a.z, radius, colorOf(a.id))
    if (a.id > 8) {
      ctx.save()
      ctx.clip()
      ctx.fillStyle = '#fff6de'
      ctx.fillRect(a.x - radius, a.z - radius, 2 * radius, radius * 0.42)
      ctx.fillRect(a.x - radius, a.z + radius * 0.58, 2 * radius, radius * 0.42)
      ctx.restore()
    }
    if (a.id) {
      ctx.save()
      ctx.translate(a.x, a.z)
      if (wide) ctx.rotate(-Math.PI / 2)
      disc(0, 0, radius * 0.54, '#fff6de')
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillStyle = '#17130f'
      ctx.scale(radius / 100, radius / 100)
      ctx.font = 'bold 80px sans-serif'
      ctx.fillText(String(a.id), 0, 4)
      ctx.restore()
    }
  }
}

export function FlatPool(props: PoolProps) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const element = useCallback(() => canvas.current, [])
  const { game } = props
  const paint = useCallback(() => { if (canvas.current) draw(canvas.current, game) }, [game])
  usePoolDriver(props, element, paint)

  function aim(event: PointerEvent<HTMLCanvasElement>) {
    if (!props.active || !event.isPrimary || game.busy) return
    const rect = event.currentTarget.getBoundingClientRect()
    const { wide, scale } = layout(rect.width, rect.height)
    const x = (event.clientX - rect.left - rect.width / 2) / scale
    const z = (event.clientY - rect.top - rect.height / 2) / scale
    game.pointAt(wide ? { x: z, z: -x } : { x, z })
  }
  return <div className={styles.frame}>
    <canvas ref={canvas} className={styles.table} aria-label="Pool table from above"
      onPointerDown={e => {
        if (e.button || !e.isPrimary || game.busy) return
        e.currentTarget.setPointerCapture(e.pointerId)
        aim(e)
      }}
      onPointerMove={e => { if (e.currentTarget.hasPointerCapture(e.pointerId)) aim(e) }} />
  </div>
}

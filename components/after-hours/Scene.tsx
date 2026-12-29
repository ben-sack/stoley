'use client'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { PerformanceMonitor } from '@react-three/drei'
import * as THREE from 'three'
import CameraRig from './CameraRig'
import FreeRig from './FreeRig'
import ZoneLayer, { type ZoneStatus } from './zones/ZoneLayer'
import { NEEDS } from './zones/registry'
import type { ViewName } from '@/lib/after-hours/scene-manifest'
import type { Playback, PlaybackState } from '@/lib/after-hours/playback'
import type { PoolGame } from '@/lib/after-hours/pool/game'
import type { SoundOwner } from '@/lib/after-hours/sound'
import type { Television } from '@/lib/after-hours/tv/player'
import type { EyesRef } from '@/lib/after-hours/zones/types'
import type { FreeHooks, Walker } from '@/lib/after-hours/free/walker'

interface Props {
  view: ViewName; state: PlaybackState; playback: Playback; reduced: boolean; stats: boolean; quality: 'auto' | 'high' | 'low'
  sound: SoundOwner; tv: Television; pool: PoolGame; skips: number
  onView: (v: ViewName) => void; onSelect: (id: string) => void; onReady: () => void; onLost: () => void
  free: boolean; hooks: FreeHooks; onWalker: (w: Walker | null) => void; onMoved: () => void; onWarm: () => void
  onChanging: (c: { skip: () => void } | null) => void
  onWalking: (walking: boolean) => void; onZones: (s: ZoneStatus) => void
}

export default function Scene({ stats, quality, onLost, onWalking, onZones, skips, hooks, onWalker, onMoved, onWarm, ...p }: Props) {
  const [high, setHigh] = useState(quality !== 'low')
  const [ready, setReady] = useState(false)
  const eyes: EyesRef = useRef(null)
  const [zones, setZones] = useState<ZoneStatus>({})
  const { onReady } = p
  const report = useCallback((s: ZoneStatus) => { setZones(s); onZones(s) }, [onZones])
  const [start] = useState(p.view), settled = (s?: string) => s === 'ready' || s === 'error'
  const need = NEEDS[p.view], wait = !!need && zones[need] !== 'ready' && zones[need] !== 'error'
  const done = useCallback(() => { setReady(true); onReady() }, [onReady])
  return (
    <Canvas
      aria-hidden
      shadows
      dpr={high ? [1, 2] : [1, 1.25]}
      gl={{ antialias: true, powerPreference: 'high-performance', toneMapping: THREE.AgXToneMapping, toneMappingExposure: 1.45 }}
      camera={{ near: 0.05, far: 16, fov: 37, position: [0.5, 1.52, 2.75] }}
      onCreated={({ scene }) => { scene.background = new THREE.Color('#050403') }}
    >
      {ready && quality === 'auto' && <PerformanceMonitor bounds={() => [40, 58]} flipflops={1} onDecline={() => setHigh(false)} />}
      <ContextLoss onLost={onLost} />
      {p.free
        ? <FreeRig reduced={p.reduced} open={ready && settled(zones.lounge) && settled(zones.pool)} lost={zones.beyond === 'error'} zones={Object.values(zones).filter((s) => s === 'ready').length} start={start} playback={p.playback} hooks={hooks} eyes={eyes} stats={stats} onWalker={onWalker} onMoved={onMoved} onWarm={onWarm} />
        : <CameraRig view={p.view} reduced={p.reduced} wait={wait} skips={skips} onWalking={onWalking} />}
      <ZoneLayer {...p} eyes={eyes} high={high} debug={stats} everything={p.free && ready} onReady={done} onZones={report} />
      {stats && <Stats high={high} />}
    </Canvas>
  )
}

/** Tells the page when the graphics card drops the room. Only while the room is mounted: React Three Fiber itself throws the context away half a
 *  second after the canvas goes, and that is the visitor leaving, not a fault. */
function ContextLoss({ onLost }: { onLost: () => void }) {
  const canvas = useThree((s) => s.gl.domElement)
  useEffect(() => {
    const lost = (e: Event) => { e.preventDefault(); onLost() }
    canvas.addEventListener('webglcontextlost', lost)
    return () => canvas.removeEventListener('webglcontextlost', lost)
  }, [canvas, onLost])
  return null
}

/** ?stats=1 only. Real frame intervals from the running page. */
function Stats({ high }: { high: boolean }) {
  const gl = useThree((s) => s.gl)
  const camera = useThree((s) => s.camera)
  const scene = useThree((s) => s.scene)
  const box = useRef<HTMLPreElement | null>(null)
  const f = useRef<number[]>([]).current
  useEffect(() => {
    const el = document.createElement('pre')
    el.style.cssText = 'position:fixed;top:8px;right:8px;z-index:60;pointer-events:none;margin:0;padding:8px;font:11px monospace;color:#e8d9bd;background:#000a'
    document.body.appendChild(el); box.current = el
    const report = () => {
      const s = [...f].sort((a, b) => a - b)
      if (!s.length) return
      const at = (q: number) => +(1000 / s[Math.min(s.length - 1, Math.floor(s.length * q))]).toFixed(1)
      const out = { frames: s.length, medianFps: at(0.5), low1Fps: at(0.99), calls: gl.info.render.calls, triangles: gl.info.render.triangles, textures: gl.info.memory.textures, dpr: gl.getPixelRatio(), tier: high ? 'high' : 'low' }
      ;(window as unknown as Record<string, unknown>).__afterHoursStats = out
      el.textContent = Object.entries(out).map(([k, v]) => `${k} ${v}`).join('\n')
    }
    const t = setInterval(report, 500)
    return () => { clearInterval(t); el.remove() }
  }, [f, gl, high])
  useEffect(() => {
    const w = window as unknown as Record<string, unknown>
    w.__afterHoursCamera = () => camera.position.toArray()
    // where a node is on the page, for tests that click on it
    w.__afterHoursPoint = (name: string) => {
      const v = scene.getObjectByName(name)!.getWorldPosition(new THREE.Vector3()).project(camera), b = gl.domElement.getBoundingClientRect()
      return [b.left + ((v.x + 1) / 2) * b.width, b.top + ((1 - v.y) / 2) * b.height]
    }
    return () => { delete w.__afterHoursCamera; delete w.__afterHoursPoint }
  }, [camera, gl, scene])
  useFrame((_, dt) => { f.push(dt * 1000); if (f.length > 600) f.shift() })
  return null
}

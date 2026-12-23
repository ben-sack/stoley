'use client'
import { Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { PerformanceMonitor } from '@react-three/drei'
import * as THREE from 'three'
import CameraRig from './CameraRig'
import ListeningCorner from './ListeningCorner'
import type { ViewName } from '@/lib/after-hours/scene-manifest'
import type { Playback, PlaybackState } from '@/lib/after-hours/playback'

interface Props {
  view: ViewName; state: PlaybackState; playback: Playback; reduced: boolean; stats: boolean; quality: 'auto' | 'high' | 'low'
  onView: (v: ViewName) => void; onSelect: (id: string) => void; onReady: () => void; onLost: () => void
}

export default function Scene({ stats, quality, onLost, ...p }: Props) {
  const [high, setHigh] = useState(quality !== 'low')
  const [ready, setReady] = useState(false)
  const { onReady } = p
  const done = useCallback(() => { setReady(true); onReady() }, [onReady])
  return (
    <Canvas
      aria-hidden
      shadows
      dpr={high ? [1, 2] : [1, 1.25]}
      gl={{ antialias: true, powerPreference: 'high-performance', toneMapping: THREE.AgXToneMapping, toneMappingExposure: 1.45 }}
      camera={{ near: 0.05, far: 14, fov: 37, position: [0.5, 1.52, 2.75] }}
      onCreated={({ gl, scene }) => {
        scene.background = new THREE.Color('#050403')
        gl.domElement.addEventListener('webglcontextlost', (e) => { e.preventDefault(); onLost() })
      }}
    >
      {ready && quality === 'auto' && <PerformanceMonitor bounds={() => [40, 58]} flipflops={1} onDecline={() => setHigh(false)} />}
      <CameraRig view={p.view} reduced={p.reduced} />
      <Suspense fallback={null}><ListeningCorner {...p} high={high} onReady={done} /></Suspense>
      {stats && <Stats high={high} />}
    </Canvas>
  )
}

/** ?stats=1 only. Real frame intervals from the running page. */
function Stats({ high }: { high: boolean }) {
  const gl = useThree((s) => s.gl)
  const box = useRef<HTMLPreElement | null>(null)
  const f = useRef<number[]>([]).current
  useEffect(() => {
    const el = document.createElement('pre')
    el.style.cssText = 'position:fixed;top:8px;right:8px;z-index:60;margin:0;padding:8px;font:11px monospace;color:#e8d9bd;background:#000a'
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
  useFrame((_, dt) => { f.push(dt * 1000); if (f.length > 600) f.shift() })
  return null
}

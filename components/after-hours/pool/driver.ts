import { useEffect } from 'react'
import type { PoolGame } from '@/lib/after-hours/pool/game'

export type PoolProps = { game: PoolGame; active: boolean; reduced?: boolean }
export const colors = ['#fff6de', '#ecaf18', '#275eb6', '#d53422', '#6e408f', '#ed6925', '#1c7852', '#8f2424', '#19171a']
export const colorOf = (id: number) => colors[id > 8 ? id - 8 : id]

// Exactly one mounted view drives the game. Sleep between shots and on tab,
// intersection or room changes. Restart the clock without catching up.
export function usePoolDriver({ game, active, reduced }: PoolProps,
  element: () => HTMLElement | null, draw: () => void) {
  useEffect(() => {
    const target = element()
    if (!target) return
    let intersecting = false, visible = false, request = 0, last = 0
    const motion = matchMedia('(prefers-reduced-motion: reduce)')
    const paint = () => {
      if (!visible) return
      draw()
      if (!request && game.busy && game.player.get().status !== 'held') {
        last = performance.now()
        request = requestAnimationFrame(frame)
      }
    }
    function frame(now: number) {
      game.advance(Math.max(0, now - last) / 1000)
      request = 0
      paint()
      last = now
    }
    function sync() {
      visible = active && intersecting && !document.hidden
      game.setVisible(visible)
      game.setReduced(reduced ?? motion.matches)
      if (!visible) {
        cancelAnimationFrame(request)
        request = 0
      } else paint()
    }
    const observer = new IntersectionObserver(([entry]) => {
      intersecting = entry.isIntersecting
      sync()
    })
    observer.observe(target)
    const resize = new ResizeObserver(paint)
    resize.observe(target)
    const unsubscribe = game.subscribe(paint)
    const unsubscribeCue = game.player.subscribe(() => {
      if (!request) paint()
    })
    motion.addEventListener('change', sync)
    document.addEventListener('visibilitychange', sync)
    sync()
    return () => {
      game.setVisible(false)
      cancelAnimationFrame(request)
      unsubscribe()
      unsubscribeCue()
      observer.disconnect()
      resize.disconnect()
      motion.removeEventListener('change', sync)
      document.removeEventListener('visibilitychange', sync)
    }
  }, [active, draw, element, game, reduced])
}

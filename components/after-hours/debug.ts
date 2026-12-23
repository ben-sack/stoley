import { useLayoutEffect } from 'react'

/** ?stats=1 only: puts a timeline player on window.__afterHoursTimeline while its view is open, and gives the slot back afterwards. */
export function useTimelineSlot(player: unknown, on: boolean) {
  useLayoutEffect(() => {
    if (!on || !new URLSearchParams(window.location.search).has('stats')) return
    const w = window as Window & { __afterHoursTimeline?: unknown }, before = w.__afterHoursTimeline
    w.__afterHoursTimeline = player
    return () => { if (w.__afterHoursTimeline === player) w.__afterHoursTimeline = before }
  }, [player, on])
}

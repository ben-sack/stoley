import { useLayoutEffect, type RefObject } from 'react'
import type { Television } from '../../../lib/after-hours/tv/player'

/** Tells the set whether somebody can see its screen: `on`, the tab is showing and, on a page that scrolls, the element is in the window.
 *  Call it before mounting the set, so that nothing loads for a screen nobody looks at. A null `tv` does nothing. */
export function useSeen(tv: Television | null, on: boolean, element?: RefObject<Element>) {
  useLayoutEffect(() => {
    if (!tv) return
    let inside = !element
    const update = () => tv.setSeen(on && inside && !document.hidden)
    const watch = element?.current ? new IntersectionObserver(([e]) => { inside = e.isIntersecting; update() }) : null
    if (element?.current) watch?.observe(element.current)
    update()
    document.addEventListener('visibilitychange', update)
    return () => { watch?.disconnect(); document.removeEventListener('visibilitychange', update) }
  }, [tv, on, element])
}

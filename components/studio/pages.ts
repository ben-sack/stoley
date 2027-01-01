const input = 'input, dialog'

// One gesture, one scene. The page still really scrolls, so links, the back
// button and the scroll path keep working; only the way there is ours. CSS
// snapping holds the stops when the finger isn't on the film.
export function pages(root: HTMLElement, busy: () => boolean) {
  const html = document.documentElement
  const calm = matchMedia('(prefers-reduced-motion: reduce)')
  const marks = Array.from(document.querySelectorAll<HTMLElement>('#top, .stop, #music, #keys, #make, #look, .road'))
  const events = new AbortController(), { signal } = events
  let frame = 0, arrived = 0
  // What follows the film scrolls freely. Only its top edge leads back.
  const ours = (way: number) => {
    const past = -marks[marks.length - 1].getBoundingClientRect().top
    return past < -2 || past < 8 && way < 0
  }
  // To the console, back to the chair and out into the room he walks.
  const walking = (a: number, b: number) => {
    const [seat, desk, pads, room] = [1, 3, 4, 5].map(i => marks[i].getBoundingClientRect().top + scrollY)
    const low = Math.min(a, b) + 8, high = Math.max(a, b) - 8
    return low > seat && high < desk || low > pads && high < room
  }
  function go(way: number) {
    const stops = marks.map(m => Math.round(m.getBoundingClientRect().top + scrollY))
    const from = scrollY
    const to = way > 0 ? stops.find(y => y > from + 8) : stops.filter(y => y < from - 8).pop()
    if (to === undefined) return
    html.dataset.snap = 'moving'
    const time = calm.matches ? 1 : walking(from, to) ? 1700 : 950, start = performance.now()
    const step = (now: number) => {
      const t = Math.min(1, Math.max(0, now - start) / time)
      // The path eases every camera move already. A second full ease on top
      // would make the finger wait, so start fast and settle.
      scrollTo({ top: from + (to - from) * (1 - (1 - t) ** 2.4), behavior: 'instant' })
      frame = t < 1 ? requestAnimationFrame(step) : 0
      if (t === 1) { html.dataset.snap = ''; arrived = now }
    }
    frame = requestAnimationFrame(step)
  }

  let touch: { x: number; y: number } | undefined
  const main = root.parentElement!
  main.addEventListener('touchstart', e => {
    const free = e.touches.length === 1 && !e.defaultPrevented && !(e.target as Element).closest(input)
    touch = free ? { x: e.touches[0].clientX, y: e.touches[0].clientY } : undefined
  }, { passive: true, signal })
  main.addEventListener('touchmove', e => {
    if (!touch) return
    const x = e.touches[0].clientX - touch.x, y = e.touches[0].clientY - touch.y
    const upright = Math.abs(y) > Math.abs(x)
    if (upright && !ours(-y)) { touch = undefined; return }
    if (upright && e.cancelable) e.preventDefault()
    if (Math.max(Math.abs(x), Math.abs(y)) < 18) return
    touch = undefined
    if (upright && !frame && !busy()) go(-y)
  }, { passive: false, signal })

  // A trackpad keeps sending, less and less, for a while after the fingers
  // are gone. Wait for a pause or a new push before the next scene. What is
  // left of the push that led out of the film must not run on into Shows.
  let last = 0, size = 0, held = false
  main.addEventListener('wheel', e => {
    const push = Math.abs(e.deltaY), gap = e.timeStamp - last
    // A short gap in a fading push is the page being busy, not a new push.
    const fresh = gap > 400 || gap > 160 && push >= size || push > size * 1.6 + 8
    const tail = held && !fresh && (push < size || push < 12 || e.timeStamp - arrived < 700)
    last = e.timeStamp
    size = push
    held = false
    if (e.ctrlKey || !e.deltaY || !tail && !ours(e.deltaY) || document.querySelector('dialog[open]')) return
    for (let el = e.target as HTMLElement | null; el && el !== main; el = el.parentElement) {
      const room = e.deltaY > 0 ? el.scrollHeight - el.clientHeight - el.scrollTop : el.scrollTop
      if (room > 1 && /auto|scroll/.test(getComputedStyle(el).overflowY)) return
    }
    e.preventDefault()
    held = true
    if (fresh && !frame && !busy()) go(e.deltaY)
  }, { passive: false, signal })

  // The keys that scroll a page go by scene too, unless a control has them.
  document.addEventListener('keydown', e => {
    const way = e.key === ' ' ? e.shiftKey ? -1 : 1 : e.key === 'ArrowDown' || e.key === 'PageDown' ? 1 : e.key === 'ArrowUp' || e.key === 'PageUp' ? -1 : 0
    if (!way || e.defaultPrevented || e.altKey || e.metaKey || e.ctrlKey || !ours(way)) return
    if ((e.target as Element).closest('input, textarea, select, dialog, [data-pad]' + (e.key === ' ' ? ', a, button' : ''))) return
    e.preventDefault()
    if (!e.repeat && !frame && !busy()) go(way)
  }, { signal })

  html.dataset.snap = ''
  return () => { events.abort(); cancelAnimationFrame(frame); delete html.dataset.snap }
}

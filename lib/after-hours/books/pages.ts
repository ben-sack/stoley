export type Width = 1 | 2
export type Direction = -1 | 1

/** Keep the page being read in the spread on rotation. The last spread may have a blank endpaper. */
export function spread(page: number, width: Width, length: number) {
  const first = page - page % width
  return { first, last: Math.min(first + width, length) - 1, previous: first > 0, next: first + width < length }
}

export function turn(page: number, width: Width, length: number, direction: Direction) {
  const s = spread(page, width, length)
  return (direction > 0 ? s.next : s.previous) ? s.first + direction * width : page
}

export function swipe(dx: number, dy: number): Direction | null {
  return Math.abs(dx) >= 36 && Math.abs(dx) > Math.abs(dy) * 1.25 ? dx < 0 ? 1 : -1 : null
}

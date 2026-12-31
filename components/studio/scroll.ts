import { heard, laid, opening, path, type Quad } from '@/lib/studio/views'
import type { SceneData, Session } from '@/lib/studio/session'
import * as filmSound from '@/lib/studio/film'

export function follow(root: HTMLElement, session: Session, setNear: () => void, setActive: (on: boolean) => void, reduced: (v: boolean) => void) {
  const stage = root.querySelector<HTMLElement>('.entry-win')!
  const pic = stage.querySelector<HTMLElement>('.entry-pic')!
  const room = stage.querySelector<HTMLElement>('.entry-room')!
  const music = root.querySelector<HTMLElement>('#music')!
  const keys = root.querySelector<HTMLElement>('#keys')!
  const make = root.querySelector<HTMLElement>('#make')!
  const look = root.querySelector<HTMLElement>('#look')!
  const calm = matchMedia('(prefers-reduced-motion: reduce)')
  const video = session.video
  const first = root.dataset.open === 'video'
  let frame = 0, seen = false, near = false, active = false, making = false, playing = false, looking = false
  const update = () => {
    frame = 0
    const w = stage.clientWidth, h = stage.clientHeight
    const y = -root.getBoundingClientRect().top
    const p = session.path = path(y, music.offsetTop, keys.offsetTop, make.offsetTop, look.offsetTop, calm.matches)
    if (first) filmSound.follow(p)
    session.hear(heard(y, root.offsetHeight, h))
    if (!near && y > 4 && y < root.offsetHeight) { near = true; setNear() }
    const next = near && y < look.offsetTop + h && !document.hidden
    const at = p.keys > .95 && p.make < .5
    if (playing !== at) { playing = at; session.setPlaying(at) }
    if (looking !== (p.look > .95)) {
      looking = !looking
      session.setLooking(looking)
    }
    if (!p.look) session.look.reset()
    if (making !== (p.make > .95 && p.look < .05)) { making = !making; session.setMaking(making) }
    if (next !== active) { active = next; setActive(next) }
    if (p.keys > .12 || p.listen < .88 || !next || calm.matches) session.change?.skip()
    const film = (first || p.pull > .2) && (p.listen < .6 || p.look > .5) && !document.hidden
    if (film !== seen) {
      seen = film
      if (seen && !calm.matches && video.dataset.pause !== 'true') void video.play().catch(() => {})
      else video.pause()
    }
    const tall = w / h <= .9
    const g = session.scene.glass[tall ? 'tall' : 'wide']
    const { width, height, x, y: middle } = opening(w, h, g, tall ? 390 / 844 : 1.6, p.pull)
    Object.assign(room.style, { width: width + 'px', height: height + 'px',
      transform: 'translate(' + (x - g.x * width) + 'px,' + (middle - g.y * height) + 'px)' })
    // The clip lies flat over the window and comes to lie exactly on the
    // glass of the live television, which then goes on with it unseen.
    const gw = width * g.w, gh = height * g.h, l = x - gw / 2, t = middle - gh / 2
    const flat: Quad = [[l, t], [l + gw, t], [l + gw, t + gh], [l, t + gh]]
    const glass = root.dataset.ready === 'true' && session.glass?.[tall ? 'tall' : 'wide']
    const to = glass ? flat.map(([a, b], i): [number, number] => [
      a + (x + (glass[i][0] - g.x) * width - a) * p.pull, b + (middle + (glass[i][1] - g.y) * height - b) * p.pull]) : flat
    Object.assign(pic.style, { width: gw + 'px', height: gh + 'px', transform: laid(gw, gh, to) })
    root.style.setProperty('--pull', String(p.pull))
    root.style.setProperty('--listen', String(p.listen))
    root.style.setProperty('--keys', String(p.keys))
    root.style.setProperty('--make', String(p.make))
    root.style.setProperty('--look', String(p.look))
    root.dataset.tv = String(film && p.pull > .2 && p.look < .5)
    root.dataset.live = String(p.pull === 1)
    root.dataset.view = p.look > .5 ? 'look' : p.make > .5 ? 'make' : p.keys > .5 ? 'keys' : p.listen > .5 ? 'listen' : 'stage'
    root.style.setProperty('--studio', String(p.room))
  }
  session.sync = update
  const motion = () => { reduced(calm.matches); update() }
  const scroll = () => { if (!frame) frame = requestAnimationFrame(update) }
  const observer = new ResizeObserver(scroll)
  observer.observe(stage)
  observer.observe(root)
  addEventListener('scroll', scroll, { passive: true })
  calm.addEventListener('change', motion)
  document.addEventListener('visibilitychange', scroll)
  motion()
  // The room comes in behind the clip, so that scrolling is one shot.
  let idle: ReturnType<typeof setTimeout> | undefined
  const early = () => {
    clearTimeout(idle)
    idle = setTimeout(() => { if (!near) { near = true; setNear(); update() } }, 700)
  }
  const { connection } = navigator as Navigator & { connection?: { saveData?: boolean } }
  if (!connection?.saveData) {
    if (video.readyState >= 3) early()
    else { video.addEventListener('canplay', early, { once: true }); idle = setTimeout(early, 4000) }
  }
  return () => {
    clearTimeout(idle)
    video.removeEventListener('canplay', early)
    observer.disconnect()
    cancelAnimationFrame(frame)
    removeEventListener('scroll', scroll)
    document.removeEventListener('visibilitychange', scroll)
    calm.removeEventListener('change', motion)
    video.pause()
  }
}

export async function manifest(signal: AbortSignal): Promise<SceneData> {
  const response = await fetch('/studio/scene.json', { signal })
  if (!response.ok) throw new Error('No studio manifest')
  return response.json()
}

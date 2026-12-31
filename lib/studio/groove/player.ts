import { claim, release } from '../sound'
import { edit, initial, padName, retime, schedule, start, type Edit, type Tick } from './state'
import { synth } from './synth'

type Listener = () => void

// One per lab visit. Construction is silent and safe during SSR.
export function createGroove() {
  let snapshot = { settings: initial(), playing: false, error: '' }
  let tick: Tick | null = null
  let run: ReturnType<typeof transport> | undefined
  let heard = 1
  const listeners = new Set<Listener>()
  const lights = new Set<Listener>()
  const presses = new Set<(name: string) => void>()
  const aims = new Set<(name: string | null) => void>()
  const notify = () => listeners.forEach(fn => fn())
  const show = (value: Tick | null) => {
    tick = value
    lights.forEach(fn => fn())
  }
  const press = (name: string) => presses.forEach(fn => fn(name))

  function transport(ctx: AudioContext) {
    const kit = synth(ctx, snapshot.settings)
    kit.fade(heard, true)
    let clock = start(ctx.currentTime, snapshot.settings.values)
    let frame = 0
    const queue: Tick[] = []
    function pump() {
      const batch = schedule(clock, ctx.currentTime, snapshot.settings)
      clock = batch.clock
      batch.ticks.forEach(event => {
        kit.play(event)
        queue.push(event)
      })
    }
    function display() {
      const now = ctx.currentTime
      let latest: Tick | undefined
      while (queue.length && queue[0].time <= now) latest = queue.shift()
      if (latest) show(latest)
      frame = requestAnimationFrame(display)
    }
    pump()
    display()
    const timer = window.setInterval(pump, 20)
    return {
      fade: kit.fade,
      update(action: Edit) {
        if ('knob' in action && (action.knob === 'tempo' || action.knob === 'swing')) {
          clock = retime(clock, ctx.currentTime, snapshot.settings.values)
        } else if ('mute' in action || 'knob' in action) kit.levels(snapshot.settings)
      },
      dispose() {
        window.clearInterval(timer)
        cancelAnimationFrame(frame)
        kit.dispose()
        window.setTimeout(() => { void ctx.close() }, 35)
      },
    }
  }

  function stop() {
    if (!run) return
    run.dispose()
    run = undefined
    snapshot = { ...snapshot, playing: false }
    release('groove')
    show(null)
    notify()
  }

  function play() {
    if (run || document.hidden) return
    function failed() {
      stop()
      snapshot = { ...snapshot, error: 'Audio unavailable. Press Play to try again.' }
      notify()
    }
    let context: AudioContext | undefined
    try {
      context = new AudioContext({ latencyHint: 'interactive' })
      const ready = context.resume()
      claim('groove', stop)
      const session = run = transport(context)
      snapshot = { ...snapshot, playing: true, error: '' }
      notify()
      void ready.catch(() => { if (run === session) failed() })
      context.onstatechange = () => {
        if (run === session && context?.state !== 'running') stop()
      }
    } catch {
      if (context && !run) void context.close()
      release('groove')
      failed()
    }
  }

  function change(action: Edit) {
    const settings = edit(snapshot.settings, action)
    if (settings === snapshot.settings) return
    snapshot = { ...snapshot, settings }
    if ('pad' in action) press(padName(action.pad, action.step))
    if ('mute' in action) press('mute_' + action.mute)
    run?.update(action)
    notify()
  }

  function button(which: 'play' | 'stop') {
    press('transport_' + which)
    if (which === 'play') play()
    else stop()
  }

  return {
    get: () => snapshot, currentTick: () => tick,
    subscribe(fn: Listener) { listeners.add(fn); return () => { listeners.delete(fn) } },
    onStep(fn: Listener) { lights.add(fn); return () => { lights.delete(fn) } },
    onPress(fn: (name: string) => void) { presses.add(fn); return () => { presses.delete(fn) } },
    /** The next control he goes for, before he presses it. */
    aim(name: string | null) { aims.forEach(fn => fn(name)) },
    onAim(fn: (name: string | null) => void) { aims.add(fn); return () => { aims.delete(fn) } },
    change, play: () => button('play'), stop: () => button('stop'),
    toggle: () => button(run ? 'stop' : 'play'),
    /** Further down the page the beat goes on unheard, and is there again on the way back. */
    fade(share: number) {
      if (share === heard) return
      heard = share
      run?.fade(share)
    },
    dragging: { current: false },
    mount() {
      const hide = () => { if (document.hidden) stop() }
      window.addEventListener('pagehide', stop)
      document.addEventListener('visibilitychange', hide)
      return () => {
        window.removeEventListener('pagehide', stop)
        document.removeEventListener('visibilitychange', hide)
        stop()
      }
    },
  }
}

export type Groove = ReturnType<typeof createGroove>

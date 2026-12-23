import type { V3 } from '../scene-manifest'
import { FEEL } from './config'
import { dist, type P2, WalkMap } from './map'
import { arrival, GATE, lookAt, middle, SOLIDS, standAt, standingFov, THINGS, WHOLE, type Frame, type Opens, type Pose, type Seen, type Thing } from './things'

/**
 * free     standing or walking about
 * travel   on the way somewhere: a clicked spot, or a thing to use
 * settle   the last easing into an exact pose
 * focus    using a thing
 */
export type Mode = 'free' | 'travel' | 'settle' | 'focus'
export interface Keys { ahead: number; side: number; turn: number }
export interface WalkerState {
  mode: Mode
  /** The thing being used, or being walked up to in order to use it. */
  thing: Thing | null
  /** Waiting in front of the opening for the back room to load. */
  waiting: boolean
}

/**
 * What the page may want to know. All optional.
 *
 * onOpen          something was reached (or left, null): what it opens
 * onFocusPoster   HOOK for the information panel: a poster is squarely in view, or null when it is left
 * onTurntablePov  HOOK for hands: the eyes are at TURNTABLE_POV (things.ts), or have left it
 */
export interface FreeHooks {
  onOpen?: (opens: Opens | null) => void
  onFocusPoster?: (id: string | null) => void
  onTurntablePov?: (active: boolean) => void
}

type Goal = { pose: Pose; thing: Thing | null; exact: true } | { at: P2; exact: false }

const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v))
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a))
const smooth = (t: number) => t * t * (3 - 2 * t)
/** Share of the way covered in dt with this time constant. Same result at any frame rate. */
const toward = (dt: number, time: number) => 1 - Math.exp(-dt / time)
const ahead = (yaw: number): P2 => [-Math.sin(yaw), -Math.cos(yaw)]
const { body, lens, walk, look, use, scroll, pointer } = FEEL
/** How fast the pointer turns the view from here, -1 to 1 of the most. */
const speedAt = (x: number) => Math.sign(x) * clamp((Math.abs(x) - pointer.calm) / (pointer.full - pointer.calm), 0, 1) ** pointer.curve
/** How far up (or down, below 0) the pointer looks from here. Flat in the middle. */
const riseAt = (y: number) => { const s = clamp(Math.abs(y) / pointer.full, 0, 1); return (y < 0 ? pointer.up : -pointer.down) * s * s * (3 - 2 * s) }

/** A person in the room. No scene, no browser and no clock of its own: inputs go in, step(dt) moves, pose() says where the eyes are. */
export class Walker {
  readonly map: WalkMap
  private p: Pose
  private v: P2 = [0, 0]
  private mode: Mode = 'free'
  private thing: Thing | null = null
  private keys: Keys = { ahead: 0, side: 0, turn: 0 }
  private turning = 0
  /** Where the drag wants to look. */
  private want: { yaw: number; pitch: number }
  /** The mouse, if the view follows it: where it is, and the pitch and shift it started from. */
  private mouse: { x: number; y: number; level: number; shift: number } | null = null
  private mouseTurn = 0
  /** How far the mouse went since the last step, and how settled it is, 0 to 1. */
  private mouseWent = 0
  private settled = 0
  private slow = 1
  /** A walk may turn the head until the visitor turns it. */
  private guided = false
  private goal: Goal | null = null
  private way: P2[] = []
  private pace: number = walk.pace
  private stuck = { at: [0, 0] as P2, time: 0, tries: 0 }
  private tween: { from: Pose; v: P2; to: Pose; time: number; t: number; thing: Thing | null } | null = null
  /** Where somebody stood before using a thing. Null if a button brought them: then leaving is a step back. */
  private home: Pose | null = null
  private base: Pose
  /** Scrolling while using something, in px: below 0 eased out, above 0 leaning in. */
  private lean = { px: 0, shown: 0, idle: 0, held: false }
  /** Scrolling while standing: metres still to walk. */
  private stored = 0
  /** This gesture has done its one thing. */
  private spent = false
  /** Seconds since a gesture did its one thing. */
  private sinceSpent = Infinity
  private lastSign = 0
  private lastSize = 0
  private walked = 0
  private swaying = 0
  private entered = false
  private skipWanted = false
  private reduced = false
  private aspect: number
  private frame: Frame = WHOLE
  private listeners = new Set<() => void>()
  private state: WalkerState = { mode: 'free', thing: null, waiting: false }

  constructor(aspect: number, readonly hooks: FreeHooks = {}, readonly things: Thing[] = THINGS) {
    this.aspect = aspect
    this.p = arrival(aspect)
    this.base = this.p
    this.want = { yaw: this.p.yaw, pitch: this.p.pitch }
    this.map = new WalkMap(SOLIDS, body.radius, [this.p.x, this.p.z])
  }

  get = () => this.state
  subscribe = (fn: () => void) => { this.listeners.add(fn); return () => { this.listeners.delete(fn) } }
  private publish() {
    const waiting = this.map.gated && !!this.goal && this.beyond()
    const s = this.state
    if (s.mode === this.mode && s.thing === this.thing && s.waiting === waiting) return
    this.state = { mode: this.mode, thing: this.thing, waiting }
    this.listeners.forEach((fn) => fn())
  }

  // ------------------------------------------------------------------ inputs
  setReduced(on: boolean) { this.reduced = on; if (on) this.rest(); if (on && this.tween) this.cut(this.tween.to, this.tween.thing) }
  /** The window changed shape. `frame` is what a panel would leave free in it. */
  setAspect(aspect: number, frame: Frame = WHOLE) {
    if (aspect === this.aspect && frame.x1 === this.frame.x1 && frame.y0 === this.frame.y0 && frame.y1 === this.frame.y1) return
    this.frame = frame
    const before = this.entered
    this.aspect = aspect
    if (!before && this.mode === 'free') { this.p = arrival(aspect); this.want = { yaw: this.p.yaw, pitch: this.p.pitch } }
    if (this.mode === 'focus' && this.thing) { this.base = standAt(this.thing, this.map, aspect, frame); this.p = { ...this.base } }
    else if (this.goal?.exact && this.goal.thing) this.goal.pose = standAt(this.goal.thing, this.map, aspect, frame)
  }
  /** Keeps people out of the back room until it is there. */
  setGate(closed: boolean) {
    this.map.setGate(closed ? GATE : null)
    if (!closed && this.skipWanted) { this.skipWanted = false; this.skip() }
    this.publish()
  }

  /** Held keys, each -1 to 1: ahead, side (right is 1), turn (left is 1). Stepping back lets go of a thing; any step ends a walk under way. */
  setKeys(k: Keys) {
    const started = k.ahead !== this.keys.ahead || k.side !== this.keys.side
    this.keys = k
    if (k.turn) this.enter()
    if (!started || (!k.ahead && !k.side)) return
    this.enter()
    if (this.mode === 'focus') { if (k.ahead < 0) this.leave() } else if (this.goal) this.stop()
  }
  /** Turns the head, in radians. Left and up are positive. */
  turn(yaw: number, pitch: number) {
    if (this.mode === 'focus' || this.mode === 'settle') return
    this.enter()
    if (this.guided) { this.guided = false; this.want = { yaw: this.p.yaw, pitch: this.p.pitch } }
    this.want.yaw += yaw
    this.want.pitch = clamp(this.want.pitch + pitch, -look.down, look.up)
  }
  /**
   * The mouse moved without pressing, -1 to 1 from the middle, right and down. Looking follows it until rest() is called; the first move after that
   * only takes up from there, so nothing ever jumps.
   */
  point(x: number, y: number) {
    if (this.reduced || this.mode === 'focus' || this.mode === 'settle' || (this.goal?.exact ?? false)) return
    this.enter()
    const shift = -clamp(x / pointer.calm, -1, 1) * pointer.shift, m = this.mouse
    if (!m) { this.mouse = { x, y, level: this.want.pitch - riseAt(y), shift }; return }
    // a height that a drag left behind wears off as the mouse moves, never by itself
    m.level += (0 - m.level) * (1 - Math.exp(-Math.abs(y - m.y) * 1.5))
    this.want.yaw += shift - m.shift
    this.mouseWent += Math.hypot(x - m.x, y - m.y)
    m.x = x; m.y = y; m.shift = shift
    if (this.goal) this.guided = false
  }
  /** The mouse is over a control, outside, or being dragged: nothing turns until point() is called again. */
  rest() { this.mouse = null; this.settled = 0; this.mouseWent = 0 }
  /** Slows the turning while the mouse is on something: 1 not at all, 0 holds it. */
  hold(share: number) { this.slow = share }
  /** Degrees do not matter to the caller: how much of the turn is left over this thing. */
  shareOver(thing: Thing) {
    const { x, z } = this.p, a = thing.boxes.flatMap((b) => b.poly.map(([px, pz]) => wrap(Math.atan2(x - px, z - pz) - this.p.yaw)))
    return Math.max(...a) - Math.min(...a) >= pointer.big ? pointer.overBig : pointer.over
  }
  /** Walks to a spot on the floor, or as near to it as somebody can stand. */
  walkTo(at: P2) {
    if (this.mode === 'focus') return
    this.enter()
    const goal = this.map.nearest(at)
    if (this.reduced) { this.p.x = goal[0]; this.p.z = goal[1]; this.v = [0, 0]; this.goal = null; this.mode = 'free'; this.thing = null; return this.publish() }
    this.set({ at: goal, exact: false }, null, walk.pace)
  }
  /** Walks up to a thing and uses it. `quick` is for buttons: leaving then takes a step back instead of the whole way. */
  use(thing: Thing, quick = false) {
    if (this.thing === thing && this.mode !== 'free') return
    this.enter()
    if (this.mode === 'focus') this.open(null)
    else if (!this.thing) this.home = this.here()
    if (quick) this.home = null
    this.spent = true; this.sinceSpent = 0
    this.set({ pose: standAt(thing, this.map, this.aspect, this.frame), thing, exact: true }, thing, quick ? walk.quickPace : walk.usePace)
  }
  /** Opens the room at a thing, for a link straight to it. */
  startAt(thing: Thing) { this.enter(); this.home = null; this.cut(standAt(thing, this.map, this.aspect, this.frame), thing) }
  /** Lets go: back to where somebody stood, or a step back. On the way to a thing it only stops. */
  leave() {
    if (this.mode !== 'focus') { if (this.goal || this.tween) this.stop(); return }
    const b = this.base, [dx, dz] = ahead(b.yaw)
    let to = this.home
    if (!to) {
      const [x, z] = this.map.move([b.x, b.z], [-dx * use.stepBack, -dz * use.stepBack])
      to = { ...this.standing(), x, z, yaw: b.yaw, pitch: clamp(b.pitch, -0.3, 0.1) }
    }
    this.home = null; this.spent = true; this.sinceSpent = 0
    this.p = this.pose(true)
    this.lean = { px: 0, shown: 0, idle: 0, held: false }
    this.open(null)
    this.thing = null
    this.set({ pose: to, thing: null, exact: true }, null, walk.usePace)
  }
  /** Straight to the end of the walk. In front of a closed gate it waits. */
  skip() {
    if (this.map.gated && this.goal && this.beyond()) { this.skipWanted = true; return }
    const g = this.goal, t = this.tween
    if (t) this.cut(t.to, t.thing)
    else if (g?.exact) this.cut(g.pose, g.thing)
    else if (g) this.cut({ ...this.p, x: g.at[0], z: g.at[1] }, null)
  }

  /**
   * A wheel, already normalised with wheelPx(). Positive scrolls back. `sinceLast` is the time since the event before it.
   * One gesture, with all of its momentum, does one thing.
   */
  wheel(px: number, sinceLast: number) {
    const sign = Math.sign(px)
    // A new gesture: a pause, or a deliberate turn of direction. Momentum never changes its mind and only fades, so a weak event that is no
    // stronger than the last one still belongs to the flick, even if a busy machine delivered it late.
    const size = Math.abs(px), fading = sinceLast < scroll.tail && (size < this.lastSize * 0.985 || (size < scroll.notch && size <= this.lastSize * 1.1))
    // and one that clearly swells again is a new push, once the last one has had time to end
    const swelling = size > 8 && size > this.lastSize * 1.5 && this.sinceSpent > 0.5
    if ((sinceLast > scroll.quiet && !fading) || swelling || (sign !== this.lastSign && size > 3)) this.spent = false
    if (sign) { this.lastSign = sign; this.lastSize = size }
    if (this.spent || !sign) return
    if (this.mode === 'focus') return this.ease(-px)
    if (this.mode !== 'free' && !(this.goal && !this.goal.exact)) { this.spent = true; return }
    this.enter()
    if (this.goal) this.stop()
    this.stored = clamp((Math.sign(this.stored) === -sign ? this.stored : 0) - px * scroll.walk, -scroll.store, scroll.store)
  }
  /** Two fingers on glass, or a held trackpad pinch: px they moved apart since the last call. Only means something while using a thing. */
  pinchStart() { this.spent = false; this.lean.held = this.mode === 'focus' }
  pinch(px: number) { if (this.mode === 'focus' && !this.spent) this.ease(px * scroll.pinchTouch) }
  pinchEnd() { this.lean.held = false; this.lean.idle = 0; this.spent = true }
  private ease(px: number) {
    const most = (scroll.in / scroll.out) * scroll.letGo
    this.lean.px = Math.min(most, this.lean.px + px); this.lean.idle = 0
    if (this.lean.px <= -scroll.letGo) this.leave()
  }

  // ------------------------------------------------------------------ looking
  /** What a ray from the eyes meets. */
  see(dir: V3): Seen { return lookAt(this.eyes(), dir, this.things) }
  private eyes(): V3 { return [this.p.x, this.p.eye, this.p.z] }
  /** The thing right in front, near enough to use. */
  near(): Thing | null {
    if (this.mode !== 'free' && !(this.mode === 'travel' && !this.goal?.exact)) return null
    let best: Thing | null = null, score = Infinity
    const o = this.eyes(), cp = Math.cos(this.p.pitch), f: V3 = [-Math.sin(this.p.yaw) * cp, Math.sin(this.p.pitch), -Math.cos(this.p.yaw) * cp]
    for (const t of this.things) for (const b of t.boxes) {
      const m = middle({ ...t, boxes: [b] })
      // the closest upright line of a big thing counts, not its far middle
      const spots: V3[] = [m, ...b.poly.map(([x, z]): V3 => [x * 0.9 + m[0] * 0.1, m[1], z * 0.9 + m[2] * 0.1])]
      for (const s of spots) {
        const d: V3 = [s[0] - o[0], s[1] - o[1], s[2] - o[2]], far = Math.hypot(...d), run = Math.hypot(d[0], d[2])
        if (run > use.reach) continue
        const angle = Math.acos(clamp((d[0] * f[0] + d[1] * f[1] + d[2] * f[2]) / far, -1, 1))
        // facing it is what counts; up and down there is more room, because close things are well below the eyes
        const facing = Math.abs(wrap(Math.atan2(-d[0], -d[2]) - this.p.yaw))
        if (facing > use.angle || angle > use.steep || angle + far * 0.08 >= score) continue
        const seen = lookAt(o, [d[0] / far, d[1] / far, d[2] / far], this.things)
        if (seen?.kind === 'thing' && seen.thing === t) { best = t; score = angle + far * 0.08 }
      }
    }
    return best
  }

  // ------------------------------------------------------------------ moving
  step(dt: number) {
    if (dt <= 0) return
    this.sinceSpent += dt
    if (this.mode === 'settle') this.settle(dt)
    else if (this.mode === 'focus') this.lie(dt)
    else this.stroll(dt)
    this.publish()
  }

  /** `alive` is the pointer, -1 to 1 from the middle, right and down. It only matters while using something. */
  pose(still = false, alive: P2 = [0, 0]): Pose {
    const p = { ...this.p }
    if (this.mode === 'focus' && this.thing) {
      const k = this.lean.shown / scroll.letGo, [dx, dz] = ahead(p.yaw), run = Math.cos(p.pitch), out = k * scroll.out
      const [x, z] = out < 0 ? this.map.move([p.x, p.z], [dx * out * run, dz * out * run]) : [p.x + dx * out * run, p.z + dz * out * run]
      p.x = x; p.z = z
      // easing out also starts to stand up and to widen, so that letting go carries on from there
      const s = clamp(-k, 0, 1) * 0.3, up = this.standing()
      p.eye += out * Math.sin(p.pitch) + (up.eye - p.eye) * s; p.fov += (up.fov - p.fov) * s
      if (!still && !this.reduced) { p.yaw -= alive[0] * use.alive[0]; p.pitch -= alive[1] * use.alive[1] }
      return p
    }
    if (!this.reduced && !still) p.eye += Math.sin(this.walked * walk.stepsPerMetre * Math.PI * 2) * walk.sway * this.swaying
    return p
  }
  /** For tests and captures: stands somewhere at once. */
  place(x: number, z: number, yaw: number, pitch = 0) {
    if (this.mode === 'focus') this.open(null)
    this.goal = this.tween = null; this.thing = null; this.mode = 'free'; this.v = [0, 0]; this.stored = 0; this.entered = true; this.home = null
    this.p = { ...this.standing(), x, z, yaw, pitch }; this.want = { yaw, pitch }; this.guided = false; this.rest(); this.mouseTurn = 0
    this.publish()
  }

  private standing(): Pick<Pose, 'eye' | 'fov' | 'shift'> { return { eye: body.eye, fov: standingFov(this.aspect), shift: [0, 0] } }
  private here(): Pose { return { ...this.p, ...this.standing(), pitch: clamp(this.p.pitch, -look.down, look.up) } }
  private enter() { this.entered = true }
  private beyond() { const g = this.goal!, z = g.exact ? g.pose.z : g.at[1]; return this.p.z > GATE[0][1] && z < GATE[0][1] }
  private open(thing: Thing | null) {
    const { onOpen, onFocusPoster, onTurntablePov } = this.hooks, was = this.thing
    onOpen?.(thing?.opens ?? null)
    if (was?.opens.kind === 'poster' || thing?.opens.kind === 'poster') onFocusPoster?.(thing?.opens.kind === 'poster' ? thing.opens.poster : null)
    if (was?.id === 'turntable' || thing?.id === 'turntable') onTurntablePov?.(thing?.id === 'turntable')
  }
  private stop() {
    this.goal = this.tween = null; this.way = []; this.thing = null; this.mode = 'free'; this.skipWanted = false
    this.want = { yaw: this.p.yaw, pitch: this.p.pitch }; this.guided = false; this.home = null
    this.publish()
  }
  private cut(to: Pose, thing: Thing | null) {
    this.goal = this.tween = null; this.way = []; this.v = [0, 0]; this.p = { ...to }; this.turning = 0; this.stored = 0
    this.mouseTurn = 0
    this.arrive(thing)
  }
  private arrive(thing: Thing | null) {
    this.want = { yaw: this.p.yaw, pitch: this.p.pitch }; this.guided = false; this.lean = { px: 0, shown: 0, idle: 0, held: false }
    if (thing) { this.base = { ...this.p }; this.open(thing); this.thing = thing; this.mode = 'focus' } else { this.thing = null; this.mode = 'free' }
    this.publish()
  }
  private set(goal: Goal, thing: Thing | null, pace: number) {
    this.goal = goal; this.tween = null; this.thing = thing; this.pace = pace; this.mode = 'travel'; this.stored = 0; this.skipWanted = false; this.guided = goal.exact || !this.mouse
    if (goal.exact) this.rest()
    this.stuck = { at: [this.p.x, this.p.z], time: 0, tries: 0 }
    const here: P2 = [this.p.x, this.p.z], to: P2 = goal.exact ? [goal.pose.x, goal.pose.z] : goal.at
    this.way = this.map.route(here, to) ?? []
    if (goal.exact && (this.reduced || !this.way.length)) { this.skip(); return this.publish() } // no way there on foot cannot happen on this map, but must not strand anybody
    if (!this.way.length) this.stop()
    this.publish()
  }

  private stroll(dt: number) {
    const { p, keys } = this, here: P2 = [p.x, p.z]
    let wish: P2 = [0, 0]
    if (this.mode === 'travel' && this.goal) {
      const goal = this.goal, to: P2 = goal.exact ? [goal.pose.x, goal.pose.z] : goal.at
      while (this.way.length > 1 && (dist(here, this.way[0]) < 0.12 || this.map.straight(here, this.way[1]))) this.way.shift()
      const next = this.way[0], left = this.way.reduce((s, q, i) => s + dist(i ? this.way[i - 1] : here, q), 0), closed = this.map.gated && this.beyond()
      if (goal.exact && this.way.length === 1 && left < use.settleFrom && !closed) {
        const swing = Math.abs(wrap(goal.pose.yaw - p.yaw)), speed = Math.hypot(...this.v)
        this.tween = { from: { ...p }, v: this.v, to: goal.pose, t: 0, thing: goal.thing, time: Math.max(use.settleMin, swing / look.turnTo, (2 * left) / Math.max(speed, walk.pace)) }
        this.goal = null; this.mode = 'settle'
        return this.settle(dt)
      }
      if (!goal.exact && left < 0.02) { this.goal = null; this.mode = 'free'; this.guided = false; this.want = { yaw: p.yaw, pitch: p.pitch } }
      else {
        const speed = Math.min(this.pace, Math.sqrt(2 * walk.brake * left)), d = dist(here, next) || 1
        wish = [((next[0] - here[0]) / d) * speed, ((next[1] - here[1]) / d) * speed]
        if (this.guided) {
          // look along the way; for something exact, already towards it when it comes near
          const near = goal.exact && dist(here, to) < 2.2 && this.way.length === 1, along = near ? goal.pose.yaw : Math.atan2(-(next[0] - here[0]), -(next[1] - here[1]))
          const turn = clamp(wrap(along - p.yaw) * 2.5, -look.turnTo, look.turnTo), far = left > 0.5 || goal.exact
          if (far && (goal.exact || Math.abs(wrap(along - p.yaw)) > 0.5)) p.yaw += turn * dt
          if (goal.exact) p.pitch += (clamp(near ? goal.pose.pitch : -0.08, -look.down, look.up) - p.pitch) * toward(dt, 0.5)
          this.want = { yaw: p.yaw, pitch: p.pitch }
        }
        // never get stuck: look for a new way, and as a last resort be there
        this.stuck.time += dt
        if (dist(this.stuck.at, here) > 0.1 || closed) this.stuck = { ...this.stuck, at: here, time: 0 }
        else if (this.stuck.time > 0.7) {
          this.stuck = { at: here, time: 0, tries: this.stuck.tries + 1 }
          this.way = this.map.route(here, to) ?? []
          if (this.stuck.tries > 3 || !this.way.length) { if (goal.exact) this.skip(); else this.stop(); return }
        }
      }
    } else {
      const [fx, fz] = ahead(p.yaw), l = Math.max(1, Math.hypot(keys.ahead, keys.side))
      let along = (keys.ahead / l) * walk.pace, side = (keys.side / l) * walk.pace
      if (this.stored) {
        if (keys.ahead || keys.side) this.stored = 0
        else along = clamp(this.stored * 4, -walk.pace, walk.pace)
      }
      wish = [fx * along - fz * side, fz * along + fx * side]
    }
    const faster = Math.hypot(...wish) > Math.hypot(...this.v), k = toward(dt, faster ? walk.start : walk.stop)
    this.v = [this.v[0] + (wish[0] - this.v[0]) * k, this.v[1] + (wish[1] - this.v[1]) * k]
    // a path ends where it should, whatever is left of the speed
    let by: P2 = [this.v[0] * dt, this.v[1] * dt]
    if (this.goal && !this.goal.exact && this.way.length === 1) { const d = dist(here, this.way[0]); if (Math.hypot(...by) > d) by = [this.way[0][0] - here[0], this.way[0][1] - here[1]] }
    const q = this.map.move(here, by), moved = dist(here, q)
    if (this.stored) { const s = Math.sign(this.stored); this.stored -= s * Math.min(Math.abs(this.stored), Math.abs(clamp(this.stored * 4, -walk.pace, walk.pace)) * dt); if (Math.abs(this.stored) < 0.01) this.stored = 0 }
    p.x = q[0]; p.z = q[1]
    // what was lost against a wall is lost, so that nobody shoots off when the wall ends
    if (Math.hypot(...by) > 1e-5 && moved < Math.hypot(...by) * 0.98) this.v = [(q[0] - here[0]) / dt, (q[1] - here[1]) / dt]
    this.walked += moved
    this.swaying += (Math.min(1, moved / dt / walk.pace) - this.swaying) * toward(dt, 0.25)

    this.turning += (keys.turn * look.turn - this.turning) * toward(dt, 0.09)
    this.want.yaw += this.turning * dt
    const m = this.mouse, calm = 1 / (1 + (this.mouseWent / dt / pointer.swift) ** 2)
    this.mouseWent = 0
    this.settled = calm < this.settled ? calm : this.settled + (calm - this.settled) * toward(dt, pointer.settle)
    const speed = m ? -speedAt(m.x) * pointer.most * this.slow * this.settled : 0
    this.mouseTurn += (speed - this.mouseTurn) * toward(dt, pointer.ease)
    if (!m && Math.abs(this.mouseTurn) < 0.002) this.mouseTurn = 0
    if (!this.guided) this.want.yaw += this.mouseTurn * dt
    if (m) this.want.pitch += (clamp(m.level + riseAt(m.y), -look.down, look.up) - this.want.pitch) * toward(dt, pointer.rise)
    if (!this.guided) { const f = toward(dt, look.follow); p.yaw += (this.want.yaw - p.yaw) * f; p.pitch += (this.want.pitch - p.pitch) * f }
    if (this.entered) { const up = this.standing(), f = toward(dt, 1 / lens.settle); p.eye += (up.eye - p.eye) * f; p.fov += (up.fov - p.fov) * f; p.shift = [p.shift[0] * (1 - f), p.shift[1] * (1 - f)] }
  }

  /** Eases into an exact pose, carrying the speed over. */
  private settle(dt: number) {
    const w = this.tween!
    w.t = Math.min(1, w.t + dt / w.time)
    const { from, to, t } = w, s = smooth(t), h1 = t * t * t - 2 * t * t + t
    const at = (a: number, b: number, v: number) => a + (b - a) * s + v * w.time * h1
    const x = at(from.x, to.x, w.v[0]), z = at(from.z, to.z, w.v[1]), q = this.map.move([this.p.x, this.p.z], [x - this.p.x, z - this.p.z])
    this.p = { x: q[0], z: q[1], eye: from.eye + (to.eye - from.eye) * s, yaw: from.yaw + wrap(to.yaw - from.yaw) * s, pitch: from.pitch + (to.pitch - from.pitch) * s, fov: from.fov + (to.fov - from.fov) * s, shift: [from.shift[0] + (to.shift[0] - from.shift[0]) * s, from.shift[1] + (to.shift[1] - from.shift[1]) * s] }
    this.swaying += -this.swaying * toward(dt, 0.2)
    if (t >= 1) this.cut(to, w.thing)
  }

  private lie(dt: number) {
    const l = this.lean
    if (!l.held) { l.idle += dt; if (l.idle > scroll.rest && l.px < 0) l.px += -l.px * toward(dt, scroll.back); if (l.px < 0 && l.px > -0.5) l.px = 0 }
    // with reduced motion the picture holds still until it lets go
    l.shown = this.reduced ? 0 : l.shown + (l.px - l.shown) * toward(dt, scroll.follow)
  }
}

/** One wheel event in px: lines, pages and px made alike, and no single event too big. A trackpad pinch arrives with ctrlKey and tiny steps. */
export function wheelPx({ deltaY, deltaMode, ctrlKey }: { deltaY: number; deltaMode: number; ctrlKey: boolean }) {
  const px = deltaY * (deltaMode === 1 ? scroll.line : deltaMode === 2 ? scroll.page : 1) * (ctrlKey ? scroll.pinchWheel : 1)
  return clamp(px, -scroll.most, scroll.most)
}

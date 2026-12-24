/** One look every so often at downloads under way. Counted in looks, not on the clock, so that a frozen tab or a busy machine is not a dead line. */
export const CHECK_MS = 1000
/** Something that had begun to arrive and stopped, or a line on which nothing at all moves: dead after this many looks. */
export const STALLED = 20
/** Something that has not begun, while other downloads still use the line: it may only be waiting its turn. On 0.6 Mbit/s everything after the first view takes a minute. */
export const UNANSWERED = 60

/** Tells dead downloads from slow ones. `count` goes up with everything that arrives for that id; 0 means nothing has yet. */
export class Stalls<Id extends string> {
  private seen = new Map<Id, { count: number; quiet: number }>()
  private all = { count: -1, quiet: 0 }

  /** `pending` are the ones still under way, `total` everything that has arrived for anybody. Returns those to give up. */
  look(pending: readonly Id[], count: (id: Id) => number, total: number): Id[] {
    this.all = total === this.all.count ? { count: total, quiet: this.all.quiet + 1 } : { count: total, quiet: 0 }
    this.seen.forEach((_, id) => { if (!pending.includes(id)) this.seen.delete(id) })
    return pending.filter((id) => {
      const now = count(id), was = this.seen.get(id), quiet = was && was.count === now ? was.quiet + 1 : 0
      this.seen.set(id, { count: now, quiet })
      return quiet >= (now > 0 || this.all.quiet >= STALLED ? STALLED : UNANSWERED)
    })
  }
}

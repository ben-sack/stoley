/**
 * Every number that decides how walking about feels (?move=free). Change them here and nowhere else.
 * Metres, seconds, radians; `deg` where it says so; `px` are CSS pixels of a drag or of a normalised wheel.
 */
const deg = Math.PI / 180

export const FEEL = {
  body: {
    /** Standing eye height, and how close the eyes come to anything solid. The plan checks its camera paths with the same 0.25. */
    eye: 1.62,
    radius: 0.25,
  },
  lens: {
    /** Vertical, degrees. About 77 across on a laptop: wide enough to feel inside, without stretched edges. */
    fov: 53,
    /** A narrow screen opens up until it shows at least this much across, degrees. */
    across: 44,
    /** Share per second by which height and lens settle after the first picture, which keeps its approved framing. */
    settle: 2.2,
  },
  walk: {
    /** An unhurried indoor walk. */
    pace: 1.35,
    /** Walking up to something that was clicked, and the buttons that take you there. */
    usePace: 1.9,
    quickPace: 3,
    /** Time constants of starting and stopping. */
    start: 0.22,
    stop: 0.16,
    /** Slowing down before the end of a path. */
    brake: 1.8,
    /** Up and down with each step. Barely visible on purpose; none with reduced motion. */
    sway: 0.006,
    stepsPerMetre: 1.35,
  },
  look: {
    /** Dragging right turns right, dragging up looks up. 1 turns by as much as the drag covers of the picture; above is a little faster. */
    gain: 1.15,
    /** Time constant of following the drag. */
    follow: 0.055,
    up: 50 * deg,
    down: 62 * deg,
    /** Arrow keys left and right. */
    turn: 1.7,
    /** The head turning by itself towards where a click leads. */
    turnTo: 1.9,
  },
  /**
   * Looking by moving the mouse, without pressing: the default with a mouse (?look=follow), off with ?look=drag, on touch and with reduced motion.
   * Places are from the middle of the window, 0, to its edge, 1.
   */
  pointer: {
    /** Inside this, moving the pointer only shifts the view a little, by at most `shift` at its border. */
    calm: 0.3,
    shift: 0.06,
    /** Beyond it the view turns, faster and faster until `full`: radians per second there, and how gently it begins (1 is straight). */
    full: 0.94,
    most: 1.9,
    curve: 1.8,
    /** Up and down is a place, not a speed: this far at the top and the bottom edge, and back to where it was in the middle. */
    up: 32 * deg,
    down: 42 * deg,
    /** Time constants of the turn starting or stopping, and of looking up and down. */
    ease: 0.16,
    rise: 0.18,
    /** A mouse on its way somewhere does not turn the view, or what it is heading for would slip away. Halved at this speed (windows' halves per
     *  second), and back this long after it has slowed down. */
    swift: 0.7,
    settle: 0.22,
    /** Share of the turn that is left while the pointer is on something to use, so that it can be clicked. For things that fill much of the
     *  view, `big` radians across or more, it only slows down, or nobody could turn away from the pool table. */
    over: 0,
    overBig: 0.4,
    big: 0.85,
    /** After a drag, a click on a thing or a pause, the pointer has to move this many px before the view follows it again. */
    wake: 5,
  },
  use: {
    /** Within this distance and angle of the middle of the view, a thing shows its label and Enter uses it. */
    reach: 2.3,
    angle: 26 * deg,
    /** The most it may be above or below the middle of the view. */
    steep: 68 * deg,
    /** The last stretch, eased into the exact place. */
    settleFrom: 1.1,
    settleMin: 0.75,
    /** Leaving something reached with a button: this far back from it. Something clicked returns you to where you stood. */
    stepBack: 0.9,
    /** Looking slightly alive while using something: share of the pointer's way from the middle, sideways and up. */
    alive: [0.05, 0.028] as const,
    /** How much of the space beside its panel a poster (or a book, later) fills, and the lens for it, degrees. */
    fill: 0.86,
    fov: 42,
  },
  scroll: {
    /** One wheel notch is about 100 px, whatever the browser reports. No single event counts for more than `most`. */
    line: 34,
    page: 300,
    most: 120,
    /** While using something: scrolling back this far lets go. A little over two notches. */
    letGo: 260,
    /** How far the eyes have moved back by then, and how far leaning in can go. */
    out: 0.42,
    in: 0.16,
    /** After this long without scrolling, a view that was eased out settles back. */
    rest: 0.2,
    back: 0.22,
    follow: 0.07,
    /** Walking: metres per px, and the most that can be stored up. */
    walk: 0.003,
    store: 1,
    /** A flick and its momentum are one gesture until it has been this quiet. The gesture that lets go, or that arrives, does nothing else. */
    quiet: 0.24,
    /** Late momentum: events weaker than the one before, or weaker than a wheel notch, still count as the same flick for this long. */
    tail: 1.5,
    notch: 60,
    /** Trackpad pinches arrive as very small wheel steps; two fingers on glass as px between them. */
    pinchWheel: 7,
    pinchTouch: 1.6,
  },
  /** px that the page itself covers while a poster is open. The panel's own sizes are in posters/posters.module.css: change both. */
  panel: {
    header: 84,
    phoneHeader: 66,
    /** Up to this width a panel is a sheet from below, over this share of the height. */
    phone: 767,
    sheet: 0.56,
    low: 500,
    lowWidth: 336,
    share: 0.32,
    least: 336,
    most: 432,
    margin: 24,
  },
  click: {
    /** More movement than this is a drag. */
    slop: 6,
  },
  sound: {
    /** The record is at full level this close to it and at its lowest this far away. */
    near: 1.6,
    far: 7.5,
    low: 0.42,
  },
}

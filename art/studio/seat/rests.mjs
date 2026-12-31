// Where the hands rest, for fit.mjs. Room axes, metres: x away from him, z to his right.
/** at: under the middle of his shoulders. eyes: where the page looks from, wide and on a phone; fit.mjs keeps the outer finger segments in sight from there. */
export const SEATS = {
  desk: { at: [0.94, -0.04], turn: -98, body: [0, 1.0, 0.07], elbow: [0.05, -1, 0.22], eyes: [[0.95, 1.25, -0.12]] },
  keys: { at: [0.86, -0.52], turn: -84, body: [0, 1.0, 0.07], elbow: [0.05, -1, 0.22], eyes: [[0.84, 1.24, -0.4], [0.96, 1.2, -0.56]] },
}
/** What stands up from the STOLEY-01's face: x, z, top and radius of each knob. A hand goes over them, not through. */
export const KNOBS = [[1.2991, -0.0054, 0.7803, 0.0202], [1.2995, 0.074, 0.7757, 0.0132], [1.2995, 0.1534, 0.7757, 0.0132], [1.4397, -0.168, 0.8079, 0.0082], [1.4072, -0.168, 0.7989, 0.0082], [1.3747, -0.168, 0.7898, 0.0082], [1.3422, -0.168, 0.7807, 0.0082]]
/** A hand that does nothing: spread and three bends for index to little finger, then the thumb's three turns. The model's own fingers are a little bent
 *  already and stand apart: the first numbers draw them together. */
export const RELAXED = [15, 12, 32, 16, 1, 13, 36, 18, -7, 15, 36, 18, -13, 18, 28, 14, -4, -15, 12, 0, -2, 5, 6, 0, 0]

const PAD = [0.77237, 0.78145], ROW = [1.3429, 1.3754], STEP = [-0.1127, -0.0941, -0.0755, -0.0569, -0.0333, -0.0147, 0.0039, 0.0225, 0.0461, 0.0647, 0.0833, 0.1019, 0.1255, 0.1441, 0.1627, 0.1813]
/** A fingertip over a pad: row 0 is BASS, 1 is CLAP; `up` in mm over it; `off` towards the far edge, in mm. */
const pad = (row, step, up, off = 0) => [ROW[row] + off / 1000, STEP[step], PAD[row] + up / 1000, 0.005]
const C2 = -0.67 - 0.30029, KEY = 0.0231585, IVORY = 0.7945
/** A fingertip on a white key, counted from C2 = 0: C3 is 7, C4 is 14. `x`: how far along the key from its front edge, mm. */
const key = (n, x, up = 0) => [1.2594 + x / 1000, C2 + (n + 0.5) * KEY, IVORY + up / 1000, 0.004]

const LONG = { 1: 4, 2: -18, 3: -9, 5: 4, 6: -20, 7: -10, 9: 4, 10: -20, 11: -10, 13: 2, 14: -14, 15: -7 }          // longer, flatter fingers than those of a hand in the lap

/** Ben's choice of the two pairs. `show`: how long the two outer segments of index, middle and ring finger look from the eyes, at least. */
export const RESTS = {
  // over BASS, the middle finger reaching the edge of CLAP, the heel of the hand near the front lip
  desk: { seat: 'desk', slack: 0.004, show: [0.013, 0.011],
    left: { wrist: [1.15, 0.812, -0.095], yaw: 0, pitch: 3, roll: -8, show: [0.011, 0.007], heel: 0.77, like: LONG, tips: [[1.283, -0.04, 0.774, 0.014], pad(0, 3, 8, 3), pad(1, 2, 7, -9), pad(0, 1, 13, 2), pad(0, 0, 11, -8)] },
    right: { wrist: [1.148, 0.812, 0.1], yaw: 10, pitch: 3, roll: -6, heel: 0.77, like: LONG, tips: [[1.283, 0.026, 0.773, 0.014], pad(0, 8, 7, 3), pad(1, 9, 10, -9), pad(0, 10, 7, 8), pad(0, 11, 10, -8)] } },
  // five-finger position, C3 to G3 and C4 to G4, the left hand just off the keys
  keys: { seat: 'keys', slack: 0.003, far: [1.264, 1.3012], show: [0.013, 0.011],
    left: { wrist: [1.115, 0.82, -0.765], yaw: 8, pitch: 1, roll: -5, heel: 0.784, like: LONG, tips: [key(11, 8, 3), key(10, 29, 5), key(9, 34, 3), key(8, 31, 6), key(7, 16, 4)] },
    right: { wrist: [1.12, 0.82, -0.594], yaw: -9, stiff: 1.2, pitch: 1, roll: -4, show: [0.009, 0.0075], heel: 0.784, like: LONG, tips: [key(14, 7, 0), key(15, 29, 3), key(16, 34, 0), [...key(17, 31, 4), 0.006], [...key(18, 13, 0.5), 0.014]] } },
}

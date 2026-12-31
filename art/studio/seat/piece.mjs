// What he plays at the keyboard until there is something of Stoley's: an original demo phrase, eight bars, made for this page. Not his music.
// A note: sixteenth it starts on, how many it lasts, MIDI number, finger (1 thumb to 5 little finger), loudness.
const bar = (n, list) => list.map(([at, ...x]) => [n * 16 + at, ...x])
// the right hand plays an octave above what is written here, in front of its own shoulder
const UP = 12, chord = (at, len, notes, fingers, loud) => notes.map((m, i) => [at, len, m + UP, fingers[i], loud * (i === notes.length - 1 ? 1 : 0.86)])
// Am7, Fmaj7, Cmaj7, G over the left hand's roots: three notes, each hand position close to the last
const Am = [[60, 64, 67], [1, 3, 5]], F = [[60, 64, 69], [1, 2, 5]], C = [[59, 64, 67], [1, 3, 5]], G = [[59, 62, 67], [1, 2, 5]]
const stabs = (c) => [...chord(0, 2, ...c, 0.86), ...chord(3, 2, ...c, 0.62), ...chord(6, 3, ...c, 0.78), ...chord(10, 4, ...c, 0.7)]
const line = (...n) => n.map(([m, f, loud], i) => [6 + 2 * i, 2, m + UP, f, loud])
// before a wide way to the next bar he leaves out the last note
const low = (root, fifth) => [[0, 5, root, 5, 0.8], [6, 3, fifth, 1, 0.55], [10, 2, root, 5, 0.66], ...(root === 48 ? [] : [[13, 2, fifth, 1, 0.5]])]
export const PIECE = {
  tempo: 128, swing: 54, bars: 8,
  right: [
    ...bar(0, stabs(Am)), ...bar(1, stabs(F)), ...bar(2, stabs(C)),
    ...bar(3, [...chord(0, 4, ...G, 0.84), ...line([64, 1, 0.6], [67, 2, 0.64], [69, 3, 0.7], [72, 5, 0.8])]),
    ...bar(4, stabs(Am)), ...bar(5, stabs(F)), ...bar(6, stabs(C)),
    ...bar(7, [...chord(0, 4, ...G, 0.84), ...line([72, 5, 0.8], [71, 4, 0.7], [69, 3, 0.68], [64, 1, 0.62])]),
  ],
  left: [45, 41, 48, 43, 45, 41, 48, 43].flatMap((r, i) => bar(i, low(r, r + 7))),
}

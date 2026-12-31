import type { Release } from '../proto-a/content'

const side = 512, mm = side / 100, line = side / 2 + 5.6 * mm
const caps = (c: CanvasRenderingContext2D) => c.measureText('H').actualBoundingBoxAscent

// The middle colour along the cover's lower and left edge: the paper its
// own artwork seems to be printed on.
function edge(img: HTMLImageElement) {
  const small = document.createElement('canvas')
  small.width = small.height = 32
  const c = small.getContext('2d', { willReadFrequently: true })!
  c.drawImage(img, 0, 0, 32, 32)
  const d = [c.getImageData(0, 29, 32, 2).data, c.getImageData(0, 0, 2, 32).data]
  return [0, 1, 2].map(k => {
    const all = d.flatMap(a => Array.from(a).filter((_, i) => i % 4 === k)).sort((a, b) => a - b)
    return all[all.length >> 1]
  })
}

// The printed label of a record, 100 mm across: the cover's art above the
// line, title, artist, label and year below it. All of it is catalogue data.
export async function drawLabel(r: Release, img: HTMLImageElement | null, panel: HTMLElement) {
  const style = getComputedStyle(panel)
  const font = (n: string) => style.getPropertyValue(n).trim() || 'sans-serif'
  const display = font('--display'), text = font('--text')
  await Promise.all([display, text].map(f => document.fonts.load(`40px ${f}`).catch(() => [])))
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = side
  const c = canvas.getContext('2d')!
  const paper = img ? edge(img) : [233, 222, 199]
  const ink = paper[0] + paper[1] + paper[2] < 474 ? '#e7dabf' : '#1f1b19'
  c.fillStyle = `rgb(${paper})`
  c.fillRect(0, 0, side, side)
  if (img) {
    c.save()
    c.beginPath()
    c.rect(0, 0, side, line)
    c.clip()
    c.drawImage(img, 0, side / 2 - 72.3 * mm, side, side)
    c.restore()
  }
  c.fillStyle = c.strokeStyle = ink
  c.lineWidth = .35 * mm
  c.beginPath()
  c.arc(side / 2, side / 2, 49.2 * mm, 0, 7)
  c.moveTo(0, line)
  c.lineTo(side, line)
  c.stroke()
  c.textAlign = 'center'
  const rows: [string, number, number, string][] = [
    [r.title.toUpperCase(), 5.2, 16.6, display],
    [['Stoley', r.by].filter(Boolean).join(' ').toUpperCase(), 3, 23.6, display],
    [r.label, 2.7, 30.2, text],
    [`${r.type}  ${r.year}`, 2.7, 35.8, text],
  ]
  for (const [words, cap, y, family] of rows) {
    c.font = `100px ${family}`
    let size = cap * mm * 100 / caps(c)
    const room = (2 * Math.sqrt(47 ** 2 - (y + 1) ** 2) - 4) * mm
    c.font = `${size}px ${family}`
    size *= Math.min(1, room / c.measureText(words).width)
    c.font = `${size}px ${family}`
    c.fillText(words, side / 2, side / 2 + y * mm + caps(c) / 2)
  }
  return canvas
}

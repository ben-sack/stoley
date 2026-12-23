/** Original alignment chart. Draw once, then animate the timing mark on the GPU. */
export function testCard() {
  const canvas = document.createElement('canvas')
  canvas.width = 768
  canvas.height = 576
  const c = canvas.getContext('2d')!
  const ivory = '#fff1cd', teal = '#15383d', ink = '#101c24'
  function rect(x: number, y: number, w: number, h: number, color: string) {
    c.fillStyle = color
    c.fillRect(x, y, w, h)
  }
  function circle(x: number, y: number, radius: number, color: string) {
    c.beginPath()
    c.arc(x, y, radius, 0, Math.PI * 2)
    c.fillStyle = color
    c.fill()
  }
  function grid(color: string) {
    for (let i = 0; i <= 16; i++) {
      rect(i * 48 - 1, 0, 2, 576, color)
      rect(0, i * 48 - 1, 768, 2, color)
    }
  }

  rect(0, 0, 768, 576, teal)
  grid('#568481')
  for (const x of [112, 656]) {
    for (const y of [105, 471]) {
      circle(x, y, 38, ivory)
      circle(x, y, 34, teal)
      rect(x - 45, y - 1, 90, 2, ivory)
      rect(x - 1, y - 45, 2, 90, ivory)
      circle(x, y, 11, '#ff9464')
    }
  }
  circle(384, 288, 254, ivory)
  circle(384, 288, 248, ink)
  c.save()
  circle(384, 288, 242, '#aac9b7')
  c.clip()
  grid('#648886')
  rect(380, 40, 8, 500, ink)
  for (let i = 0; i < 31; i++) {
    rect(144 + 16 * i, 114, 8, 22, ink)
    rect(144 + 16 * i, 425, 8, 16, ink)
  }
  const colors = ['#ef8762', '#f8bf54', '#ebdb84', '#80cb93', '#69ccd1', '#6486c3', '#bd7396']
  colors.forEach((color, i) => rect(139 + i * 70, 136, 70, 100, color))
  for (let i = 0; i < 8; i++) rect(144 + i * 60, 348, 60, 77, `hsl(48, 12%, ${96 - i * 12}%)`)
  rect(260, 452, 248, 32, ink)
  c.restore()

  rect(35, 228, 698, 123, ivory)
  rect(35, 234, 698, 111, ink)
  c.textAlign = 'center'
  c.fillStyle = ivory
  c.font = '900 64px Arial, sans-serif'
  c.fillText('TEST SIGNAL', 384, 291)
  c.font = 'bold 31px Arial, sans-serif'
  c.fillStyle = '#ffc577'
  c.fillText('PLACEHOLDER  /  NOT STOLEY’S', 384, 330)
  return canvas
}

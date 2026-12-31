// art/studio/WEB.md. Keep Three's original AgX function for other renderers.
export function studioTone(source: string, tone: { pivot: number; contrast: number; gamma: number }) {
  const start = source.indexOf('vec3 AgXToneMapping')
  const agx = source.slice(start, source.indexOf('\n}', start) + 2)
  const log = 'color = ( color - AgxMinEv ) / ( AgxMaxEv - AgxMinEv );'
  const slot = 'vec3 CustomToneMapping( vec3 color ) { return color; }'
  if (!agx.includes(log) || !agx.includes('vec3( 2.2 )') || !source.includes(slot))
    throw new Error('Studio tone mapping requires the expected Three.js AgX and CustomToneMapping shaders')
  const p = tone.pivot.toFixed(5)
  const curve = agx.replace('AgXToneMapping', 'CustomToneMapping')
    .replace(log, log + ' color = (color - ' + p + ') * ' + tone.contrast.toFixed(4) + ' + ' + p + ';')
    .replace('vec3( 2.2 )', 'vec3( ' + tone.gamma.toFixed(2) + ' )')
  return source.replace(slot, () => curve)
}

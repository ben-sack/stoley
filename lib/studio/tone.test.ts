import assert from 'node:assert/strict'
import { test } from 'node:test'
import { ShaderChunk } from 'three'
import { tone } from '../../public/studio/scene.json'
import { studioTone } from './tone'

test('the exported AgX look replaces only the custom slot', () => {
  const source = ShaderChunk.tonemapping_pars_fragment
  const graded = studioTone(source, tone)
  const slot = 'vec3 CustomToneMapping( vec3 color ) { return color; }'
  const custom = graded.slice(graded.indexOf('vec3 CustomToneMapping'))
  assert.ok(custom.includes('color = (color - 0.60606) * 1.2000 + 0.60606;'))
  assert.ok(custom.includes('vec3( 2.40 )'))
  assert.equal(graded.replace(/vec3 CustomToneMapping[\s\S]*?\n}/, slot), source)
  assert.equal(ShaderChunk.tonemapping_pars_fragment, source)
})

test('uses manifest values and rejects a changed AgX implementation', () => {
  const source = ShaderChunk.tonemapping_pars_fragment
  const changed = studioTone(source, { pivot: .5, contrast: 1.3, gamma: 2.6 })
  assert.ok(changed.includes('color = (color - 0.50000) * 1.3000 + 0.50000;'))
  assert.ok(changed.includes('vec3( 2.60 )'))
  assert.throws(() => studioTone(source.replace('AgXToneMapping', 'unknown'), tone), /AgX/)
})

import { useLayoutEffect } from 'react'
import { useThree } from '@react-three/fiber'
import * as T from 'three'
import type { Groove } from '@/lib/studio/groove/player'
import { channel } from '@/lib/studio/groove/state'

// The needles in the rack follow the beat, in the frames its lights already
// ask for. Where the model left them is their rest.
const LOUD = [.5, .12, .3, .28]
const NEEDLES = { vu_la2a: .735, vu_1176: .55 }

export default function Meters({ groove, root }: { groove: Groove; root: T.Object3D }) {
  const invalidate = useThree(s => s.invalidate)
  useLayoutEffect(() => {
    const needles = Object.entries(NEEDLES).flatMap(([name, rest]) => {
      const o = root.getObjectByName(name)
      return o ? [{ o, rest, value: rest, home: o.quaternion.clone() }] : []
    })
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)')
    const turn = new T.Quaternion(), axis = new T.Vector3(0, 1, 0)
    function show() {
      const tick = motion.matches ? null : groove.currentTick()
      const { values, muted } = groove.get().settings
      const loud = tick ? LOUD.reduce((sum, l, i) => sum + (tick.hits[i] && !muted[i] ? l * values[channel(i)] / 100 : 0), 0) * values.level / 100 : 0
      for (const n of needles) {
        // A meter rises faster than it falls. Full scale is 70 degrees.
        const to = Math.min(.92, .12 + 1.1 * loud)
        n.value = tick ? n.value + (to - n.value) * (to > n.value ? .6 : .3) : n.rest
        n.o.quaternion.copy(n.home).multiply(turn.setFromAxisAngle(axis, T.MathUtils.degToRad(70 * (n.rest - n.value))))
      }
      invalidate()
    }
    const off = groove.onStep(show)
    motion.addEventListener('change', show)
    return () => {
      off()
      motion.removeEventListener('change', show)
      needles.forEach(n => n.o.quaternion.copy(n.home))
    }
  }, [groove, root, invalidate])
  return null
}

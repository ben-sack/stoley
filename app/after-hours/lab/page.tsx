import type { Metadata } from 'next'
import Room from '@/components/after-hours/Room'

// For tests and work on the room: the fixed views, without walking. Visitors use /room.
export const metadata: Metadata = { title: 'Lab | Stoley', robots: { index: false, follow: false } }

export default function Page() { return <Room /> }

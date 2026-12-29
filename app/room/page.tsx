import type { Metadata } from 'next'
import Room from '@/components/after-hours/Room'

// Not for search engines while test records and missing dates are still in it (npm run check:launch).
export const metadata: Metadata = { title: 'The room | Stoley', description: 'His records, the turntable, the TV and a pool table.', robots: { index: false, follow: true } }

export default function Page() { return <Room free /> }

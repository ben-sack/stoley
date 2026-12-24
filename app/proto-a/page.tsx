import type { Metadata } from 'next'
import localFont from 'next/font/local'
import Page from '@/components/proto-a/Page'
import './proto-a.css'

// Special Gothic by Alistair McCready. SIL Open Font License 1.1, see components/proto-a/fonts/OFL.txt
const display = localFont({ src: '../../components/proto-a/fonts/expanded.woff2', weight: '400', variable: '--display', display: 'swap', adjustFontFallback: false, fallback: ['Verdana', 'sans-serif'] })
const condensed = localFont({ src: '../../components/proto-a/fonts/condensed.woff2', weight: '400', variable: '--condensed', display: 'swap', preload: false, adjustFontFallback: false, fallback: ['Impact', 'sans-serif'] })
const text = localFont({ src: '../../components/proto-a/fonts/text.woff2', weight: '400 700', variable: '--text', display: 'swap', fallback: ['Arial', 'sans-serif'] })

export const metadata: Metadata = {
  title: 'Stoley, house DJ and producer from Los Angeles', description: 'House DJ and producer from Los Angeles, and founder of ClubView Records. Music, shows, press kit and booking.',
  robots: { index: false, follow: false }, openGraph: { title: 'Stoley', description: 'House DJ and producer from Los Angeles.', type: 'website' },
}

export default function ProtoA() { return <div className={`pa ${display.variable} ${condensed.variable} ${text.variable}`}><Page /></div> }

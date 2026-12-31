import { existsSync } from 'node:fs'
import type { Metadata } from 'next'
import localFont from 'next/font/local'
import Sessions from '@/components/studio/Sessions'
import '../../page.css'
import './studio.css'

const display = localFont({ src: '../../../components/proto-a/fonts/expanded.woff2', variable: '--display', adjustFontFallback: false })
const condensed = localFont({ src: '../../../components/proto-a/fonts/condensed.woff2', variable: '--condensed', adjustFontFallback: false, preload: false })
const text = localFont({ src: '../../../components/proto-a/fonts/text.woff2', variable: '--text', weight: '400 700', adjustFontFallback: false })

export const metadata: Metadata = {
  title: 'Stoley · Studio Sessions', robots: { index: false, follow: false },
}

// The clip's sound is not in the public repo until it is cleared.
const audio = existsSync(process.cwd() + '/public/studio/open/stage.m4a')

export default function Lab() {
  return <div className={['pa studio', display.variable, condensed.variable, text.variable].join(' ')}><Sessions audio={audio} /></div>
}

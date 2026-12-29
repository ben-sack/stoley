import { existsSync } from 'fs'
import { join } from 'path'
import Experience from '@/components/after-hours/Experience'
import { ITEMS } from '@/lib/after-hours/content'

const poster = '/after-hours/poster.webp'
const hasPoster = existsSync(join(process.cwd(), 'public', poster))

/** The 3D room with its stand-in picture, and the list of records for a browser without JavaScript. */
export default function Room({ free = false }: { free?: boolean }) {
  return (
    <main className="fixed inset-0 overflow-hidden bg-[#0d0b09]">
      {hasPoster && <div aria-hidden className="absolute inset-0 bg-cover bg-center" style={{ backgroundImage: `url(${poster})` }} />}
      <Experience free={free} />
      <noscript>
        <div className="absolute inset-0 overflow-y-auto bg-[#171411] p-6 font-mono text-[#F1E6D2]">
          <p>The listening room needs JavaScript. These are the records in it.</p>
          <ul className="mt-4">{ITEMS.filter((i) => !i.fixture).map((i) => <li key={i.id}>{i.title}: {i.meta}</li>)}</ul>
        </div>
      </noscript>
    </main>
  )
}

import type { Line, ToCome } from '../posters/content'

export type Book = 'green' | 'brown'
export const titles = { green: 'On the road', brown: 'The records' }

// Stoley's press photos supplied by Ben, web copies in AH_ASSETS/gen/books.
// Captions verbatim from the supplied filenames. Replace the whole toCome() before launch.
const toCome = (words: string): ToCome => ({ toCome: words })
export const credit: Line = toCome('Photo credits to come')

const boston = 'Roadrunner, Boston, FISHER Tour'
const daytrip = 'DayTrip In the Park with SIDEPIECE & LOVRA, Los Angeles'
export const road = [
  { id: 'boston-1', caption: boston, alt: 'Amber spotlights fan out above the decks and the crowd.' },
  { id: 'boston-2', caption: boston, alt: 'From behind the DJ, two white beams fall on the audience.' },
  { id: 'daytrip-1', caption: daytrip, alt: 'The DJ faces the camera with arms raised under a green canopy.' },
  { id: 'daytrip-2', caption: daytrip, alt: 'Fans wave above the crowd beneath mirror balls in the trees.' },
  { id: 'exchange-1', caption: 'Night Trip, Exchange LA', alt: 'Blue lights cross beneath a pink Night Trip sign.' },
  { id: 'cruise-1', caption: 'Friendship Cruise Festival, Miami to Belize', alt: 'The booth stands below a screen lit up with Stoley’s name.' },
]
export const print = (id: string, small = false) => `/after-hours/books/${id}${small ? '-thumb' : ''}.webp`

export interface Release {
  title: string
  year: number
  type: 'Single' | 'EP'
  label: string
  site: 'Spotify' | 'SoundCloud'
  href: string
  cover?: string
}

// docs/after-hours/roadmap.md, Releases. Annie follows Ben's label correction.
export const releases: Release[] = [
  { title: 'Twilight Zone', year: 2026, type: 'Single', label: 'ClubView Records', site: 'Spotify', href: 'https://open.spotify.com/track/4inrAwk18FsTHlnRdOZ44w', cover: '/after-hours/books/twilight-zone.webp' },
  { title: 'Seeking Pleasure', year: 2025, type: 'Single', label: 'Insomniac\'s In / Rotation', site: 'Spotify', href: 'https://open.spotify.com/track/03eCZwVZ6nWfeXqDqiqwZF', cover: '/covers/seeking-pleasure.jpg' },
  { title: 'Annie', year: 2024, type: 'Single', label: 'ClubView Records', site: 'Spotify', href: 'https://open.spotify.com/track/1Sc2fUIyWVFJ8OCYytsdHu', cover: '/covers/annie.jpg' },
  { title: 'Push That', year: 2024, type: 'Single', label: 'Fisher\'s Catch & Release', site: 'Spotify', href: 'https://open.spotify.com/track/1xOYdelTPr55KdHr3iiojn', cover: '/covers/push-that.jpg' },
  { title: 'Two Times / Pow Pow, w/ Hank K', year: 2023, type: 'EP', label: 'ClubView Records', site: 'SoundCloud', href: 'https://soundcloud.com/clubview-records/sets/hank-k-stoley-two-times-pow-pow-ep' },
  { title: 'Brrr', year: 2023, type: 'Single', label: 'Independent', site: 'Spotify', href: 'https://open.spotify.com/track/2Rg7VlKADtSHzwI6pleOpG', cover: '/covers/brrr.jpg' },
  { title: 'Kilimanjaro', year: 2023, type: 'Single', label: 'Independent', site: 'Spotify', href: 'https://open.spotify.com/track/4iZkI97FKipyhzJYGBhd7G', cover: '/covers/kilimanjaro.jpg' },
  { title: 'Forget Her', year: 2023, type: 'Single', label: 'Independent', site: 'Spotify', href: 'https://open.spotify.com/track/1Xyw8fYljNs8uFCSQrH3E3', cover: '/covers/forget-her.jpg' },
  { title: 'Yesu', year: 2023, type: 'Single', label: 'Independent', site: 'Spotify', href: 'https://open.spotify.com/track/1EAP7GO8LDFeaZf8ZlQ1Ym', cover: '/covers/yesu.jpg' },
  { title: 'Let It Whip', year: 2023, type: 'Single', label: 'Independent', site: 'Spotify', href: 'https://open.spotify.com/track/1Y4qvnKPHbiaR6z8p5wp5q', cover: '/covers/let-it-whip.jpg' },
  { title: 'Here We Go Again', year: 2023, type: 'Single', label: 'Independent', site: 'Spotify', href: 'https://open.spotify.com/track/7LG4NjxcFqOn7MVB1UB2f6', cover: '/covers/here-we-go-again.jpg' },
  { title: 'Lies to be Told', year: 2022, type: 'Single', label: 'Independent', site: 'Spotify', href: 'https://open.spotify.com/track/3QcdSpI1VQ6lhWhllMFHY5', cover: '/covers/lies-to-be-told.jpg' },
  { title: 'Back to the Funk', year: 2022, type: 'Single', label: 'Independent', site: 'Spotify', href: 'https://open.spotify.com/track/0eHBcVWHOJkZjYP2dGc6bN', cover: '/covers/back-to-the-funk.jpg' },
  { title: 'Slave', year: 2022, type: 'Single', label: 'Independent', site: 'Spotify', href: 'https://open.spotify.com/track/2udKTrPokflrYVw7GDAZv3', cover: '/covers/slave.jpg' },
  { title: 'Shake That Thang!', year: 2022, type: 'Single', label: 'Independent', site: 'Spotify', href: 'https://open.spotify.com/track/5krI5TKu7yKG8t9C9d7uLU', cover: '/covers/shake-that-thang.jpg' },
]

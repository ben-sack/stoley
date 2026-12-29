// Website prototype A: every fact on the page, with its source. Nothing is on the page that is not here or in the After Hours content files.
//   epk = stoley-epk.pdf    roadmap = docs/after-hours/roadmap.md    posters, books = lib/after-hours/posters/content.ts, lib/after-hours/books/content.ts
import { releases as facts } from '@/lib/after-hours/books/content'
import { POSTERS, type PosterId } from '@/lib/after-hours/posters/content'

export interface Release { id: string; title: string; by?: string; year: number; type: string; label: string; site: 'Spotify' | 'SoundCloud'; href: string; cover: string | null; video?: string }
const slug = (t: string) => t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
export const releases: Release[] = facts.map((r) => {
  const [title, by] = r.title.split(', w/ ')
  const id = slug(title)
  return { ...r, id, title, by: by && `with ${by}`, cover: r.cover ? `/proto-a/covers/${id}.webp` : null, video: id === 'twilight-zone' ? 'https://www.youtube.com/watch?v=9YYlzaRv_uU' : undefined } // roadmap, "CRT lounge"
})

// roadmap, "DJ booth"
export const sets = [
  { title: 'Live at Lightning in a Bottle 2026', site: 'SoundCloud', href: 'https://soundcloud.com/stoleyyyyy/stoley-live-lightning-in-a' },
  { title: 'Live at Brooklyn Navy Yard w/ FISHER', site: 'SoundCloud', href: 'https://soundcloud.com/stoleyyyyy/stoley-live-brooklyn-navy-yard' },
  { title: 'Live at Würstküche Venice', site: 'SoundCloud', href: 'https://soundcloud.com/stoleyyyyy/stoley-live-wurstkuche-venice-w-clubview-records' },
  { title: 'Friday Selects, a playlist', site: 'Spotify', href: 'https://open.spotify.com/playlist/2f9ab2rK1s4bDzGSfEU38c' },
]

// roadmap, "Bar"
export const socials = [
  { name: 'Instagram', href: 'https://www.instagram.com/stoleyyyyy/' },
  { name: 'TikTok', href: 'https://tiktok.com/@stoleyyyyy' },
  { name: 'Spotify', href: 'https://open.spotify.com/artist/3zhrErhSD05oqdDKVs8UVR' },
  { name: 'SoundCloud', href: 'https://soundcloud.com/stoleyyyyy' },
  { name: 'Beatport', href: 'https://www.beatport.com/artist/stoley/1074709' },
  { name: 'YouTube', href: 'https://www.youtube.com/@ClubViewRecords' },
]
export const clubview = { instagram: 'https://www.instagram.com/clubviewrecords/', view: 'https://theview.la/', promos: 'https://tstack.app/stoley' }
export const booking = { name: 'Michael Sack', email: 'michaelsackmusic@gmail.com' } // epk, "Booking & contact"

// ------------------------------------------------------------------ shows
export interface Media { kind: 'photo' | 'clip'; src: string; still?: string; w: number; h: number; alt: string; caption?: string }
export interface Night { id: string; title: string; place: string; text: string[]; front: { src: string; w: number; h: number; alt: string }; print?: boolean; ours?: boolean; media: Media[]; links: { label: string; href: string }[] }

const OURS: PosterId[] = ['pinnacle', 'sound', 'brooklyn', 'london'] // designed for After Hours from press photos (posters)
const fromPoster = (id: PosterId, title?: string): Night => {
  const p = POSTERS[id]
  return { id, title: title ?? p.title, place: p.place, text: p.text, ours: OURS.includes(id), links: p.links, front: { src: p.poster.src, w: p.poster.width, h: p.poster.height, alt: p.poster.alt },
    media: p.media.map((m) => ({ kind: m.kind, src: m.src, still: m.kind === 'clip' ? m.still : undefined, w: m.width, h: m.height, alt: m.alt, caption: id === 'sound' ? m.caption : undefined })) }
}
const book = (n: string, w: number, h: number, alt: string): Media => ({ kind: 'photo', src: `/after-hours/books/${n}.webp`, w, h, alt })
const clip = (n: string, alt: string): Media => ({ kind: 'clip', src: `/proto-a/clips/${n}.mp4`, still: `/proto-a/clips/${n}.webp`, w: 540, h: 960, alt })
const thumb = (n: string, w: number, h: number, alt: string) => ({ src: `/after-hours/books/${n}-thumb.webp`, w, h, alt })

export const nights: Night[] = [
  fromPoster('pinnacle'), fromPoster('brooklyn'), fromPoster('london'), fromPoster('sound'), fromPoster('bridge'), fromPoster('artique', 'Lightning in a Bottle'),
  // names: captions in books, taken from the supplied file names; cities: epk, "Played"
  { id: 'roadrunner', title: 'Roadrunner', place: 'Boston, MA', text: ['On FISHER’s tour.'], print: true, links: [], front: thumb('boston-1', 1080, 720, 'Amber spotlights fan out above the decks and the crowd at Roadrunner, Boston.'),
    media: [clip('roadrunner', 'Stoley at the decks from behind in blue light, facing the hall.'), book('boston-1', 1080, 720, 'Amber spotlights fan out above the decks and the crowd.'), book('boston-2', 1069, 1600, 'From behind the DJ, two white beams fall on the audience.')] },
  { id: 'daytrip', title: 'DayTrip In the Park', place: 'Downtown LA, CA', text: ['With SIDEPIECE and LOVRA.'], print: true, links: [], front: thumb('daytrip-1', 1600, 1067, 'Stoley faces the camera with arms raised under a green canopy at DayTrip.'),
    media: [book('daytrip-1', 1600, 1067, 'Stoley faces the camera with arms raised under a green canopy.'), book('daytrip-2', 1280, 1600, 'Fans wave above the crowd beneath mirror balls in the trees.')] },
  { id: 'exchange', title: 'Night Trip', place: 'Exchange LA', text: [], print: true, links: [], front: thumb('exchange-1', 1600, 1066, 'Blue lights cross beneath a pink Night Trip sign at Exchange LA.'), media: [book('exchange-1', 1600, 1066, 'Blue lights cross beneath a pink Night Trip sign.')] },
  { id: 'cruise', title: 'Friendship Cruise', place: 'Miami to Belize', text: [], print: true, links: [], front: thumb('cruise-1', 1600, 1067, 'The booth stands below a screen lit up with Stoley’s name on the Friendship Cruise.'), media: [book('cruise-1', 1600, 1067, 'The booth stands below a screen lit up with Stoley’s name.')] },
  { id: 'echostage', title: 'Echostage', place: 'Washington, DC', text: [], print: true, links: [], front: { src: '/proto-a/clips/echostage.webp', w: 540, h: 960, alt: 'Stoley from behind at Echostage, one hand raised to the crowd.' }, media: [clip('echostage', 'Stoley from behind, in a white and green jacket, raising a hand to the crowd.')] },
]

// epk, "Played", in its order, then the two nights that are only in the posters and books
export const played: { venue: string; city: string; night?: string }[] = [
  { venue: 'EDC Las Vegas', city: 'Las Vegas, NV' }, { venue: 'Bonnaroo', city: 'Manchester, TN' }, { venue: 'Gunnersbury Park', city: 'London, UK', night: 'london' }, { venue: 'UNVRS', city: 'Ibiza, ES' },
  { venue: 'Brooklyn Navy Yard', city: 'Brooklyn, NY', night: 'brooklyn' }, { venue: 'Lightning in a Bottle', city: 'Kern County, CA', night: 'artique' }, { venue: 'Echostage', city: 'Washington, DC', night: 'echostage' },
  { venue: 'The Pinnacle', city: 'Nashville, TN', night: 'pinnacle' }, { venue: 'Factory Town', city: 'Miami, FL' }, { venue: 'Roadrunner', city: 'Boston, MA', night: 'roadrunner' }, { venue: 'Sound Nightclub', city: 'Los Angeles, CA', night: 'sound' },
  { venue: 'Daytrip in the Park', city: 'Downtown LA, CA', night: 'daytrip' }, { venue: 'Friendship Cruise', city: 'Miami to Belize', night: 'cruise' }, { venue: 'Shabang', city: 'San Luis Obispo, CA' },
  { venue: '6th Street Bridge', city: 'Los Angeles, CA', night: 'bridge' }, { venue: 'Exchange LA', city: 'Los Angeles, CA', night: 'exchange' },
]

// ------------------------------------------------------------------ clips for the television. All without sound
export interface Clip { id: string; title: string; place: string; /** middle of the 4:3 cut that the television shows, from the top */ mid: number; w: number; h: number }
export const clips: Clip[] = [
  { id: 'brooklyn', title: 'Brooklyn Store House', place: 'New York', mid: 0.62, w: 540, h: 960 },
  { id: 'roadrunner', title: 'Roadrunner', place: 'Boston, on FISHER’s tour', mid: 0.35, w: 540, h: 960 },
  { id: 'clubview-wurstkuche-1', title: 'ClubView at Würstküche', place: 'Venice, Los Angeles', mid: 0.5, w: 960, h: 540 },
  { id: 'daytrip', title: 'DayTrip', place: 'Los Angeles', mid: 0.27, w: 540, h: 960 },
  { id: 'pinnacle', title: 'The Pinnacle', place: 'Nashville, on FISHER’s tour', mid: 0.7, w: 576, h: 720 },
  { id: 'echostage', title: 'Echostage', place: 'Washington, DC', mid: 0.62, w: 540, h: 960 },
  { id: 'sound', title: 'Sound Nightclub', place: 'Los Angeles, with Deeper Purpose', mid: 0.5, w: 540, h: 960 },
  { id: 'bridge', title: '6th Street Bridge', place: 'Los Angeles, a Stranger Than night', mid: 0.34, w: 540, h: 960 },
  { id: 'clubview-wurstkuche-2', title: 'ClubView at Würstküche, later on', place: 'Venice, Los Angeles', mid: 0.5, w: 960, h: 540 },
]

// ------------------------------------------------------------------ press kit. Biography: epk, word for word
export const bio = [
  'Stoley is a Los Angeles DJ, producer and tastemaker whose sound is built for the dance floor: rolling, funk-soaked basslines, drums that hit hard, and vocals that stay in your head long after the night ends. Before tech house, he made his name in indie pop, where his previous project racked up more than 44 million Spotify streams. When he turned to house music, he brought that ear for melody and songwriting with him, and it’s been his edge ever since. Behind the decks, he’s known for his versatility. He reads every room and shapes each set to the crowd, the venue and the moment, whether that’s an intimate lounge or a festival field.',
  'The move paid off fast. Stoley has released on Catch & Release Records, joined Fisher as support on his world tour, and played to packed crowds of 7,000+ in New York City and more than 10,000 at London’s Gunnersbury Park. Along the way, his records have caught the attention of some of the genre’s biggest names, including Fisher, Chris Lake, Noizu, Wax Motif and Deeper Purpose.',
  'But Stoley isn’t only playing the scene. He’s building it.',
  'He founded ClubView Records, a label and event series based in the heart of West Los Angeles that has quickly become a home for forward-thinking house and techno. Every month, ClubView releases new music from artists around the world, giving emerging and established talent a platform to be heard.',
  'On the event side, ClubView runs two monthly residencies. The first is at Würstküche, a German bratwurst hall that had never hosted parties until ClubView took it over. Every month the team brings in the full build, from production and lighting to security, and turns it into one of the most unexpected club nights in the city. The second is at The View, ClubView’s own cocktail lounge and bar, which brings a more intimate setting to the same energy.',
  'A few times a year, ClubView scales up with larger events built around world-class talent. Like the Würstküche residency, those shows bring professional touring DJs to the city, often from the UK, giving LA crowds a taste of the sounds that rule clubs across the Atlantic.',
  'Whether he’s in the studio, behind the decks or building the next party from scratch, Stoley is helping write the next chapter of LA’s underground. The best is still ahead.',
]
export const pressPhotos = [
  { id: 'sound-portrait', name: 'Sound Nightclub, Los Angeles', w: 1600, h: 2400 }, { id: 'pinnacle-stage', name: 'The Pinnacle, Nashville', w: 2400, h: 1598 },
  { id: 'brooklyn-blue', name: 'Brooklyn Store House, New York', w: 1454, h: 2170 }, { id: 'pinnacle-bw', name: 'The Pinnacle, Nashville, black and white', w: 2400, h: 1598 },
  { id: 'daytrip-portrait', name: 'DayTrip In the Park, Los Angeles', w: 2400, h: 1600 }, { id: 'brooklyn-side', name: 'Brooklyn Store House, New York, red', w: 1548, h: 2320 },
  { id: 'roadrunner-red', name: 'Roadrunner, Boston', w: 1080, h: 720 }, { id: 'gunnersbury-park', name: 'Gunnersbury Park, London', w: 768, h: 1024 },
]

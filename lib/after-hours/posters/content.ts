// What the posters on the pool room's walls say when somebody opens them. Used by PosterPanel (3D room) and PosterList (simple view).
// Every fact has its source beside it. If the supplied material does not say it, it is not here: no guessed dates, line-ups or links between items.
// Sources:  press kit = stoley-media/presskit/stoley-epk.pdf    file = the name of a supplied photo or clip    flyer = words on the flyer itself
//           roadmap = docs/after-hours/roadmap.md, read from stoleymusic.com on 2026-12-22    Ben = said by Ben on 2026-12-23
// Dates and credits that Stoley still has to give are toCome(...). Before launch: node lib/after-hours/posters/check-placeholders.mjs lists them and fails.
// Pictures and clips: art/after-hours/make_poster_media.py. Ids match HANG in art/after-hours/scene/modules/posters.py.

export const POSTER_IDS = ['milton', 'london', 'brooklyn', 'sound', 'street', 'bridge', 'pinnacle', 'twilight', 'artique'] as const
export type PosterId = (typeof POSTER_IDS)[number]

/** A placeholder. Visitors see its words, marked as unfinished. Replace the whole toCome(...) with the real text. */
export interface ToCome { toCome: string }
export type Line = string | ToCome

export interface Picture { src: string; width: number; height: number; alt: string }
export interface Photo extends Picture { kind: 'photo'; thumb: string; caption: string }
/** Silent, and without a sound track in the file. */
export interface Clip extends Picture { kind: 'clip'; still: string; caption: string }
export interface Poster {
  id: PosterId
  title: string
  place: string
  /** Shows only. */
  dates?: Line[]
  text: string[]
  /** The poster itself, for the simple view. In the room it hangs on the wall. */
  poster: Picture
  media: (Clip | Photo)[]
  links: { label: string; href: string }[]
  credits: Line[]
}

const toCome = (words: string): ToCome => ({ toCome: words })
const at = (name: string) => `/after-hours/posters/${name}`
const poster = (id: PosterId, width: number, height: number, alt: string): Picture => ({ src: at(`poster-${id}.webp`), width, height, alt })
const photo = (name: string, width: number, height: number, caption: string, alt: string): Photo => ({ kind: 'photo', src: at(`${name}.webp`), thumb: at(`${name}-thumb.webp`), width, height, caption, alt })
const clip = (name: string, width: number, height: number, caption: string, alt: string): Clip => ({ kind: 'clip', src: at(`${name}.mp4`), still: at(`${name}-clip.webp`), width, height, caption, alt })

// These four were designed for this room (art/after-hours/make_posters.py), and the panel says so.
const OURS = 'Poster made for this room from a press photo. It is not an event flyer.'
const DATE = toCome('Date to come') // no date is in any supplied file, flyer or the press kit
// Sets on Stoley's SoundCloud. Titles and addresses: roadmap, "DJ booth".
const SET = 'Stoley’s set is on SoundCloud.'

export const POSTERS: Record<PosterId, Poster> = {
  pinnacle: {
    id: 'pinnacle',
    title: 'The Pinnacle', place: 'Nashville, TN', // press kit, "Played"
    dates: [DATE],
    text: ['Stoley played The Pinnacle as support on FISHER’s tour.'], // file: clip 4 "The Pinnacle, Nashville - FISHER Tour"; press kit: "joined Fisher as support on his world tour"
    poster: poster('pinnacle', 478, 640, 'Yellow poster with a red sun. A DJ seen from behind raises one arm. It reads: The Pinnacle, Stoley, Nashville.'),
    media: [
      clip('pinnacle', 576, 720, 'The Pinnacle, Nashville', 'The Stoley logo on a big screen over a blue stage, then Stoley at the decks from behind, facing the crowd.'), // clip 5
      photo('pinnacle-1', 1600, 1066, 'The Pinnacle, Nashville', 'The hall from the back: a full floor, blue light and the Stoley logo above the stage.'), // photo 1
      photo('pinnacle-2', 1600, 1066, 'The Pinnacle, Nashville', 'Black and white: Stoley at the decks from behind, one arm raised to the crowd.'), // photo 1.2
    ],
    links: [], credits: [toCome('Photos and video: credit to come'), OURS],
  },
  sound: {
    id: 'sound',
    title: 'Sound Nightclub', place: 'Los Angeles, CA', // press kit, "Played"
    dates: [toCome('With Deeper Purpose: date to come'), toCome('With Jackie Hollander: date to come')],
    text: ['Stoley has played Sound with Deeper Purpose and with Jackie Hollander.'], // files: photos 5, 6, 13 and clip 14 "Deeper Purpose"; photo 12 "with JACKIE HOLLANDER"
    poster: poster('sound', 640, 473, 'Cream poster in blue and red. A DJ in profile looks up and laughs. It reads: Sound Nightclub, Los Angeles, Stoley.'),
    media: [
      clip('sound', 540, 960, 'With Deeper Purpose', 'Stoley at the decks from behind, pointing into the crowd under red lanterns and violet beams.'), // clip 14
      photo('sound-1', 1067, 1600, 'With Deeper Purpose', 'Stoley at the decks in warm light, looking up and laughing.'), // photo 13
      photo('sound-2', 1600, 1067, 'With Deeper Purpose', 'The room in deep red light, seen across the crowd to the booth.'), // photo 6
      photo('sound-3', 1200, 1600, 'With Jackie Hollander', 'The booth from behind: a DJ in a white T-shirt claps towards the crowd under rows of lanterns.'), // photo 12
    ],
    links: [], credits: [toCome('Photos and video: credit to come'), OURS],
  },
  brooklyn: {
    id: 'brooklyn',
    title: 'Brooklyn Store House', place: 'New York', // file: clip 12 "Teksupport - Brooklyn Store House, New York"
    dates: [DATE],
    // file: photo 7 "Teksupport - FISHER Tour"; Ben: photo 7 was taken at Brooklyn Store House
    // press kit: "packed crowds of 7,000+ in New York City"; Ben: that is this show, and the Navy Yard set is from it
    text: ['Stoley played to more than 7,000 people here, at a Teksupport show on FISHER’s tour.', SET],
    poster: poster('brooklyn', 304, 640, 'Tall green poster with rays and an orange sun. A figure raises one arm. It reads: Stoley, Brooklyn Store House, New York.'),
    media: [
      clip('brooklyn', 540, 960, 'Brooklyn Store House, New York', 'Stoley at the decks from behind, one arm up, in a long hall lit red and then blue.'), // clip 12
      photo('brooklyn-1', 1072, 1600, 'Brooklyn Store House, New York', 'Stoley from behind in blue light, headphones on, one hand raised to the crowd.'), // photo 7
      photo('brooklyn-2', 1068, 1600, 'Brooklyn Store House, New York', 'Stoley at the decks from the side in red light, with white beams over the crowd.'), // photo 8; Ben: also taken at Brooklyn Store House
    ],
    links: [{ label: 'Live at Brooklyn Navy Yard w/ FISHER', href: 'https://soundcloud.com/stoleyyyyy/stoley-live-brooklyn-navy-yard' }],
    credits: [toCome('Photos and video: credit to come'), OURS],
  },
  london: {
    id: 'london',
    title: 'Gunnersbury Park', place: 'London, UK', // press kit, "Played"
    dates: [DATE],
    text: ['Stoley played to more than 10,000 people here, as support on FISHER’s tour.'], // press kit: "more than 10,000 at London’s Gunnersbury Park"; file: photo 10 "Gunnersbury Park - FISHER Tour"
    poster: poster('london', 427, 640, 'Photo poster of a DJ facing a park full of people at dusk. It reads: Stoley, London, Gunnersbury Park.'),
    media: [photo('london-1', 768, 1024, 'Gunnersbury Park, London', 'Stoley in silhouette at the decks, with a park full of people beyond and the last light in the sky.')], // photo 10
    links: [], credits: [toCome('Photo: credit to come'), OURS],
  },
  bridge: {
    id: 'bridge',
    title: '6th Street Bridge Live', place: 'Los Angeles', // flyer; file: clips 1 and 2 "Stranger Than - Dennis Ferrer, LA"; Ben: the flyer and the clips are the same night
    dates: [DATE],
    text: ['A Stranger Than night with Dennis Ferrer.'], // the same files, and the mark on the flyer
    poster: poster('bridge', 512, 640, 'Black and white flyer. A DJ in a cap works the decks. It reads: 6th Street Bridge Live, Stranger Than, Stoley.'),
    media: [clip('bridge', 540, 960, 'Stranger Than, Los Angeles', 'Stoley at the decks beside a red Stranger Than sign, then from behind, one arm raised to the crowd.')], // clip 2
    links: [], credits: [toCome('Flyer and video: credit to come')],
  },
  artique: {
    id: 'artique',
    title: 'The Petite Artique', place: 'Lightning in a Bottle, Kern County, CA', // flyer; press kit, "Played": "Lightning in a Bottle, Kern County, CA"
    dates: [DATE],
    text: [SET], // Ben: "Live at Lightning in a Bottle 2026" is the Petite Artique set
    poster: poster('artique', 512, 640, 'Flyer. Three people sit among rugs, cushions and candles in a draped tent. It reads: Stoley, The Petite Artique, Lightning in a Bottle, Grand Artique.'),
    media: [], links: [{ label: 'Live at Lightning in a Bottle 2026', href: 'https://soundcloud.com/stoleyyyyy/stoley-live-lightning-in-a' }],
    credits: [toCome('Flyer: credit to come')],
  },
  twilight: {
    id: 'twilight',
    title: 'Twilight Zone', place: 'Single, 2026', // roadmap, release 1
    text: ['Out now on ClubView Records, the label Stoley founded.'], // a release, so no date of a show. File name of the flyer: "out now"; press kit: "He founded ClubView Records"
    poster: poster('twilight', 511, 640, 'Black poster with a red border and rows of red, spiked eyes. It reads: Stoley, Twilight Zone, CV046.'),
    media: [],
    links: [
      { label: 'Listen on Spotify', href: 'https://open.spotify.com/track/4inrAwk18FsTHlnRdOZ44w' }, // press kit and roadmap
      { label: 'Music video', href: 'https://www.youtube.com/watch?v=9YYlzaRv_uU' }, // roadmap, "CRT lounge" and "How this was checked"
    ],
    credits: [],
  },
  milton: {
    id: 'milton',
    title: 'May Milton', place: 'Henri de Toulouse-Lautrec, 1895', // the museum's page and open access record, CC0
    text: ['A small print of the poster in the Cleveland Museum of Art.'],
    poster: poster('milton', 485, 640, 'Poster of a dancer with yellow hair in a long pale dress on a blue ground. It reads: May Milton.'),
    media: [], links: [{ label: 'See it at the museum', href: 'https://clevelandart.org/art/1952.10' }],
    credits: ['The Cleveland Museum of Art, 1952.10. Public domain (CC0).'],
  },
  street: {
    id: 'street',
    title: '52nd Street, New York', place: 'William P. Gottlieb, around July 1948', // Library of Congress title, on the Commons page
    text: ['The street at night, with its club signs lit.'], // the photograph itself
    poster: poster('street', 640, 474, 'Colour photograph of a wet street at night, lined with neon club signs and parked cars.'),
    media: [],
    links: [{ label: 'See the photograph', href: 'https://commons.wikimedia.org/wiki/File:(52nd_Street,_New_York,_N.Y.,_ca._July_1948)_(LOC)_(4977075418).jpg' }],
    credits: ['Library of Congress. Dedicated to the public domain by the photographer.'],
  },
}

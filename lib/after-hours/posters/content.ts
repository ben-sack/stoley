// What the posters on the pool room's walls say when somebody opens them. Used by PosterPanel (3D room) and PosterList (simple view).
// Every fact has its source beside it. If the supplied material does not say it, it is not here: no guessed dates, line-ups or links between items.
// Sources:  press kit = stoley-media/presskit/stoley-epk.pdf    file = the name of a supplied photo or clip    flyer = words on the flyer itself
//           roadmap = docs/after-hours/roadmap.md, read from stoleymusic.com on 2026-12-22    Ben = said by Ben on 2026-12-23
// Pictures and clips: art/after-hours/make_poster_media.py. Ids match HANG in art/after-hours/scene/modules/posters.py.

export const POSTER_IDS = ['milton', 'london', 'brooklyn', 'sound', 'street', 'bridge', 'pinnacle', 'twilight', 'artique'] as const
export type PosterId = (typeof POSTER_IDS)[number]

export interface Picture { src: string; width: number; height: number; alt: string }
export interface Photo extends Picture { kind: 'photo'; thumb: string; caption: string }
/** Silent, and without a sound track in the file. */
export interface Clip extends Picture { kind: 'clip'; still: string; caption: string }
export interface Poster {
  id: PosterId
  title: string
  place: string
  text: string[]
  /** The poster itself, for the simple view. In the room it hangs on the wall. */
  poster: Picture
  media: (Clip | Photo)[]
  links: { label: string; href: string }[]
  credits: string[]
}

const at = (name: string) => `/after-hours/posters/${name}`
const poster = (id: PosterId, width: number, height: number, alt: string): Picture => ({ src: at(`poster-${id}.webp`), width, height, alt })
const photo = (name: string, width: number, height: number, caption: string, alt: string): Photo => ({ kind: 'photo', src: at(`${name}.webp`), thumb: at(`${name}-thumb.webp`), width, height, caption, alt })
const clip = (name: string, width: number, height: number, caption: string, alt: string): Clip => ({ kind: 'clip', src: at(`${name}.mp4`), still: at(`${name}-clip.webp`), width, height, caption, alt })

// These four were designed for this room (art/after-hours/make_posters.py), and the panel says so.
const OURS = 'Poster made for this room from a press photo. It is not an event flyer.'
const SUPPLIED = 'supplied by Stoley.' // stoley.md: media supplied by Ben with Stoley's permission. No photographer is named anywhere.

export const POSTERS: Record<PosterId, Poster> = {
  pinnacle: {
    id: 'pinnacle',
    title: 'The Pinnacle', place: 'Nashville, TN', // press kit, "Played"
    text: ['Stoley played The Pinnacle as support on FISHER’s tour.'], // file: clip 4 "The Pinnacle, Nashville - FISHER Tour"; press kit: "joined Fisher as support on his world tour"
    poster: poster('pinnacle', 478, 640, 'Yellow poster with a red sun. A DJ seen from behind raises one arm. It reads: The Pinnacle, Stoley, Nashville.'),
    media: [
      clip('pinnacle', 576, 720, 'The Pinnacle, Nashville', 'The Stoley logo on a big screen over a blue stage, then Stoley at the decks from behind, facing the crowd.'), // clip 5
      photo('pinnacle-1', 1600, 1066, 'The Pinnacle, Nashville', 'The hall from the back: a full floor, blue light and the Stoley logo above the stage.'), // photo 1
      photo('pinnacle-2', 1600, 1066, 'The Pinnacle, Nashville', 'Black and white: Stoley at the decks from behind, one arm raised to the crowd.'), // photo 1.2
    ],
    links: [], credits: [`Photos and clip ${SUPPLIED}`, OURS],
  },
  sound: {
    id: 'sound',
    title: 'Sound Nightclub', place: 'Los Angeles, CA', // press kit, "Played"
    text: ['Stoley has played Sound with Deeper Purpose and with Jackie Hollander.'], // files: photos 5, 6, 13 and clip 14 "Deeper Purpose"; photo 12 "with JACKIE HOLLANDER"
    poster: poster('sound', 640, 473, 'Cream poster in blue and red. A DJ in profile looks up and laughs. It reads: Sound Nightclub, Los Angeles, Stoley.'),
    media: [
      clip('sound', 540, 960, 'With Deeper Purpose', 'Stoley at the decks from behind, pointing into the crowd under red lanterns and violet beams.'), // clip 14
      photo('sound-1', 1067, 1600, 'With Deeper Purpose', 'Stoley at the decks in warm light, looking up and laughing.'), // photo 13
      photo('sound-2', 1600, 1067, 'With Deeper Purpose', 'The room in deep red light, seen across the crowd to the booth.'), // photo 6
      photo('sound-3', 1200, 1600, 'With Jackie Hollander', 'The booth from behind: a DJ in a white T-shirt claps towards the crowd under rows of lanterns.'), // photo 12
    ],
    links: [], credits: [`Photos and clip ${SUPPLIED}`, OURS],
  },
  brooklyn: {
    id: 'brooklyn',
    title: 'Brooklyn Store House', place: 'New York', // file: clip 12 "Teksupport - Brooklyn Store House, New York"
    text: ['A Teksupport show on FISHER’s tour.'], // file: photo 7 "Teksupport - FISHER Tour"; Ben: photo 7 was taken at Brooklyn Store House
    poster: poster('brooklyn', 304, 640, 'Tall green poster with rays and an orange sun. A figure raises one arm. It reads: Stoley, Brooklyn Store House, New York.'),
    media: [
      clip('brooklyn', 540, 960, 'Brooklyn Store House, New York', 'Stoley at the decks from behind, one arm up, in a long hall lit red and then blue.'), // clip 12
      photo('brooklyn-1', 1072, 1600, 'Brooklyn Store House, New York', 'Stoley from behind in blue light, headphones on, one hand raised to the crowd.'), // photo 7
    ],
    links: [], credits: [`Photo and clip ${SUPPLIED}`, OURS],
  },
  london: {
    id: 'london',
    title: 'Gunnersbury Park', place: 'London, UK', // press kit, "Played"
    text: ['Stoley played to more than 10,000 people here, as support on FISHER’s tour.'], // press kit: "more than 10,000 at London’s Gunnersbury Park"; file: photo 10 "Gunnersbury Park - FISHER Tour"
    poster: poster('london', 427, 640, 'Photo poster of a DJ facing a park full of people at dusk. It reads: Stoley, London, Gunnersbury Park.'),
    media: [photo('london-1', 768, 1024, 'Gunnersbury Park, London', 'Stoley in silhouette at the decks, with a park full of people beyond and the last light in the sky.')], // photo 10
    links: [], credits: [`Photo ${SUPPLIED}`, OURS],
  },
  bridge: {
    id: 'bridge',
    title: '6th Street Bridge Live', place: 'Flyer from Stoley’s Instagram', // flyer; stoley.md: instagram/ holds flyers from Stoley's own page
    text: ['Stoley’s name and the Stranger Than mark are on the flyer.'], // flyer. It gives no date and no city.
    poster: poster('bridge', 512, 640, 'Black and white flyer. A DJ in a cap works the decks. It reads: 6th Street Bridge Live, Stranger Than, Stoley.'),
    media: [], links: [], credits: [`Flyer ${SUPPLIED}`],
  },
  artique: {
    id: 'artique',
    title: 'The Petite Artique', place: 'Lightning in a Bottle, Kern County, CA', // flyer; press kit, "Played": "Lightning in a Bottle, Kern County, CA"
    text: ['A flyer for Stoley at the Petite Artique, with the Grand Artique’s name in the corner.'], // flyer
    poster: poster('artique', 512, 640, 'Flyer. Three people sit among rugs, cushions and candles in a draped tent. It reads: Stoley, The Petite Artique, Lightning in a Bottle, Grand Artique.'),
    media: [], links: [], credits: [`Flyer ${SUPPLIED}`],
  },
  twilight: {
    id: 'twilight',
    title: 'Twilight Zone', place: 'Single, 2026', // roadmap, release 1
    text: ['Out now on ClubView Records, the label Stoley founded.'], // file name of the flyer: "out now"; press kit: "He founded ClubView Records"
    poster: poster('twilight', 511, 640, 'Black poster with a red border and rows of red, spiked eyes. It reads: Stoley, Twilight Zone, CV046.'),
    media: [],
    links: [
      { label: 'Listen on Spotify', href: 'https://open.spotify.com/track/4inrAwk18FsTHlnRdOZ44w' }, // press kit and roadmap
      { label: 'Music video', href: 'https://www.youtube.com/watch?v=9YYlzaRv_uU' }, // roadmap, "CRT lounge" and "How this was checked"
    ],
    credits: [`Flyer ${SUPPLIED}`],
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

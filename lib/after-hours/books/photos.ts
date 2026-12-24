import { POSTERS, type Photo, type PosterId } from '../posters/content'
import { print, road } from './content'

type Page = Pick<Photo, 'src' | 'thumb' | 'caption' | 'alt'> & { venue?: string }

// In poster order within each venue. Sound's captions only name the other
// artist, so carry over the venue heading too. No clip stills or posters.
function venue(id: PosterId): Page[] {
  const poster = POSTERS[id]
  return poster.media.filter((m): m is Photo => m.kind === 'photo')
    .map(p => id === 'sound' ? { ...p, venue: poster.title } : p)
}

const [boston1, boston2, daytrip1, daytrip2, exchange, cruise] = road.map(p => ({
  ...p, src: print(p.id), thumb: print(p.id, true),
}))

export const photos: Page[] = [
  boston1, boston2,
  daytrip1, daytrip2, ...venue('sound'), exchange,
  ...venue('brooklyn'), ...venue('pinnacle'),
  ...venue('london'), cruise,
]

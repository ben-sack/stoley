// The clips under Shows, as large as the originals allow: art/studio/shows/cut.mjs.
const kinds = [['av1', 'video/mp4; codecs="av01.0.12M.10"'], ['h264', 'video/mp4; codecs="avc1.640032"']] as const
const at = (name: string) => '/studio/shows/' + name
export const sources = (name: string) => kinds.map(([kind, type]) => ({ src: at(name) + '-' + kind + '.mp4', type }))
export const still = (name: string) => at(name) + '.webp'
/** The one to give a video element that has no room for a choice. */
export const best = (name: string, video: HTMLVideoElement) => (sources(name).find(s => video.canPlayType(s.type) === 'probably') ?? sources(name)[1]).src
/** The name of a clip in a night's window, from its small copy or that one's still: /site/clips/x.mp4 or /after-hours/posters/x.mp4. */
export const full = (src: string) => src.replace(/^.*\/([^/]+)\.(mp4|webp)$/, '$1-full')

export interface ApprovedClip {
  title: string
  src: `/after-hours/video/${string}`
  clearance: string
  poster?: `/after-hours/video/${string}`
  /** Silent cuts can loop independently. Programme audio always needs explicit Play. */
  silent?: true
}

// The two ClubView clips share a name on purpose (Ben, 2026-12-23): the channel number tells them apart, and the file names keep the source numbers.
function liveCut(title: string, file: string): ApprovedClip {
  return {
    title,
    src: `/after-hours/video/${file}.mp4`,
    poster: `/after-hours/video/${file}.jpg`,
    silent: true,
    clearance: 'Stoley via Ben, 2026-12-23. Picture only. All live audio removed.',
  }
}

// One entry per cleared local file. Check the complete loop for flashing before adding it.
export const approvedClips: readonly ApprovedClip[] = [
  liveCut('ClubView Records, Wurstkuche Venice', 'wurstkuche-09'),
  liveCut('ClubView Records, Wurstkuche Venice', 'wurstkuche-10'),
  liveCut('The Pinnacle, Nashville - FISHER Tour', 'pinnacle-nashville'),
  liveCut('DayTrip @ 626 Night Market, Long Beach', 'daytrip-long-beach'),
]

export type Channel = { kind: 'pattern' | 'static'; title: string } | ({ kind: 'clip' } & ApprovedClip)
export const channels: readonly Channel[] = [
  // the set comes on with the first of these: Stoley first, the placeholders after
  ...approvedClips.map(clip => ({ kind: 'clip' as const, ...clip })),
  { kind: 'pattern', title: 'Test pattern' },
  { kind: 'static', title: 'Static' },
]

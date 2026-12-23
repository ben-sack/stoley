export interface ApprovedClip {
  title: string
  src: `/after-hours/video/${string}`
  clearance: string
}

// One entry per cleared local file. Check the footage for flashing before adding it.
export const approvedClips: readonly ApprovedClip[] = []

export type Channel = { kind: 'pattern' | 'static'; title: string } | ({ kind: 'clip' } & ApprovedClip)
export const channels: readonly Channel[] = [
  { kind: 'pattern', title: 'Test pattern' },
  { kind: 'static', title: 'Static' },
  ...approvedClips.map(clip => ({ kind: 'clip' as const, ...clip })),
]

// All audible sources in the lab use the same owner. Only claim from a
// play gesture or a provider's actual playback event.
type Stop = () => void
let owner: { name: string; stop: Stop } | null = null
const listeners = new Set<(name: string | null) => void>()

export function current() { return owner?.name ?? null }

export function subscribe(listener: (name: string | null) => void) {
  listeners.add(listener)
  return () => { listeners.delete(listener) }
}

function notify() {
  listeners.forEach(listener => listener(current()))
}

export function claim(name: string, stop: Stop) {
  const previous = owner
  owner = { name, stop }
  if (previous?.name === name) return
  // A synchronous release by the old player must not clear the new one.
  // The piano goes on under the beat; it stops itself for anyone else.
  if (!(previous?.name === 'keys' && name === 'groove')) previous?.stop()
  notify()
}

export function release(name: string) {
  if (owner?.name !== name) return
  owner = null
  notify()
}

export const sound = { claim, release, subscribe, current }

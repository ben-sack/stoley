// Shared by shoot, smoke, zones and perf: which server to test, and the machine-wide GPU lock.
import { spawnSync } from 'child_process'
import { fileURLToPath } from 'url'

/** A url or a port, from the argument or $PORT. There is no default: a guess could test another worktree's server. */
export function baseUrl(arg) {
  const t = arg ?? process.env.PORT
  if (!t) { console.error('Say which server to test: pass a url or port, or set PORT'); process.exit(2) }
  return /^\d+$/.test(t) ? `http://localhost:${t}` : t.replace(/\/$/, '')
}

/** Runs this same script again under gpu_lock.py, unless the lock is already held for it. */
export function underGpuLock(label) {
  if (process.env.AH_GPU_LOCK_HELD) return
  const r = spawnSync('python3', [fileURLToPath(new URL('gpu_lock.py', import.meta.url)), '--label', label, '--', process.execPath, ...process.argv.slice(1)], { stdio: 'inherit' })
  if (r.error) throw r.error
  process.exit(r.status ?? 1)
}

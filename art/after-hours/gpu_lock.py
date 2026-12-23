#!/usr/bin/env python3
"""One GPU job at a time on this Mac, across every worktree.

  python3 gpu_lock.py [--label "what this is"] -- <command> [args...]    run a command while holding the lock
  python3 gpu_lock.py --status                                          say who holds it
  import gpu_lock; gpu_lock.acquire('bake corner')                       hold it until this process exits

The lock is flock() on $AH_ASSETS/gpu.lock, so the system releases it when the holder dies, however it dies. If only
this wrapper is killed, a small watcher keeps the lock until the command itself has gone. Anything the command leaves running
in the background, such as a server, does not hold it. The file's text just says
who holds it; never delete the file. Blender's gpu() and perf.mjs take the lock themselves."""
import fcntl, json, os, signal, subprocess, sys, time
from paths import ASSETS

FILE = os.path.join(ASSETS, 'gpu.lock')
HELD = 'AH_GPU_LOCK_HELD'            # set for children, so a locked command can call another locked command
_fd = None

def _describe():
    try:
        h = json.load(open(FILE)); s = int(time.time() - h['since'])
        return f"{h['label']} (pid {h['pid']}, {h['cwd']}, held for {s // 60}m{s % 60:02d}s)"
    except (OSError, ValueError, KeyError): return 'another process'

def acquire(label):
    global _fd
    if _fd is not None or os.environ.get(HELD): return _fd
    if not os.path.isdir(ASSETS): sys.exit(f'AH_ASSETS folder not found: {ASSETS}')
    fd = os.open(FILE, os.O_RDWR | os.O_CREAT, 0o644); told = None; t0 = time.time()
    while True:
        try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB); break
        except BlockingIOError:
            who = _describe(); key = who.split(', held')[0]
            if told is None or told[0] != key or time.time() - told[1] > 60:
                print(f'[gpu lock] waiting for {who}', file=sys.stderr, flush=True); told = (key, time.time())
            time.sleep(.5)
    os.ftruncate(fd, 0); os.lseek(fd, 0, 0)
    os.write(fd, json.dumps({'label': label, 'pid': os.getpid(), 'cwd': os.getcwd(), 'since': time.time()}).encode())
    print(f'[gpu lock] acquired by {label}' + (f' after {time.time() - t0:.0f}s' if told else ''), file=sys.stderr, flush=True)
    _fd = fd; return fd

def _watch(fd, job):
    """Forked beside the wrapper. Shares the lock, and lets go once the job has ended."""
    pid = os.fork()
    if pid: return pid
    os.setsid(); null = os.open(os.devnull, os.O_RDWR)
    for n in (0, 1, 2): os.dup2(null, n)
    while True:
        try: os.kill(job, 0)
        except ProcessLookupError: os._exit(0)
        time.sleep(.5)

def _status():
    try: fd = os.open(FILE, os.O_RDWR)
    except FileNotFoundError: return 'free'
    try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB); return 'free'
    except BlockingIOError: return 'held by ' + _describe()
    finally: os.close(fd)

if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--status']: print(_status()); sys.exit()
    if '--' not in a or not a[a.index('--') + 1:]: sys.exit(__doc__)
    i = a.index('--'); cmd = a[i + 1:]; o = a[:i]
    fd = acquire(o[o.index('--label') + 1] if '--label' in o else ' '.join(cmd)[:120])
    p = subprocess.Popen(cmd, env={**os.environ, HELD: '1'})
    w = _watch(fd, p.pid) if fd is not None else None
    for s in (signal.SIGTERM, signal.SIGHUP): signal.signal(s, lambda n, _: p.send_signal(n))
    signal.signal(signal.SIGINT, signal.SIG_IGN)      # ctrl+c already reaches the command, which decides how to stop
    r = p.wait()
    if w: os.kill(w, signal.SIGKILL); os.waitpid(w, 0)
    sys.exit(r if r >= 0 else 128 - r)

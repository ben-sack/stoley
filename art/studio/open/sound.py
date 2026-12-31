"""Twelve bars at 130 BPM after the drop in the same clip, as a seamless loop.

The ends are dissolved over 40 ms, and a tenth of a second is repeated on
both sides, so that a decoder's padding does not open a gap in the loop.
python sound.py "<5. The Pinnacle, Nashville 2.mov>" <out folder>
"""
import subprocess as sp, sys
import numpy as np
SR, START, LONG = 48000, 48.796, 12 * 4 * 60 / 130
src, out = sys.argv[1:3]
x = np.frombuffer(sp.run(['ffmpeg', '-v', 'error', '-i', src, '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
    stdout=sp.PIPE, check=True).stdout, np.float32).reshape(-1, 2)
s, n, k, pad = round(START * SR), round(LONG * SR), round(.04 * SR), SR // 10
loop = x[s:s + n].copy()
r = np.linspace(0, np.pi / 2, k)[:, None]
loop[-k:] = loop[-k:] * np.cos(r) + x[s - k:s] * np.sin(r)
y = np.concatenate([loop[-pad:], loop, loop[:pad]]) * 10 ** (-5 / 20)
print('peak', abs(y).max(), 'seconds', len(y) / SR, 'loop', LONG)
sp.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'aac', '-b:a', '128k',
    '-map_metadata', '-1', '-movflags', '+faststart', f'{out}/stage.m4a'], input=y.astype('<f4').tobytes(), check=True)

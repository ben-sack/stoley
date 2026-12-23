"""Original After Hours Foley. Run with AH_ASSETS/venv/bin/python and ffmpeg on PATH."""
from pathlib import Path
import subprocess
import sys

import numpy as np

SR = 44100
OUTPUT = Path(__file__).resolve().parents[2] / 'public/after-hours/audio/sfx'


def synthesize(output):
    rng = np.random.default_rng(3118)
    output.mkdir(parents=True, exist_ok=True)

    def clock(seconds):
        return np.arange(round(SR * seconds)) / SR

    def grain(t, low, high):
        # Soft spectral shoulders keep paper, felt and electrical noise distinct.
        f = np.fft.rfftfreq(t.size, 1 / SR)
        spectrum = np.fft.rfft(rng.standard_normal(t.size))
        band = f / np.hypot(f, low) / np.sqrt(1 + (f / high)**6)
        x = np.fft.irfft(spectrum * band, n=t.size)
        return x / x.std()

    def tap(t, at, hz, decay, bite=.35):
        # A short excitation followed by three inharmonic modes.
        u = np.maximum(t - at, 0)
        body = sum(a * np.sin(2*np.pi*hz*r*u) * np.exp(-u*r**.65/decay)
                   for a, r in [(1, 1), (.55, 1.71), (.3, 3.16)])
        tip = grain(t, 1500, 8500) * np.exp(-u/.0018)
        return (body + bite*tip) * (1 - np.exp(-u/.00026))

    def save(name, x, peak):
        # Short guards also protect against AAC pre-echo and end padding.
        fade = np.sin(np.linspace(0, np.pi/2, round(.005*SR)))**2
        x[:len(fade)] *= fade
        x[-len(fade):] *= fade[::-1]
        pcm = np.pad(x * (10**(peak/20) / np.max(np.abs(x))), (320, 720))
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1',
                        '-i', '-', '-c:a', 'aac', '-b:a', '96k', '-map_metadata', '-1',
                        '-y', str(output / (name + '.m4a'))], input=pcm.astype('<f4').tobytes(), check=True)

    for inward in (False, True):
        t = clock(.47 if inward else .44)
        p = t / t[-1]
        rasp = grain(t, 430, 3700) + .62*grain(t, 90, 560)
        pressure = np.sin(np.pi*p)**.8 * (.7 + .14*grain(t, 5, 32))
        edge = tap(t, .395 if inward else .021, 322, .014)
        save('sleeve-in' if inward else 'sleeve-out',
             rasp*pressure*(.55+p if inward else 1.55-p) + .85*edge, -24)

    t = clock(.23)
    save('record-lift', tap(t, .004, 378, .018) + .37*tap(t, .037, 917, .009)
         + .22*grain(t, 280, 1850)*np.exp(-((t-.072)/.047)**2), -24)
    save('record-land', tap(t, .005, 142, .031) + .45*tap(t, .014, 483, .018)
         + .21*tap(t, .048, 202, .025), -20)
    save('needle-drop', tap(t, .002, 94, .035, .65) + .33*tap(t, .026, 216, .013), -22)
    save('tv-switch', tap(t, .002, 650, .009) + 1.4*tap(t, .043, 308, .019)
         + .3*tap(t, .057, 970, .007), -21)

    t = clock(.44)
    save('tv-static', grain(t, 570, 5650) * (.8 + .12*np.sin(120*np.pi*t))
         * np.minimum(1, t/.017) * np.minimum(1, (.44-t)/.125)**2, -29)
    t = clock(1.28)
    vinyl = .048*grain(t, 80, 1850)
    for at in rng.uniform(0, 1.24, 58):
        vinyl += rng.exponential(.16)*tap(t, at, rng.uniform(430, 2400), .002)
    save('run-in', vinyl * np.minimum(1, (1.28-t)/.13), -30)

    t = clock(.145)
    for i, pitch in enumerate([.96, 1, 1.047], 1):
        clack = tap(t, .001, 1960*pitch, .004, .6) + .46*tap(t, .002, 815*pitch, .009)
        save(f'ball-contact-{i}', clack + .115*tap(t, .018, 1170*pitch, .012), -13)
        save(f'cushion-{i}', tap(t, .002, 237*pitch, .017, .18)
             + .29*tap(t, .005, 742*pitch, .008), -16)
    save('cue-strike', tap(t, .001, 553, .015) + .84*tap(t, .002, 1630, .006, .55), -13)
    t = clock(.46)
    save('pocket-drop', .5*tap(t, .003, 358, .016) + tap(t, .096, 135, .032)
         + .57*tap(t, .168, 212, .024) + .29*tap(t, .221, 182, .018), -14)
    t = clock(1.12)
    felt = grain(t, 65, 330) + .1*grain(t, 480, 2100)
    save('ball-roll', felt * (.8 + .2*np.sin(2*np.pi*(19*t-6*t*t)))
         * np.minimum(1, t/.055) * (1-t/t[-1])**1.6, -24)


if __name__ == '__main__':
    synthesize(Path(sys.argv[1]) if len(sys.argv) > 1 else OUTPUT)

# Validation, v0.2

Production build (`next build`, `next start`) on a MacBook Air M2, 16 GB, in headless Chrome 159 using the real GPU through Metal.

## Smoke scenarios

Run with `node art/after-hours/smoke.mjs <url>`. All eight pass:

- the homepage opens with 13 covers and requests no lab files
- overview, cabinet, turntable, and back with Escape
- select, play, pause, resume, switch: never more than one sound, and none before a click
- a failed audio file shows an error, then retry works
- phone-width touch, with every control on screen
- keyboard only, through to playback
- no WebGL: simple view plays
- reduced motion: the camera cuts instead of moving

The only unexpected console error from the site is a missing `favicon.ico`, which predates this work.

## Performance

Run with `node art/after-hours/perf.mjs <url>`. One sample per tier: 1440 x 900 at device pixel ratio 2, last 600 frames (about 10 s), music playing at the cabinet view.

| Tier | Render pixel ratio | Median fps | Slowest 1% | Draw calls | Triangles |
|---|---|---|---|---|---|
| High | 2 | 59.9 | 56.2 | 69 | 52,110 |
| Low | 1.25 | 59.9 | 56.5 | 69 | 52,110 |

The display rate caps both at 60, so this does not show how much headroom remains.

Transfer until the room is ready: **10.6 MB**, inside the 8 to 15 MB target. The model is 9.4 MB of that. Ready in 1.5 s (high) and 3.5 s (low) with an empty browser cache **from localhost**, so real connections will be slower.

## Not tested

- Any physical phone. The narrow check is emulation and says nothing about phone frame rate.
- Safari, Firefox, and iOS audio behaviour.
- Screen readers. Labels and status messages exist but were not heard through one.
- Slow networks, and recovery from a real WebGL context loss.

# Validation, zones and modules (task 0)

Same machine and method, production build. All eight smoke scenarios pass, and so do the five zone tests in `zones.mjs`. Disposing and reloading each zone three times returns to 76 geometries and 50 textures; with both zones gone, 0 geometries and 2 textures remain.

Other work was running on the Mac, so v0.2 was measured again in the same session:

| Build, high tier | Median fps | Slowest 1% | Draw calls | Triangles | Transfer |
|---|---|---|---|---|---|
| v0.2 | 61.0 | 48.8 | 69 | 52,110 | 10.6 MB |
| Zones | 61.3 | 48.1 | 73 | 50,874 | 10.7 MB |

The slowest 1% did not reach the 56.2 fps recorded for v0.2 on either build. Repeat this on a quiet machine.

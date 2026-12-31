"""Six silent seconds of STOLEY-01 at work, from the published GLB: proof that pivots, travel and looks work.

  python ~/Projects/stoley-tools/ah-blender.py art/studio/stoley01/motion.py -- DIR times               prints the plan and checks it
  python ~/Projects/stoley-tools/ah-blender.py art/studio/stoley01/motion.py -- DIR frames FIRST LAST   renders DIR/frames/0000.png and on. Several ranges can run at once
  python ~/Projects/stoley-tools/ah-blender.py art/studio/stoley01/motion.py -- DIR film                joins them to DIR/motion.mp4

One step is a sixteenth: 60 / BPM / 4 seconds. SWING 54 holds back every second step: the pair is split 54 to 46."""
import sys
_argv = sys.argv[sys.argv.index('--') + 1:]; sys.argv = sys.argv[:sys.argv.index('--') + 1]                      # shoot.py reads the same list
from stage import *
import model, glb, screen, shoot

FPS, N, W, H, SPP, SWING = 30, 180, 1280, 800, 96, 54
TURN, TO = (3.2, 4.3), 140                                                         # when the hand turns TEMPO, and how far
TOUCH = {(3, 2): 1.2, (2, 7): 2.3}; STOP = 5.1                                     # moment at which a finger reaches the bottom
def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def tempo(t): return 128 + (TO - 128) * ease((t - TURN[0]) / (TURN[1] - TURN[0]))
def down(t, at): return ease((t - at + .07) / .07) if t <= at + .09 else 1 - ease((t - at - .09) / .11)       # 0 up, 1 at the bottom
_ph = [0.0]
def steps(t):
    """Steps gone by at time t: the running total of the tempo, so a turn of the knob never makes it jump. Counted in thousandths of a second."""
    while len(_ph) <= round(t * 1000) + 1: k = len(_ph) - 1; _ph.append(_ph[-1] + tempo((k + .5) / 1000) * 4 / 60 / 1000)
    return _ph[round(t * 1000)]
def step(t):
    p = steps(t); pair, q = int(p // 2), p % 2; return (pair * 2 + (q >= 2 * SWING / 100)) % 16
def state(f):
    t = f / FPS; go = t < STOP; pat = [list(r) for r in model.PATTERN]
    for (k, i), at in TOUCH.items():
        if t >= at: pat[k][i] = '.' if pat[k][i] == 'x' else 'x'
    return dict(t=t, step=step(t) if go else None, bpm=round(tempo(t) * 2) / 2, exact=tempo(t), pattern=[''.join(r) for r in pat], pads={p: down(t, at) for p, at in TOUCH.items()}, stop=down(t, STOP))

def times():
    s = [state(f) for f in range(N)]; on = [f for f in range(1, N) if s[f]['step'] is not None and s[f]['step'] != s[f - 1]['step']]; g = [(b - a) / FPS for a, b in zip(on, on[1:])]
    early = [f for f in on if f / FPS < TURN[0]]; ev = [i for i in early if s[i]['step'] % 2 == 0]; print('PLAN steps change at frames', on); print('PLAN every second step before the turn: %.2f ms in the film, %.2f ms by the clock (2 x 60/128/4)' % ((ev[-1] - ev[0]) / FPS / (len(ev) - 1) * 1000, 60000 / 128 / 2))
    print('PLAN no step skipped:', all((s[b]['step'] - s[a]['step']) % 16 == 1 for a, b in zip(on, on[1:])), ' longest and shortest gap in frames', max(g) * FPS, min(g) * FPS); print('PLAN last step', on[-1] / FPS, 's, stop at', STOP, 's, tempo ends at', s[-1]['bpm'])

def frames(out, first, last):
    shoot.EXPORT = True; shoot.clear(); r = glb.load(); shoot.table(); shoot.cables(); shoot.night(); scene.render.resolution_x, scene.render.resolution_y = W, H; camera(**shoot.HERO); scene.render.use_persistent_data = True; seen = {}; os.makedirs(out + '/frames', exist_ok=True)
    for f in range(first, last + 1):
        s = state(f); key = (s['bpm'], s['step'])
        if key not in seen: seen[key] = screen.draw(f'{bpy.app.tempdir}/{len(seen):03d}.png', s['bpm'], SWING, s['step'])
        glb.state(r, s['pattern'], playing=s['step']); glb.screen_image(seen[key]); glb.turn(r, 'knob_tempo', model.dial(s['exact'], model.BPM)); glb.press(r, 'transport_stop', s['stop'] * r['travel']['transport'])
        for (k, i), d in s['pads'].items(): glb.press(r, f'pad_{k}_{i:02d}', d * r['travel']['pad'])
        render(f'{out}/frames/{f:04d}.png', W, H, SPP, exposure=.35)

def film(out):
    have = sorted(os.listdir(out + '/frames')); assert have == [f'{f:04d}.png' for f in range(N)], f'{len(have)} frames'
    s = bpy.data.scenes.new('film'); bpy.context.window.scene = s; r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = W, H, 100, FPS; s.frame_start, s.frame_end = 1, N; s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'
    e = s.sequence_editor_create(); st = e.strips.new_image('f', os.path.abspath(f'{out}/frames/0000.png'), 1, 1)
    for f in have[1:]: st.elements.append(f)
    st.frame_final_duration = N; i = r.image_settings
    if hasattr(i, 'media_type'): i.media_type = 'VIDEO'
    i.file_format = 'FFMPEG'; r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = 'HIGH'; r.ffmpeg.gopsize = 15; r.ffmpeg.audio_codec = 'NONE'; r.filepath = os.path.abspath(out + '/motion.mp4'); r.use_file_extension = False
    bpy.ops.render.render(animation=True, scene=s.name); c = bpy.data.movieclips.load(r.filepath); print('FILM', c.frame_duration, 'frames', tuple(c.size), c.fps, 'fps', os.path.getsize(r.filepath), 'bytes')

out = _argv[0]
if _argv[1] == 'times': times()
elif _argv[1] == 'frames': frames(out, int(_argv[2]), int(_argv[3]))
else: film(out)

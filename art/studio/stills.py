"""The night room from the page's own cameras (cams.py), in one build.

  Blender -b --factory-startup --python stills.py -- <out folder> <start-wide,room-tall,near-0,...> [width of the wide ones] [samples] [old] [walnut|oak] [name=x,y,z,x,y,z,angle ...]

The platter is empty, as when the page opens. old: the desk and the television before they became real products. name=...: a close view of its own, wide."""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio.common import *
from studio import room, cams
from studio.table import console

a = sys.argv[sys.argv.index('--') + 1:]; out = os.path.abspath(a[0]); W = int(a[2]) if len(a) > 2 else 720; os.makedirs(out, exist_ok=True)
MORE = a[4:]; room.REAL = 'old' not in MORE; room.build(True, wood='oak' if 'oak' in MORE else 'walnut'); console.build('oak'); [setattr(o, 'hide_render', True) for o in bpy.data.objects['tt_record'].children_recursive]; OWN = {q.split('=')[0]: (lambda f: (f[:3], f[3:6], f[6]))([float(x) for x in q.split('=')[1].split(',')]) for q in MORE if '=' in q}; s = scene.cycles; s.samples = int(a[3]) if len(a) > 3 else 40; s.use_adaptive_sampling = True; s.max_bounces = 10; s.diffuse_bounces = 6; s.transparent_max_bounces = 16; s.sample_clamp_indirect = 5; scene.view_settings.look = 'AgX - Medium High Contrast'; scene.view_settings.exposure = .4
c = bpy.data.cameras.new('cam'); c.clip_start = .02; o = link(bpy.data.objects.new('cam', c)); scene.camera = o; g = bpy.data.objects['tv_screen']; P = [g.matrix_world @ v.co for v in g.data.vertices]; gpu('studio stills')
for n in a[1].split(','):
    v, k = (n, 'wide') if n in OWN else n.split('-'); shape = 'tall' if v == 'near' else k; view = OWN[n] if n in OWN else cams.NEAR[int(k)] if v == 'near' else cams.VIEWS[v][k]; cams.lens(o, view); w, h = (W, round(W / 1.6)) if shape == 'wide' else (round(W * .40625), round(W * .40625 * 844 / 390)); scene.render.resolution_x, scene.render.resolution_y = w, h; scene.render.filepath = f'{out}/{n}.png'; bpy.ops.render.render(write_still=True)
    if v in ('start', 'crt', 'room'): q = cams.seen(view, w / h, P); x, y = zip(*q); print('GLASS', n, 'middle %.4f %.4f size %.4f %.4f' % ((min(x) + max(x)) / 2, (min(y) + max(y)) / 2, max(x) - min(x), max(y) - min(y)))

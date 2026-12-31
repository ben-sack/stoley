"""Stills of the console in the real room at its real night light.

  Blender -b --factory-startup --python look.py -- <out folder> <oak|walnut|now> <records-wide,deck-wide,room-tall,cdj,mixer,sl,photo,...> [width] [samples]
`now` renders the bench as it is on the page today."""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from studio.common import *
from studio import room, cams
OWN = {'cdj': ((.666, 1.12, 1.22), (.556, 1.70, .815), 32), 'mixer': ((-.285, 1.10, 1.24), (-.350, 1.70, .815), 34), 'sl': ((-.615, 1.13, 1.20), (-.760, 1.70, .835), 34), 'photo': ((-1.52, .97, 1.68), (-.39, 1.68, .72), 70), 'length': ((.95, .52, 1.70), (-.50, 1.72, .72), 48), 'front': ((-.36, -.95, 1.15), (-.36, 1.6, .95), 52), 'left': ((-.95, .45, 1.45), (-1.50, 1.75, .85), 50)}
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; out, kind = os.path.abspath(a[0]), a[1]; W = int(a[3]) if len(a) > 3 else 1200; os.makedirs(out, exist_ok=True); room.build(True)
    if kind != 'now': from studio.table import console; console.build(kind)
    s = scene.cycles; s.samples = int(a[4]) if len(a) > 4 else 40; s.use_adaptive_sampling = True; s.max_bounces = 10; s.diffuse_bounces = 6; s.transparent_max_bounces = 16; s.sample_clamp_indirect = 5; scene.view_settings.look = 'AgX - Medium High Contrast'; scene.view_settings.exposure = .4
    c = bpy.data.cameras.new('cam'); c.clip_start = .02; o = link(bpy.data.objects.new('cam', c)); scene.camera = o; gpu('table ' + kind)
    for n in a[2].split(','):
        if n in OWN: view, shape = OWN[n], 'photo' if n == 'photo' else 'wide'
        else: v, shape = n.split('-'); view = cams.VIEWS[v][shape] if kind == 'now' else console.view(v, shape)
        cams.lens(o, view); w, h = (W, round(W / 1.6)) if shape == 'wide' else (round(W * .56), round(W * .75)) if shape == 'photo' else (round(W * .40625), round(W * .40625 * 844 / 390)); scene.render.resolution_x, scene.render.resolution_y = w, h; scene.render.filepath = f'{out}/{n}.png'; bpy.ops.render.render(write_still=True); print('DONE', n)

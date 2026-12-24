"""The posed test: a sleeved hand holding the record above the platter, seen by the site's turntable camera, in the room's own light.
  Blender -b --factory-startup --disable-autoexec --python test_turntable.py -- <out.png> [--sides left] [--skin aksel] [--px 800] [--spp 20] [--save x.blend]"""
import os, sys, argparse, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from scene.kit import *
from scene import zones, cameras
import holds, sleeve, numpy as np
p = argparse.ArgumentParser(); p.add_argument('out'); p.add_argument('--sides', default='left'); p.add_argument('--skin', default='aksel'); p.add_argument('--camera', default='turntable')
p.add_argument('--px', type=int, default=800); p.add_argument('--spp', type=int, default=20); p.add_argument('--save'); p.add_argument('--phi', type=float); p.add_argument('--elbow'); p.add_argument('--crop', help='x0,y0,x1,y1 as fractions from the lower left, to look closely at part of a larger frame')
p.add_argument('--no-sleeve', action='store_true')
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
zones.build(); cameras.build(); bpy.context.view_layer.update()
rec = bpy.data.objects['tt_record']; rec.matrix_world = Matrix.Translation(holds.CENTRE)
target = {'african': 'african-male-young', 'eurasian': 'asian-male-young'}.get(a.skin, 'caucasian-male-young')
for side in a.sides.split(','):
    o, f = holds.build(side, which=a.skin, target=target, **({'phi': a.phi} if a.phi is not None else {}), **({'elbow': tuple(map(float, a.elbow.split(',')))} if a.elbow else {})); h = f['hand']; flip = np.array((f['sign'], 1, 1)); print('FIT', side, f['report'])
    at = lambda b, end: ((f['matrices'][b] @ np.append(getattr(h, end)[b], 1))[:3]) * flip
    f['object'].hide_render = True
    b = o.data.materials[0].node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .47; b.inputs['Specular IOR Level'].default_value = .4      # nothing here that three.js could not draw
    if not a.no_sleeve:
        t = time.time(); faces = [tuple(q.vertices) for q in o.data.polygons]; s = sleeve.build('sleeve_' + side, f['verts'], faces, at('wrist.R', 'head'), at('lowerarm01.R', 'head')); print('sleeve', round(time.time() - t), 's')
if a.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True)
gpu('hands ' + a.camera); scene.cycles.samples = a.spp; scene.camera = bpy.data.objects['cam_' + a.camera]
scene.render.resolution_x = a.px; scene.render.resolution_y = a.px * 10 // 16; scene.render.filepath = os.path.abspath(a.out)
if a.crop: scene.render.use_border = scene.render.use_crop_to_border = True; scene.render.border_min_x, scene.render.border_min_y, scene.render.border_max_x, scene.render.border_max_y = map(float, a.crop.split(','))
bpy.ops.render.render(write_still=True)

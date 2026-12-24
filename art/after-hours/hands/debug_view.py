"""Fast look at a fit without the room: Workbench, four directions. -- <out folder> [right,left]"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import bpy, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
import holds, gpu_lock, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; out = os.path.abspath(a[0]); os.makedirs(out, exist_ok=True); sc = bpy.context.scene
sides = a[1].split(',') if len(a) > 1 else ['right', 'left']; pts = []
for s in sides:
    o, f = holds.build(s); print(s, f['report']); o.color = (.8, .55, .42, 1); h = f['hand']; pts += [Vector(p) for p in f['verts'][h.W[:, [b.startswith('finger') for b in h.bones]].sum(1) > .3]]
    if s == 'right': print({k: getattr(h, k).round(2).tolist() for k in ('palm', 'fwd', 'side')}, {k: v.round(2).tolist() for k, v in h.paddir.items()})
    for b in f['object'], : b.hide_render = True
bpy.ops.mesh.primitive_cylinder_add(radius=holds.R, depth=.0021, vertices=128, location=(*holds.CENTRE[:2], holds.CENTRE[2] + .00105)); bpy.context.object.color = (.05, .05, .06, 1)
mid = sum(pts, Vector()) / len(pts); sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_cavity = True; sc.display.render_aa = '8'
gpu_lock.acquire('hands debug view'); sc.render.resolution_x, sc.render.resolution_y = 700, 525
T = Vector((-.36, 1.16, 1.13)); r = .45 if len(sides) == 1 else .7
for n, (p, fov) in {'camera': (T, 32), 'below': (mid + Vector((.1, -.5, -.9)).normalized() * r, 32), 'side': (mid + Vector((1 if sides[0] == 'right' else -1, -.25, .1)).normalized() * r, 32), 'top': (mid + Vector((0, -.05, 1)).normalized() * r, 32)}.items():
    c = bpy.data.cameras.new(n); c.sensor_fit = 'VERTICAL'; c.angle = math.radians(fov); c.clip_start = .01; o = bpy.data.objects.new(n, c); o.location = p; t = Vector((-.585, 1.70, .83)) if n == 'camera' else mid
    o.rotation_euler = (t - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o; sc.render.filepath = f'{out}/{n}.png'; bpy.ops.render.render(write_still=True)

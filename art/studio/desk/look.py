"""One piece alone, to look at while it is made.  ah-blender.py art/studio/desk/look.py -- <piece> <out.png> <x,y,z,x,y,z,angle> [WxH] [samples] [grey|night]"""
import os, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from studio.desk.parts import *
import importlib
a = sys.argv[sys.argv.index('--') + 1:]; what, out, cam = a[:3]; w, h = map(int, (a[3] if len(a) > 3 else '1000x1000').split('x')); mood = a[5] if len(a) > 5 else 'grey'
mod, _, fn = what.partition('.'); m = importlib.import_module('studio.desk.' + mod)
kw = {}
if mod == 'pvm': from studio import gear, room; kw = dict(still=gear.tube_picture(room.STILL), power=2.7); m_ = Matrix.Translation((.08, 0, .083))
else: m_ = Matrix()
with stream(what): before = set(bpy.data.objects); f_ = getattr(m, fn or mod); obs = f_(m_, **kw) if f_.__code__.co_argcount or kw else (f_(), [o for o in bpy.data.objects if o not in before])[1]
print('triangles', what, tris(obs), len(obs)); top = plain('table', (.30, .25, .20) if mood == 'grey' else (.14, .075, .04), .5); box('table', (3, 3, .04), (0, .5, -.02), top, 0, scale=None)
bg = bpy.data.worlds.new('w'); scene.world = bg; bg.use_nodes = True; bg.node_tree.nodes['Background'].inputs[0].default_value = (.5, .52, .56, 1); bg.node_tree.nodes['Background'].inputs[1].default_value = .30 if mood == 'grey' else .03
panel('k', (.5, 1.), (-1.2, -1.0, 1.1), 26 if mood == 'grey' else 9, (1, .93, .85) if mood == 'grey' else (1, .72, .46), (0, 0, .15), True); panel('r', (.25, 1.2), (1.3, -.3, .8), 9 if mood == 'grey' else 3, (.85, .92, 1), (0, 0, .15), True)
p = list(map(float, cam.split(','))); c = bpy.data.cameras.new('cam'); c.clip_start = .01; o = link(bpy.data.objects.new('cam', c)); scene.camera = o; o.location = p[:3]; o.rotation_euler = (Vector(p[3:6]) - Vector(p[:3])).to_track_quat('-Z', 'Y').to_euler(); c.sensor_fit = 'VERTICAL'; c.angle = math.radians(p[6])
gpu('desk ' + what); s = scene.cycles; s.samples = int(a[4]) if len(a) > 4 else 96; s.max_bounces = 10; s.transparent_max_bounces = 24; scene.view_settings.look = 'AgX - Medium High Contrast'; scene.view_settings.exposure = .3; scene.render.resolution_x, scene.render.resolution_y = w, h; scene.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)

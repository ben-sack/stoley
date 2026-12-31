"""One piece alone in a quick studio light, to work on it.

  Blender -b --factory-startup --python one.py -- <player|mixer|deck> <out.png> <camera x,y,z,aim x,y,z,fov> [width] [samples] [height/width]"""
import os, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from studio.table.tools import *
a = sys.argv[sys.argv.index('--') + 1:]; what, out, cam = a[0], os.path.abspath(a[1]), list(map(float, a[2].split(','))); W = int(a[3]) if len(a) > 3 else 1100; spp = int(a[4]) if len(a) > 4 else 48; ratio = float(a[5]) if len(a) > 5 else .625
if what == 'player': from studio.table.player import player; player('cdj', Matrix(), 'Kilimanjaro', 2)
if what == 'mixer': from studio.table.mixer import mixer; mixer('djm', Matrix())
if what == 'deck': from studio.table.deck import second; second('tt2', Matrix())
box('ground', (3, 3, .02), (0, 0, -.12), mat('one_ground', color=(.10, .065, .04), rough=.6), 0, scale=None); w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.03, .028, .026, 1)
panel('key', (.7, .7), (-.5, .5, 1.1), 14, (1, .80, .60), (0, 0, 0), True); panel('fill', (1.4, .5), (.9, -.7, .8), 6, (.8, .88, 1), (0, 0, 0), True)
c = bpy.data.cameras.new('cam'); c.clip_start = .01; o = link(bpy.data.objects.new('cam', c)); o.location = cam[:3]; o.rotation_euler = (Vector(cam[3:6]) - Vector(cam[:3])).to_track_quat('-Z', 'Y').to_euler() if cam[0] or cam[1] != cam[4] else (0, 0, 0); c.angle = math.radians(cam[6]); scene.camera = o
print('TRIANGLES', sum(len(p.vertices) - 2 for q in bpy.data.objects if q.type == 'MESH' for p in q.data.polygons)); gpu('table ' + what); s = scene.cycles; s.samples = spp; s.use_adaptive_sampling = True; scene.view_settings.look = 'AgX - Medium High Contrast'; scene.view_settings.exposure = .4; scene.render.resolution_x, scene.render.resolution_y = W, round(W * ratio); scene.render.filepath = out; bpy.ops.render.render(write_still=True)

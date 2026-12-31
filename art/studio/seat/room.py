"""The night room, kept as one .blend, so that look.py opens it instead of building it for every picture. Also lists where the controls of the STOLEY-01 are, in the page's axes.

  python ~/Projects/stoley-tools/ah-blender.py art/studio/seat/room.py -- <room.blend> <controls.json> [folder that holds the art/ and public/ to build from]"""
import os, sys, json
sys.dont_write_bytecode = True
a = sys.argv[sys.argv.index('--') + 1:]; ART = os.path.abspath(a[2]) + '/art' if len(a) > 2 else os.path.normpath(os.path.dirname(os.path.abspath(__file__)) + '/../..')
sys.path.insert(0, ART)
from studio.common import *
from studio import room
from studio.table import console

room.build(True); console.build('oak')
for o in bpy.data.objects['tt_record'].children_recursive: o.hide_render = True
bpy.context.view_layer.update(); web = lambda v: [round(v.x, 5), round(v.z, 5), round(-v.y, 5)]; out = {}
for o in bpy.data.objects:
    if not o.name.startswith(('pad_', 'mute_', 'transport_', 'knob_')) or o.type != 'MESH' or not o.parent: continue
    P = [v.co for v in o.data.vertices]; lo, hi = ([f(p[i] for p in P) for i in range(3)] for f in (min, max)); M = o.matrix_world
    out[o.name] = dict(top=web(M @ Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2]))), up=web(M.to_3x3() @ Vector((0, 0, 1))), size=[round(hi[i] - lo[i], 5) for i in range(3)], origin=web(M.translation))
json.dump(out, open(a[1], 'w'), indent=0)
for n in ('stoley01', 'tv_screen', 'desk_top'): o = bpy.data.objects.get(n); o and print('PLACE', n, web(o.matrix_world.translation), [round(c, 4) for c in o.matrix_world.to_euler()])
for o in bpy.data.objects:
    if o.name.startswith(('lk_', 'launchkey', 'desk_top', 'chassis', 'end_plates', 'chair', 'lc_', 'mouse')) and o.type == 'MESH':
        B = [o.matrix_world @ Vector(b) for b in o.bound_box]; print('BOX', o.name, web(Vector([min(b[i] for b in B) for i in range(3)])), web(Vector([max(b[i] for b in B) for i in range(3)])))
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[0]), compress=False); print('CONTROLS', len(out))

"""Every candidate side by side at the same size, back of the hand and palm, in one neutral light.
  Blender -b --factory-startup --disable-autoexec --python lineup.py -- <out folder> [candidate,...]"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import bpy, math
from mathutils import Vector, Matrix
import sources as S, gpu_lock
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; out = os.path.abspath(a[0]); os.makedirs(out, exist_ok=True)
ALL = {'webxr': S.webxr, 'steamvr': S.steamvr, 'oga': S.oga, 'rocketbox': S.rocketbox, 'mint': S.mint, 'scan': S.blender_scan, 'mh_aksel': lambda: S.makehuman(forearm=False),
       'mh_african': lambda: S.makehuman('african', 'african-male-young', False), 'mh_eurasian': lambda: S.makehuman('eurasian', 'asian-male-young', False), 'mh_bronze': lambda: S.makehuman('bronze', forearm=False)}
for name in (a[1].split(',') if len(a) > 1 else ALL):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    o, arm = ALL[name]()
    if name.startswith('mh_'): o.modifiers.new('sub', 'SUBSURF').levels = 2
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(o.matrix_world); me.shade_smooth()
    P = np.array([v.co for v in me.vertices]); c = P.mean(0); _, _, V = np.linalg.svd(P - c, full_matrices=False)
    ax, side, nrm = (Vector(v) for v in V)                      # longest, across, through the palm
    d = np.dot(P - c, V[0]); k = np.dot(P - c, V[2])
    me.calc_loop_triangles(); print('STATS', name, len(me.vertices), 'verts', len(me.loop_triangles), 'tris', 'length', round(float(np.ptp(d)), 4))
    for x in list(sc.objects): bpy.data.objects.remove(x)
    # fingers have more vertices than the wrist in every candidate but one
    if ((d > 0).sum() < (d < 0).sum()) != (name == 'webxr'): ax = -ax
    side = ax.cross(nrm)
    R = Matrix((side, nrm, ax)).to_4x4(); size = .2 / float(np.ptp(d))
    me.transform(Matrix.Scale(size, 4) @ R @ Matrix.Translation(-Vector(c)))
    for i, rz in enumerate((0, math.pi)):
        h = bpy.data.objects.new(f'h{i}', me); h.location = ((i - .5) * .15, 0, 0); h.rotation_euler = (0, 0, rz); sc.collection.objects.link(h)
    for loc, e, s in (((-.5, -.6, .6), 9, .35), ((.7, -.5, .1), 2.2, .5), ((.2, .6, .5), 7, .25)):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = s; q = bpy.data.objects.new('l', l); q.location = loc; q.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(q)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.06, .06, .06, 1)
    cam = bpy.data.cameras.new('c'); cam.lens = 85; q = bpy.data.objects.new('c', cam); q.location = (0, -.78, 0); q.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(q); sc.camera = q
    gpu_lock.acquire('hands lineup'); sc.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; sc.cycles.samples = 20; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    sc.render.resolution_x, sc.render.resolution_y = 800, 600; sc.render.filepath = f'{out}/{name}.png'; bpy.ops.render.render(write_still=True)

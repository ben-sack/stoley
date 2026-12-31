"""Photograph the studio, or measure it.

  Blender -b --factory-startup --python render.py -- <day|night> <out.png> [--cam main|phone|top|x,y,z,x,y,z,fov] [--size 960x600] [--spp 48] [--wall concrete] [--wood oak] [--floor concrete]
  ... -- sweep <out.txt> --data <folder with hands.json and sweep.bin>      how near arms, cloth, records and sleeves come to anything new, on their whole way"""
import os, sys, argparse, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio.common import *
from studio import room

p = argparse.ArgumentParser(prog='render.py'); p.add_argument('light', choices=('day', 'night', 'sweep')); p.add_argument('out'); p.add_argument('--cam', default='main'); p.add_argument('--size', default='960x600'); p.add_argument('--spp', type=int, default=48)
p.add_argument('--wall', default='plaster'); p.add_argument('--wood', default='walnut'); p.add_argument('--floor', default='wood'); p.add_argument('--finish', default='alu'); p.add_argument('--data'); p.add_argument('--exposure', type=float); a = p.parse_args(sys.argv[sys.argv.index('--') + 1:]); out = os.path.abspath(a.out); os.makedirs(os.path.dirname(out), exist_ok=True)
fixed = room.build(a.light == 'night', a.wall, a.wood, a.finish, a.floor)

if a.light == 'sweep':                                                   # as in the bedroom test's preview_bedroom.py
    from mathutils.bvhtree import BVHTree
    H = json.load(open(f'{a.data}/hands.json')); P = np.fromfile(f'{a.data}/sweep.bin', np.float32).reshape(-1, 4); K = P[:, 3].astype(int); P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).astype(float); dg = bpy.context.evaluated_depsgraph_get(); rows = []
    for o in bpy.data.objects:
        if o in fixed or o.type != 'MESH' or o.name.startswith('outside'): continue
        me = o.evaluated_get(dg).to_mesh(); V = [o.matrix_world @ v.co for v in me.vertices]
        if not me.polygons: continue
        t = BVHTree.FromPolygons(V, [q.vertices[:] for q in me.polygons]); q = np.array(V); lo, hi = q.min(0), q.max(0); far = np.linalg.norm(np.maximum(0, np.maximum(lo - P, P - hi)), axis=1)
        for k, kind in enumerate(H['kinds']):
            i = np.nonzero(K == k)[0]; i = i[np.argsort(far[i])]; best = (.30, None)
            for j in i:
                if far[j] >= best[0]: break
                c, _, _, d = t.find_nearest(Vector(P[j]), best[0])
                if c is not None and d < best[0]: best = (d, P[j])
            if best[1] is not None: rows.append((best[0], kind, o.name, [round(float(c), 3) for c in best[1]]))
    rows.sort(key=lambda r: r[0]); open(out, 'w').write('\n'.join(f'{d * 100:6.1f} cm  {k:14s} {n:24s} at {c}' for d, k, n, c in rows) + '\n'); print('swept', len(P), 'points,', len({r[2] for r in rows}), 'new objects within 30 cm'); sys.exit(0)

w, h = map(int, a.size.split('x')); pos, aim, fov = room.CAMS[a.cam] if a.cam in room.CAMS else ((0, 0, 6), (0, 0, 0), 40) if a.cam == 'top' else (lambda q: (q[:3], q[3:6], q[6]))(list(map(float, a.cam.split(','))))
c = bpy.data.cameras.new('cam'); c.clip_start = .02; o = link(bpy.data.objects.new('cam', c)); scene.camera = o
if a.cam == 'top':                                                       # the plan: from straight above, without ceiling, in even light
    for q in bpy.data.objects:
        if q.type == 'LIGHT' or q.name.startswith(('ceiling', 'outside', 'neon', 'pl_')): q.hide_render = True
    c.type = 'ORTHO'; c.sensor_fit = 'VERTICAL'; c.ortho_scale = h / 200; o.location = ((LEFT + RIGHT) / 2, (FRONT + BACK) / 2, 8); g = scene.world.node_tree.nodes['Background']; g.inputs[0].default_value = (1, 1, 1, 1); g.inputs[1].default_value = 1.1      # 200 px to the metre
else: c.sensor_fit = 'VERTICAL'; c.angle = math.radians(fov); o.location = pos; o.rotation_euler = (Vector(aim) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
gpu(f'studio {a.light} {a.cam}'); s = scene.cycles; s.samples = a.spp; s.use_adaptive_sampling = True; s.max_bounces = 10; s.diffuse_bounces = 6; s.transparent_max_bounces = 16; s.sample_clamp_indirect = 5
scene.view_settings.look = 'AgX - Medium High Contrast'; scene.view_settings.exposure = a.exposure if a.exposure is not None else .4 if a.light == 'night' else .7; scene.render.resolution_x, scene.render.resolution_y = w, h; scene.render.filepath = out; bpy.ops.render.render(write_still=True)
print('triangles', sum(len(q.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh().loop_triangles) for q in bpy.data.objects if q.type == 'MESH'))

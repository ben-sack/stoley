"""The approved first-person record change in this room, at night, through the visitor's own eyes. The arms, sleeves, records and eyes are the site's own, taken out of
its files by the bedroom test's bedroom_hands.mjs (codex/ah-bedroom); hands() below follows its preview_bedroom.py. The flame print on the site's sleeves has its own shader and is left out.

  Blender -b --factory-startup --python hands.py -- <folder with hands.json, hands.bin, skin_*.png> <out folder> [which, part of a moment's name, commas] [samples] [scale]
Samples 0 renders nothing and lists what the arms touch instead: every visible object within 2 mm, how many points of the arm, how deep."""
import os, sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio.common import *
from studio import room
from mathutils import Quaternion

a = sys.argv[sys.argv.index('--') + 1:]; D, out = a[0].rstrip('/') + '/', os.path.abspath(a[1]); which = a[2].split(',') if len(a) > 2 else ['']; spp = int(a[3]) if len(a) > 3 else 96; size = float(a[4]) if len(a) > 4 else .6; os.makedirs(out, exist_ok=True)
room.build(True); H = json.load(open(D + 'hands.json')); F = np.fromfile(D + 'hands.bin', np.float32); R = lambda x, y, z: (x, -z, y)
skin = mat('hand_skin', col=D + 'skin_color.png', nortex=D + 'skin_normal.png', rough=.55, nor=.8); cloth = mat('hand_cloth', color=(.012, .012, .013), rough=.92, two_sided=True)
def mesh(n, at_, faces, uv, m):
    p = F[at_[0]:at_[0] + at_[1]].reshape(-1, 3); me = bpy.data.meshes.new(n); me.from_pydata([R(*q) for q in p.tolist()], [], np.array(faces).reshape(-1, 3).tolist()); u = F[uv[0]:uv[0] + uv[1]].reshape(-1, 2); l = me.uv_layers.new(name='UVMap').data; ix = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', ix); u = u[ix].copy(); u[:, 1] = 1 - u[:, 1]; l.foreach_set('uv', u.astype(np.float32).ravel()); me.materials.append(m); me.shade_smooth(); return link(bpy.data.objects.new(n, me))
def show(o, on):
    for c in [o, *o.children_recursive]: c.hide_render = not on
things = {o.name: o for o in bpy.data.objects if o.name.startswith(('record_', 'sleeve_')) and o.type == 'EMPTY'}; home = {n: o.matrix_basis.copy() for n, o in things.items()}; arm = bpy.data.objects['tt_tonearm']; rest = arm.matrix_basis.copy()
c = bpy.data.cameras.new('cam'); c.sensor_fit = 'VERTICAL'; c.clip_start = .02; eye = link(bpy.data.objects.new('cam', c)); scene.camera = eye
spp and gpu('studio hands'); s = scene.cycles; s.samples = spp; s.use_adaptive_sampling = True; s.max_bounces = 10; s.sample_clamp_indirect = 5; scene.view_settings.look = 'AgX - Medium High Contrast'; scene.view_settings.exposure = .4
def touch(name, made):
    """Distances from the points of the arms to the surfaces of everything visible; a negative one lies behind the surface."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); print('MOMENT', name)
    for q in made:
        P = [v.co.copy() for v in q.data.vertices]; lo, hi = ([f(p[i] for p in P) for i in range(3)] for f in (min, max)); near = []
        for o in bpy.data.objects:
            if o.type not in ('MESH', 'CURVE') or o in made or o.hide_render or o.name.startswith('cover_'): continue   # a cover is a bare plane on its card
            B = [o.matrix_world @ Vector(b) for b in o.bound_box]
            if any(min(b[i] for b in B) > hi[i] + .06 or max(b[i] for b in B) < lo[i] - .06 for i in range(3)): continue
            ev = o.evaluated_get(dg); me = ev.to_mesh()
            if not me.polygons: continue
            t = BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons]); d = []
            for p in P:
                h = t.find_nearest(p, .06)
                if h[0]: d.append(-h[3] if h[1].dot(p - h[0]) < 0 and h[3] < .012 else h[3])
            ev.to_mesh_clear()
            if d: near.append((min(d), sum(x < .002 for x in d), o.name))
        print('  ', q.name, '| touches:', '; '.join(f'{n} {k} points, deepest {x * 1000:.1f} mm' for x, k, n in sorted(near) if k) or 'nothing', '| nearest other:', '; '.join(f'{n} {x * 1000:.0f} mm' for x, k, n in sorted(near) if not k)[:150])
for m in H['moments']:
    if not any(w in m['name'] for w in which): continue
    arm.matrix_basis = rest
    for n, o in things.items(): o.matrix_basis = home[n]; show(o, n.startswith('sleeve_'))
    for n, q in m['nodes'].items():
        if n == 'arm': arm.matrix_basis = rest @ Matrix.Rotation(q['y'], 4, 'Z') @ Matrix.Rotation(q['x'], 4, 'X'); continue
        if 'position' in q: x, y, z = q['position']; i, j, k, w = q['rotation']; things[n].matrix_basis = Matrix.Translation((x, -z, y)) @ Quaternion((w, i, -k, j)).to_matrix().to_4x4()
        show(things[n], q.get('visible', True))
    made = [q for side in ('left', 'right') if side in m for q in (mesh('hand_' + side, m[side]['arm'], H['faces'][side], H['uv'], skin), mesh('cuff_' + side, m[side]['cloth'], H['clothFaces'][side], H['clothUv'][side], cloth))]
    if not spp: touch(m['name'], made); [bpy.data.objects.remove(q) for q in made]; continue
    e = m['eyes']; c.angle = math.radians(e['fov']); eye.location = R(*e['position']); eye.rotation_euler = (Vector(R(*e['target'])) - eye.location).to_track_quat('-Z', 'Y').to_euler(); px = (1440, 900) if m['screen'] == 'desktop' else (390, 844); k = size if m['screen'] == 'desktop' else size * 1.55
    scene.render.resolution_x, scene.render.resolution_y = (round(q * k) for q in px); scene.render.filepath = f"{out}/{m['name']}.png"; bpy.ops.render.render(write_still=True); [bpy.data.objects.remove(q) for q in made]

"""The bare right arm for the first-person hands: hand, forearm and most of the upper arm, runtime axes (Y up), wrist at the origin. CPU only.
  Blender -b --factory-startup --disable-autoexec --python build_arm.py -- <new work folder>
The left arm is the same mesh mirrored in the browser; its poses and movement are its own. fit_grips.py and pack.mjs come next: see make_arms.sh."""
import os, sys, json
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H]
import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
import sources
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT)
LENGTH = .193                 # wrist to the tip of the middle finger
TRIANGLES = 14600             # for one arm: both together stay under 30,000
UPPER = .19                   # upper arm kept, from the elbow
PAD = 8                       # pixels around each piece of skin texture
K = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), float)
FINGERS = [f'f{i}{j}' for i in range(1, 6) for j in (1, 2, 3)]; BONES = ['upper', 'fore', 'mid', 'cuff', 'hand'] + FINGERS
o, ar = sources.makehuman(upper=True); b = ar.data.bones; P = lambda n, e='head': np.array(getattr(b[n], e + '_local'))
w0 = P('wrist.R'); S = LENGTH / np.linalg.norm(P('finger3-3.R', 'tail') - w0); pt = lambda v: (np.asarray(v) - w0) @ K.T * S
J = {'wrist': pt(w0), 'elbow': pt(P('lowerarm01.R')), 'shoulder': pt(P('upperarm01.R'))}
for i in range(1, 6): J.update({f'f{i}{j}': pt(P(f'finger{i}-{j}.R')) for j in (1, 2, 3)}); J[f'f{i}t'] = pt(P(f'finger{i}-3.R', 'tail'))

up = pt([v.co for v in o.data.vertices]) - J['elbow']; ax = J['shoulder'] - J['elbow']; ax /= np.linalg.norm(ax); sources.keep_verts(o, lambda i: up[i] @ ax < UPPER)
o.modifiers.clear(); m = o.modifiers.new('s', 'SUBSURF'); m.levels = 1
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
d = bpy.data.objects.new('arm', me); bpy.context.scene.collection.objects.link(d)
for g in o.vertex_groups: d.vertex_groups.new(name=g.name)
# the hand keeps nearly all its triangles, the forearm and upper arm give theirs up
co = pt([v.co for v in me.vertices]); el = J['elbow'] / np.linalg.norm(J['elbow']); far = co @ el; g = d.vertex_groups.new(name='thin')
for i, x in enumerate(far): g.add([i], float(np.clip((x - .0) / .07, 0, 1)) * .97 + .03, 'REPLACE')
me.calc_loop_triangles(); n0 = len(me.loop_triangles); m = d.modifiers.new('d', 'DECIMATE'); m.ratio = TRIANGLES / n0; m.vertex_group = 'thin'; m.vertex_group_factor = 6; m.use_collapse_triangulate = True
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(d.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); me.calc_loop_triangles()
co = pt([v.co for v in me.vertices]); no = np.array([v.normal for v in me.vertices]) @ K.T; far = co @ el; uv = me.uv_layers[0].data; tri = np.array([t.vertices[:] for t in me.loop_triangles])
print('triangles', n0, '->', len(tri), 'of them hand', int((far[tri].min(1) < 0).sum()), 'scale', round(S, 4))

names = {x.index: x.name for x in d.vertex_groups}; L = np.linalg.norm(J['elbow']); W = np.zeros((len(co), len(BONES))); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
m1, m2 = ss(.02, L * .5, far), ss(L * .5, L * .92, far)            # the forearm turns along its length, as a real one does
for v in me.vertices:
    for x in v.groups:
        n = names[x.group]
        if n == 'thin': continue
        if n.startswith('lowerarm'): i = v.index; W[i, 3] += x.weight * (1 - m1[i]); W[i, 2] += x.weight * m1[i] * (1 - m2[i]); W[i, 1] += x.weight * m2[i]
        else: W[v.index, BONES.index('upper' if n.startswith('upperarm') else f'f{n[6]}{n[8]}' if n.startswith('finger') else 'hand')] += x.weight
W /= W.sum(1, keepdims=True)

# one vertex for each different place in the texture, then only the pieces of the body's texture that the arm uses
key, vi, ui, T = {}, [], [], []
for t in me.loop_triangles:
    q = []
    for l, v in zip(t.loops, t.vertices):
        k = (v, *(round(x, 5) for x in uv[l].uv))
        if k not in key: key[k] = len(vi); vi.append(v); ui.append(uv[l].uv[:])
        q.append(key[k])
    T.append(q)
vi, ui, T = np.array(vi), np.array(ui), np.array(T); root = np.arange(len(ui))
def find(i):
    while root[i] != i: root[i] = root[root[i]]; i = root[i]
    return i
for q in T: root[find(q[1])] = find(q[0]); root[find(q[2])] = find(q[0])
isl = np.array([find(i) for i in range(len(ui))]); px = np.stack((ui[:, 0], 1 - ui[:, 1]), 1) * 2048; g = np.zeros_like(px); rects, x0 = [], 0
for k in sorted(set(isl), key=lambda k: -(isl == k).sum()):
    s = isl == k; lo, hi = np.floor(px[s].min(0)) - PAD, np.ceil(px[s].max(0)) + PAD; g[s] = px[s] - lo + (x0, 0); rects.append([*map(int, (*lo, *hi)), x0]); x0 += int(hi[0] - lo[0])
size = [x0, max(r[3] - r[1] for r in rects)]
e = lambda a, b: (np.linalg.norm(co[vi][T[:, a]] - co[vi][T[:, b]], axis=1).sum() / np.linalg.norm(g[T[:, a]] - g[T[:, b]], axis=1).sum())
np.savez(OUT + '/arm.npz', v=co[vi], n=no[vi], uv=g / size, W=W[vi], tri=T, bones=np.array(BONES), joints=np.array(list(J)), at=np.array(list(J.values())))
json.dump({'size': size, 'rects': rects, 'metresPerPixel': float((e(0, 1) + e(1, 2)) / 2)}, open(OUT + '/atlas.json', 'w')); print('vertices', len(vi), 'atlas', size, rects, 'mm per pixel', round(float(e(0, 1)) * 1000, 2)); print({k: v.round(3).tolist() for k, v in J.items()})

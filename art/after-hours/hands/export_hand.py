"""Raw data for the browser hand: one left hand, wrist and sleeve in a neutral pose, bone weights, and the poses. CPU only.
  Blender -b --factory-startup --disable-autoexec --python export_hand.py -- <new folder> [earlier folder, to reuse its cloth: that step takes minutes]
Then textures.py and pack.mjs turn the folder into hand.glb and hand.json. See make_hand.sh."""
import os, sys, json, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
import holds, sleeve, sources
ARGS = sys.argv[sys.argv.index('--') + 1:]; OUT = ARGS[0]; os.makedirs(OUT)
SKIN_PAST = .055          # skin kept this far up the forearm, inside the sleeve
UPPER = .30               # sleeve past the elbow
PAD = 6                   # pixels around each piece of skin texture
AROUND, ALONG, STEP = 192, 240, 3      # simulated cloth, and how much coarser the exported sleeve is

t = time.time(); f = holds.fit('left'); h, p, M = f['hand'], f['params'], f['matrices']; print('FIT', f"{time.time() - t:.0f}s", f['report'])
w0 = h.head['wrist.R']; K = np.array(((-1, 0, 0), (0, 0, 1), (0, -1, 0)), float)      # solved right hand, Blender axes -> left hand, runtime axes
pt = lambda v: (np.asarray(v) - w0) @ K.T
FINGER = [f'finger{i}-{j}.R' for i in range(1, 6) for j in (1, 2, 3)]
BONES = ['upper', 'fore', 'mid', 'cuff', 'hand'] + [b[:-2] for b in FINGER]
elbow0 = h.head['lowerarm01.R']; ax0 = (elbow0 - w0) / np.linalg.norm(elbow0 - w0); L = float(np.linalg.norm(elbow0 - w0))

# ---- bones: no rest rotation, so a pose is just one rotation for each bone
parent = {'hand': None, 'cuff': None, 'mid': None, 'fore': None, 'upper': None}; head = {'hand': pt(w0), 'cuff': pt(w0), 'mid': pt(w0 + ax0 * L * .5), 'fore': pt(elbow0), 'upper': pt(elbow0)}
for b in FINGER: i, j = int(b[6]), int(b[8]); parent[b[:-2]] = 'hand' if j == 1 else f'finger{i}-{j - 1}'; head[b[:-2]] = pt(h.head[b])

def quat(R):
    from mathutils import Matrix
    q = Matrix((K @ R @ K.T).tolist()).to_quaternion(); return [round(c, 6) for c in (q.x, q.y, q.z, q.w)]
def pose(q):
    m = h.matrices(q, np.eye(3), np.zeros(3)); out = {}
    for b in FINGER:
        up = 'wrist.R' if b[8] == '1' else b[:8] + str(int(b[8]) - 1) + '.R'; out[b[:-2]] = quat(m[up][:3, :3].T @ m[b][:3, :3])
    return out
def but(**k):                                             # the grip with some joints changed, in degrees
    q = p.copy(); names = ['spread', 'cmc', 'twist', 'mp', 'ip']
    for n, v in k.items():
        if n in names: q[8 + names.index(n)] += np.radians(v)
    if 'knuckle' in k: q[[14, 17, 20, 23]] += np.radians(k['knuckle'])
    if 'middle' in k: q[[15, 18, 21, 24]] += np.radians(k['middle'])
    return q
# smoothing the mesh thins the fingertips a little, so the fingers close by what the browser check measured as gaps
SHORT = {2: .3, 3: 1.9, 4: .2, 5: .8}; LIFT = .0005; p = p.copy()
for i, mm in SHORT.items(): b = f'finger{i}'; reach = np.linalg.norm(h.v[h.pad[i]] - h.head[b + '-1.R']); p[14 + (i - 2) * 3] += mm / 1000 / reach
poses = {'pinch-edge': pose(p), 'open': pose(but(cmc=-16, mp=-12, ip=-6, knuckle=-16, middle=-6)), 'rest': pose(h.rest)}
centre = np.array((-holds.CENTRE[0], *holds.CENTRE[1:])); wrist = (M['wrist.R'] @ np.append(w0, 1))[:3]
data = {'bones': [{'name': b, 'parent': parent[b], 'head': head[b].round(6).tolist()} for b in BONES], 'poses': poses,
        'grip': {'position': (K @ (wrist - centre) + (0, LIFT, 0)).round(6).tolist(), 'rotation': quat(M['wrist.R'][:3, :3])},      # the wrist in the record's own space
        'forearm': L, 'upperarm': UPPER, 'axis': (K @ ax0).round(6).tolist(), 'pads': {}, 'wristRest': {'side': (K @ h.side).round(6).tolist(), 'palm': (K @ h.palm).round(6).tolist()}}

# ---- skin: cut inside the sleeve, smoothed once
ob = f['object']; faces = [tuple(reversed(q.vertices)) for q in ob.data.polygons]; far = (h.v - w0) @ ax0; 
ob.modifiers.clear(); m = ob.modifiers.new('s', 'SUBSURF'); m.levels = 1
sources.keep_verts(ob, lambda i: far[i] < SKIN_PAST)
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); me.calc_loop_triangles()
gi = {g.index: g.name for g in ob.vertex_groups}
bone_of = lambda n: BONES.index('cuff' if n.startswith('lowerarm') else n[:-2] if n.startswith('finger') else 'hand')
W = np.zeros((len(me.vertices), len(BONES)))
for v in me.vertices:
    for g in v.groups: W[v.index, bone_of(gi[g.group])] += g.weight
W /= W.sum(1, keepdims=True)
co = np.array([v.co for v in me.vertices]); no = np.array([v.normal for v in me.vertices]); uv = me.uv_layers[0].data

def write(name, P, N, UV, W, T):
    idx = np.argsort(-W, 1)[:, :4]; ww = np.take_along_axis(W, idx, 1); ww /= ww.sum(1, keepdims=True)
    for k, a, d in (('position', P, 'f4'), ('normal', N, 'f4'), ('uv', UV, 'f4'), ('joints', idx, 'u2'), ('weights', ww, 'f4'), ('index', T, 'u4')): np.asarray(a).astype(d).tofile(f'{OUT}/{name}.{k}.bin')
    print(name, len(P), 'vertices', len(T), 'triangles')
key, vi, ui, tri = {}, [], [], []
for tr in me.loop_triangles:
    q = []
    for l, v in zip(tr.loops, tr.vertices):
        k = (v, *(round(x, 6) for x in uv[l].uv))
        if k not in key: key[k] = len(vi); vi.append(v); ui.append(uv[l].uv[:])
        q.append(key[k])
    tri.append((q[0], q[2], q[1]))                        # mirrored, so the other way round
ui, tri = np.array(ui), np.array(tri); root = np.arange(len(ui))       # the wrist and the hand are separate pieces of the body's texture: pack just those two
def find(i):
    while root[i] != i: root[i] = root[root[i]]; i = root[i]
    return i
for q in tri: root[find(q[1])] = find(q[0]); root[find(q[2])] = find(q[0])
isl = np.array([find(i) for i in range(len(ui))]); px = np.stack((ui[:, 0], 1 - ui[:, 1]), 1) * 2048; g = np.zeros_like(px); rects, x0 = [], 0
for k in sorted(set(isl), key=lambda k: -(isl == k).sum()):
    s = isl == k; lo, hi = np.floor(px[s].min(0)) - PAD, np.ceil(px[s].max(0)) + PAD; g[s] = px[s] - lo + (x0, 0); rects.append([*map(int, (*lo, *hi)), x0]); x0 += int(hi[0] - lo[0])
size = [x0, max(r[3] - r[1] for r in rects)]; g /= size; data['atlas'] = {'size': size, 'rects': rects}      # rects: box in the 2048 px skin, then its x in the atlas
write('skin', pt(co[vi]), no[vi] @ K.T, g, W[vi], tri)
e = lambda a, b: np.linalg.norm(co[vi][tri[:, a]] - co[vi][tri[:, b]], axis=1).sum() / np.linalg.norm((g[tri[:, a]] - g[tri[:, b]]) * size, axis=1).sum(); data['metresPerPixel'] = round(float(e(0, 1) + e(1, 2)) / 2, 6)
for i in range(1, 6): data['pads'][f'finger{i}'] = int(np.argmin(np.linalg.norm(co[vi] - h.v[h.pad[i]], axis=1)))

# ---- sleeve: settled over the arm as it is held, then taken back to the neutral pose
at = lambda b: (M[b] @ np.append(h.head[b], 1))[:3] * (-1, 1, 1); t = time.time()
if len(ARGS) > 1: S, T = np.load(ARGS[1] + '/cloth.npy'), np.load(ARGS[1] + '/along.npy')
else:
    out, T = sleeve.settle('sleeve', f['verts'], faces, at('wrist.R'), at('lowerarm01.R'), beyond=UPPER, around=AROUND, along=ALONG, ribs=0, rib=0); print('cloth', f'{time.time() - t:.0f}s')
    Mi = np.linalg.inv(M['lowerarm02.R']); S = np.array([v.co for v in out.vertices]) * (-1, 1, 1); S = pt(S @ Mi[:3, :3].T + Mi[:3, 3]).reshape(ALONG, AROUND, 3)
np.save(OUT + '/cloth.npy', S); np.save(OUT + '/along.npy', T); data['sleeve'] = {'length': float(T[-1] - T[0]), 'cuff': .045, 'ribs': 44, 'step': STEP, 'past': .016}
json.dump(data, open(OUT + '/raw.json', 'w'), indent=1); print('ok', OUT)

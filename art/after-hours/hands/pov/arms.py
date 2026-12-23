"""Five right arms in one form: rest vertices, faces, UVs, weights for the same 17 bones, and joint positions. Blender axes, metres,
each scaled to the same hand length. Files are read as data only; no code from them runs. Needs Blender for the .blend and glTF files."""
import io, json, math, os, sys, zipfile
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import bpy, numpy as np
import sources
S = os.path.join(sources.D, 'sources') + '/'
FINGERS = [f'f{i}{j}' for i in range(1, 6) for j in (1, 2, 3)]          # f1 is the thumb, f5 the little finger; 1 is nearest the palm
BONES = ['fore', 'hand'] + FINGERS
LENGTH = .19                                                             # wrist to the tip of the middle finger
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)

def rot(axis, a):
    x, y, z = axis; c, s = math.cos(a), math.sin(a); C = 1 - c
    return np.array(((c + x*x*C, x*y*C - z*s, x*z*C + y*s), (y*x*C + z*s, c + y*y*C, y*z*C - x*s), (z*x*C - y*s, z*y*C + x*s, c + z*z*C)))
def about(axis, a, p):
    M = np.eye(4); M[:3, :3] = rot(axis, a); M[:3, 3] = p - M[:3, :3] @ p; return M

class Arm:
    def __init__(s, name, v, faces, uv, W, joints, mats=None, slot=None):
        """faces: vertex numbers per face; uv: one per face corner, in order; W: vertices x BONES; joints: elbow, wrist, f11..f53, f1t..f5t."""
        keep = W.sum(1) > .5; idx = -np.ones(len(v), int); idx[keep] = np.arange(keep.sum()); fk = [all(keep[i] for i in f) for f in faces]
        c = np.cumsum([0] + [len(f) for f in faces]); s.name = name
        s.uv = np.concatenate([uv[c[k]:c[k + 1]] for k in range(len(faces)) if fk[k]]); s.slot = None if slot is None else np.array([slot[k] for k in range(len(faces)) if fk[k]])
        s.faces = [[int(idx[i]) for i in f] for f, k in zip(faces, fk) if k]; s.ids = np.where(keep)[0]
        w = np.array(joints['wrist'], float); s.scale = LENGTH / np.linalg.norm(joints['f3t'] - w)
        s.j = {k: (np.array(p, float) - w) * s.scale for k, p in joints.items()}; s.v = (v[keep] - w) * s.scale
        s.W = W[keep] / W[keep].sum(1, keepdims=True)
        # frame of the hand: fingers, towards the thumb, out of the palm
        s.fwd = unit((s.j['f21'] + s.j['f51']) / 2); t = s.j['f21'] - s.j['f51']; s.side = unit(t - s.fwd * (t @ s.fwd)); s.palm = np.cross(s.side, s.fwd)
        s.axis, s.pad, s.paddir = {}, {}, {}
        for f in range(1, 6):
            h, e = s.j[f'f{f}3'], s.j[f'f{f}t']; d = unit(e - h); own = np.where(s.W[:, BONES.index(f'f{f}3')] > .6)[0]; q = s.v[own] - h
            along = q @ d / np.linalg.norm(e - h); off = q - np.outer(q @ d, d); mid = (along > .2) & (along < .9)
            thin = unit(np.linalg.svd(off[mid] - off[mid].mean(0), full_matrices=False)[2][1]); to = s.palm if f > 1 else unit(s.palm + .6 * s.fwd - .4 * s.side)
            thin -= d * (thin @ d); thin = unit(thin) * np.sign(thin @ to); s.paddir[f] = thin
            sel = own[(along > .5) & (along < .85)]; s.pad[f] = sel[np.argmax((s.v[sel] - h) @ thin)]
            s.axis[f] = unit(np.cross(d, thin if f == 1 else s.palm))

    def matrices(s, a, root=np.eye(4)):
        """a, radians: wrist, wrist_side, t = (spread, base, twist, middle, end), f2..f5 = (splay, knuckle, middle[, end])."""
        M = {'hand': root, 'fore': root @ about(s.side, a.get('wrist', 0), s.j['wrist']) @ about(s.palm, a.get('wrist_side', 0), s.j['wrist'])}; j = s.j
        t = a.get('t', (0,) * 5); c = root @ about(s.palm, t[0], j['f11']) @ about(s.axis[1], t[1], j['f11']) @ about(unit(j['f12'] - j['f11']), t[2], j['f11']); M['f11'] = c
        c = c @ about(s.axis[1], t[3], j['f12']); M['f12'] = c; M['f13'] = c @ about(s.axis[1], t[4], j['f13'])
        for f in (2, 3, 4, 5):
            q = a.get(f'f{f}', (0, 0, 0)); c = root @ about(s.palm, q[0], j[f'f{f}1']) @ about(s.axis[f], q[1], j[f'f{f}1']); M[f'f{f}1'] = c
            c = c @ about(s.axis[f], q[2], j[f'f{f}2']); M[f'f{f}2'] = c; M[f'f{f}3'] = c @ about(s.axis[f], q[3] if len(q) > 3 else q[2] * .6, j[f'f{f}3'])
        return M
    def skin(s, M, ids=slice(None)):
        A = (s.W[ids] @ np.array([M[b] for b in BONES])[:, :3].reshape(len(BONES), 12)).reshape(-1, 3, 4); return (A[:, :, :3] @ s.v[ids][:, :, None])[:, :, 0] + A[:, :, 3]
    def mesh(s, v, name=None):
        me = bpy.data.meshes.new(name or s.name); me.from_pydata(v.tolist(), [], s.faces); me.uv_layers.new(name='UVMap').data.foreach_set('uv', s.uv.ravel().astype('f')); me.shade_smooth()
        return me

def _mesh(o):
    m = o.data; v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', v); uv = np.empty(len(m.loops) * 2); m.uv_layers[0].data.foreach_get('uv', uv)
    return v.reshape(-1, 3), [list(p.vertices) for p in m.polygons], uv.reshape(-1, 2), [p.material_index for p in m.polygons]

def makehuman():
    o, ar = sources.makehuman(); v, f, uv, _ = _mesh(o); W = np.zeros((len(v), len(BONES))); b = ar.data.bones; P = lambda n, e='head': np.array(getattr(b[n], e + '_local'))
    name = lambda g: 'fore' if g.startswith('lowerarm') else f'f{g[6]}{g[8]}' if g.startswith('finger') else 'hand'
    for x in o.data.vertices:
        for g in x.groups: W[x.index, BONES.index(name(o.vertex_groups[g.group].name))] += g.weight
    J = {'elbow': P('lowerarm01.R'), 'wrist': P('wrist.R')}
    for i in range(1, 6): J.update({f'f{i}{j}': P(f'finger{i}-{j}.R') for j in (1, 2, 3)}); J[f'f{i}t'] = P(f'finger{i}-3.R', 'tail')
    return Arm('makehuman', v, f, uv, W, J)

def charmorph(who):
    """Antonia and Reom: mesh from the .blend, weights and joints from the .npz beside it."""
    d = S + who; ob = {'antonia': 'cm_antonia', 'reom': 'cm_reom'}[who]
    with bpy.data.libraries.load(d + '/char.blend') as (a, c): c.objects = [ob]
    v, f, uv, slot = _mesh(c.objects[0])
    def table(p):
        z = np.load(p, allow_pickle=False); n = [x.decode() for x in z['names'].tobytes().split(b'\0') if x]; e = np.cumsum(z['cnt'].astype(int))
        return {k: (z['idx'][b - c:b].astype(int), z['weights'][b - c:b]) for k, b, c in zip(n, e, z['cnt'].astype(int))}
    J0 = {k: (v[i] * w[:, None]).sum(0) / w.sum() for k, (i, w) in table(d + '/joints/rigify.npz').items()}; W = np.zeros((len(v), len(BONES)))
    N = {1: 'thumb', 2: 'f_index', 3: 'f_middle', 4: 'f_ring', 5: 'f_pinky'}
    def bone(k):
        k = k[4:]
        if k.startswith('forearm.R'): return 'fore'
        if k == 'hand.R' or (k.startswith('palm') and k.endswith('.R')): return 'hand'
        for i, n in N.items():
            if k.startswith(n) and k.endswith('.R'): return f'f{i}{int(k.split(".")[1])}'
    for k, (i, w) in table(d + '/weights/rigify.npz').items():
        if bone(k): np.add.at(W[:, BONES.index(bone(k))], i, w)
    J = {'elbow': J0['joint_upper_arm.R_tail'], 'wrist': J0['joint_forearm.R_tail']}
    for i, n in N.items():
        head = J0.get(f'joint_{n}.01.R_head', J0.get(f'joint_palm.0{i - 1}.R_tail') if i > 1 else None); J[f'f{i}1'] = head
        J[f'f{i}2'], J[f'f{i}3'], J[f'f{i}t'] = (J0[f'joint_{n}.0{k}.R_tail'] for k in (1, 2, 3))
    return Arm(who, v, f, uv, W, J, slot=slot)

def godot():
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=S + 'godot-xr-tools/model/Hand_Nails_R.gltf'); new = [o for o in bpy.data.objects if o not in before]
    o = next(x for x in new if x.type == 'MESH' and 'Hand' in x.name); ar = next(x for x in new if x.type == 'ARMATURE'); v, f, uv, _ = _mesh(o); T = np.array(o.matrix_world); v = v @ T[:3, :3].T + T[:3, 3]
    P = lambda n: np.array(ar.matrix_world @ ar.data.bones[n].head_local); W = np.zeros((len(v), len(BONES))); N = {1: 'Thumb', 2: 'Index', 3: 'Middle', 4: 'Ring', 5: 'Little'}
    parts = lambda i: ('Metacarpal', 'Proximal', 'Distal') if i == 1 else ('Proximal', 'Intermediate', 'Distal'); names = {}
    for i, n in N.items():
        for j, p in enumerate(parts(i), 1): names[f'{n}_{p}_R'] = f'f{i}{j}'
        names[f'{n}_Tip_R'] = f'f{i}3'
    for x in o.data.vertices:
        for g in x.groups: W[x.index, BONES.index(names.get(o.vertex_groups[g.group].name, 'hand'))] += g.weight
    J = {'wrist': P('Wrist_R')}
    for i, n in N.items(): J.update({f'f{i}{j}': P(f'{n}_{p}_R') for j, p in enumerate(parts(i), 1)}); J[f'f{i}t'] = P(f'{n}_Tip_R')
    J['elbow'] = J['wrist'] * 2.3 - J['f31'] * 1.3                       # it has no forearm: only for the camera
    for q in new: bpy.data.objects.remove(q)
    return Arm('godot', v, f, uv, W, J)

def mhr():
    def read(z, *names):
        zf = zipfile.ZipFile(S + f'mhr/mhr-assets-v1-{z}.zip'); inner = zipfile.ZipFile(io.BytesIO(zf.read([n for n in zf.namelist() if n.endswith('.npz')][0])))
        return [np.lib.format.read_array(io.BytesIO(inner.read(n + '.npy')), allow_pickle=False) for n in names]
    names, inv = read('common', 'joint_names', 'inverse_bind_pose'); v, f, tf, t, si, sw = read('lod1', 'base_shape', 'faces', 'texcoord_faces', 'texcoords', 'skin_indices', 'skin_weights')
    names = [str(n) for n in names]
    def head(q):                                                        # inverse bind: translation, rotation (x y z w), scale
        t0, (x, y, z, w), k = q[:3], q[3:7], q[7]; R = np.array(((1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)), (2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)), (2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)))); return -(R.T @ t0) / k
    P = {n: head(q) for n, q in zip(names, inv)}; conv = lambda a: np.stack((a[..., 0], -a[..., 2], a[..., 1]), -1) * .01
    if os.environ.get('SHOW'): print({n: P[n].round(1).tolist() for n in names if n.startswith('r_')})
    N = {1: 'thumb', 2: 'index', 3: 'middle', 4: 'ring', 5: 'pinky'}; W = np.zeros((len(v), len(BONES)))
    def bone(n):
        if not n.startswith('r_'): return None
        if n.startswith(('r_lowarm', 'r_wrist_twist')) : return 'fore'
        if n in ('r_wrist', 'r_pinky0', 'r_thumb0'): return 'hand'
        for i, k in N.items():
            if n.startswith('r_' + k): return f'f{i}3' if n.endswith('_null') else f'f{i}{n[len(k) + 2]}'
    for j, n in enumerate(names):
        b = bone(n)
        if b: np.add.at(W[:, BONES.index(b)], np.where(si == j)[0], sw[si == j])
    J = {'elbow': conv(P['r_lowarm']), 'wrist': conv(P['r_wrist'])}
    for i, k in N.items():
        for q in (1, 2, 3): J[f'f{i}{q}'] = conv(P[f'r_{k}{q}'])
        tip = conv(v)[np.argmax((conv(v) - J[f'f{i}3']) @ unit(J[f'f{i}3'] - J[f'f{i}2']) * (W[:, BONES.index(f'f{i}3')] > .5))]; J[f'f{i}t'] = tip
    return Arm('mhr', conv(v), f.tolist(), t[tf].reshape(-1, 2), W, J)

ALL = {'makehuman': makehuman, 'reom': lambda: charmorph('reom'), 'antonia': lambda: charmorph('antonia'), 'godot': godot, 'mhr': mhr}

def lm(res, p, steps=60, eps=1e-5):
    """Least squares by Levenberg and Marquardt, derivatives by differences."""
    p = np.array(p, float); lam = 1e-2; r = res(p); c = r @ r
    for _ in range(steps):
        J = np.empty((len(r), len(p)))
        for i in range(len(p)): q = p.copy(); q[i] += eps; J[:, i] = (res(q) - r) / eps
        A, g = J.T @ J, J.T @ r; old = c
        for _ in range(8):
            q = p - np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-6), g); rq = res(q); cq = rq @ rq
            if cq < c: p, r, c = q, rq, cq; lam *= .4; break
            lam *= 4
        if old - c < 1e-7 * old: break
    return p, c

def bends(s):
    """How far each finger is already bent at rest (knuckle, middle, end), so that different rest poses can be given the same final pose."""
    out = {}
    for f in (2, 3, 4, 5):
        p = [s.j[f'f{f}{k}'] for k in (1, 2, 3)] + [s.j[f'f{f}t']]; a = [math.atan2(d @ s.palm, d @ s.fwd) for d in (p[1] - p[0], p[2] - p[1], p[3] - p[2])]
        out[f] = (a[0], a[1] - a[0], a[2] - a[1])
    return out
def posed(s, fingers, **a):
    """fingers: final (knuckle, middle, end) in degrees for f2 to f5."""
    b = bends(s); return {**a, **{f'f{f}': (0, *(math.radians(x) - r for x, r in zip(fingers[f], b[f]))) for f in (2, 3, 4, 5)}}
def pinch(s, fingers):
    """Thumb and pointer finger meet pad to pad with a record's thickness between them; the other fingers as given."""
    base = posed(s, fingers); f2 = np.array(base['f2']); ids = [s.pad[1], s.pad[2]]
    lo, hi = np.radians([-20, -30, -60, -20, -30]), np.radians([45, 55, 60, 50, 60])
    def pose(p): return {**base, 't': tuple(p[:5]), 'f2': tuple(f2 + (0, p[5], p[6], p[6] * .5))}
    def res(p):
        M = s.matrices(pose(p)); a, b = s.skin(M, ids); da, db = M['f13'][:3, :3] @ s.paddir[1], M['f23'][:3, :3] @ s.paddir[2]
        return np.concatenate(((a - b + db * .0021 * 0 - da * -.0021) * 600, (da + db) * .8, p * .35, np.clip(lo - p[:5], 0, None) * 20, np.clip(p[:5] - hi, 0, None) * 20))
    p, c = lm(res, np.zeros(7)); a, b = s.skin(s.matrices(pose(p)), ids); print('PINCH', s.name, 'gap mm', round(float(np.linalg.norm(a - b)) * 1000, 1), 'cost', round(float(c), 2), np.degrees(p).round().tolist()); return pose(p)

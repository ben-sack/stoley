"""A healthy grown man's arm from the thin one: the skin is moved outwards, by its own amount in every place. Bones, weights, triangles and texture places stay.
  python fuller.py <arm data folder> <frames of fuller_frames.mjs> <new folder>
Skin that takes hold of something hardly moves. Then the arm is put into every pose of the record change, and skin that would go deeper into
a record, a cover, the tonearm or another finger than it did before is drawn back until it does not. Writes the same files as it read."""
import sys, os, json, shutil
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from body import *
from girth import load
SRC, FRAMES, OUT = sys.argv[1:4]; A = Arm(SRC + '/arm.npz'); J = json.load(open(FRAMES)); B = J['bones']; assert B == A.bones and not os.path.exists(OUT)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); nrm = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
base = np.fromfile(SRC + '/arm.position.bin', 'f4').reshape(-1, 3).astype(float); light = np.fromfile(SRC + '/arm.normal.bin', 'f4').reshape(-1, 3).astype(float)
_, one, back = np.unique(base.round(6), axis=0, return_index=True, return_inverse=True); back = back.ravel(); n = len(one); tri = back[A.tri]; W = A.W[one]; g = lambda *k: W[:, [B.index(x) for x in k]].sum(1)
E = np.unique(np.sort(np.concatenate((tri[:, :2], tri[:, 1:], tri[:, ::2])), 1), axis=0); E = E[E[:, 0] != E[:, 1]]; I, K = np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]]; deg = np.bincount(I, minlength=n)
def soft(x, times, h=.5):
    s = x.shape; x = x.reshape(n, -1)
    for _ in range(times): x = x * (1 - h) + np.stack([np.bincount(I, x[K, c], n) for c in range(x.shape[1])], 1) / deg[:, None] * h
    return x.reshape(s)
def normals(v): f = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]]); return nrm(np.stack([sum(np.bincount(tri[:, k], f[:, c], n) for k in range(3)) for c in range(3)], 1))

# ---- how much, and where. Millimetres by distance from the wrist, up the arm and into the hand
v = base[one]; N = nrm(soft(normals(v), 6)); far, into = v @ A.el, v @ A.fwd; mm = lambda x, at, y: np.interp(x, at, np.array(y) / 1000)
arm = mm(far, [0, .03, .06, .10, .15, .20, .26, .32, .45], [5.6, 5.7, 6.6, 7.4, 7.3, 6.8, 6.2, 5.4, 5.0]); inner = np.clip(N @ A.palm, 0, 1)
hand = mm(into, [0, .018, .036, .058, .085, .11], [5.6, 4.6, 3.6, 2.7, 2.1, 1.7]) * (1 - .25 * inner * ss(.04, .06, into)); fingers, share, pads = np.zeros(n), np.zeros(n), np.zeros(n)
SIZE = {1: (3.4, 1.55, 1.15), 2: (2.0, 1.5, 1.05), 3: (2.0, 1.5, 1.05), 4: (2.0, 1.45, 1.0), 5: (1.9, 1.35, .95)}          # first, middle and last part of each finger, on its back
for f in range(1, 6):
    own = [g(f'f{f}{k}') for k in (1, 2, 3)]; c = N @ A.paddir[f]; where = 1 - ss(-.35, .62, c)          # full on the back, half at the sides, nothing where the finger touches
    a, b = A.j[f'f{f}3'], A.j[f'f{f}t']; tip = ss(.55, 1.05, (v - a) @ (b - a) / ((b - a) @ (b - a))); first = where if f > 1 else 1 - .35 * ss(0, .8, c)
    fingers += (own[0] * SIZE[f][0] * first + own[1] * SIZE[f][1] * where + own[2] * SIZE[f][2] * where * (1 - .75 * tip)) / 1000; share += sum(own)
    pads = np.maximum(pads, own[2] * ss(.25, .6, c) + own[1] * ss(.35, .7, c) * (f > 1))
blend = ss(-.012, .012, far); G = (arm * blend + (1 - blend) * hand) * (1 - share) + fingers
# the hollows between tendons and between knuckles fill up, the ridges stay
last = g(*[f'f{f}3' for f in range(1, 6)]); dent = np.clip(((soft(v, 14) - v) * N).sum(1), 0, .0018) * (1 - pads) * (1 - last) * ss(.05, -.01, far) * np.clip(.35 - N @ A.palm, 0, 1)
G = (soft(G, 5) + soft(dent, 2) * .8) * (1 - .9 * pads)

# ---- the arm in the poses of the change, against the things it handles
def mat(q): x, y, z, w = q; return np.array(((1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)), (2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)), (2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y))))
def slab(q, lo, hi): d = np.maximum(np.array(lo) - q, q - np.array(hi)); return np.linalg.norm(np.clip(d, 0, None), axis=1) + np.minimum(d.max(1), 0)
PIVOT, SPINDLE = np.array((-.44, .8675, -1.785)), np.array((-.655, .8463, -1.7)); HEAD = rot((0, 1, 0), math.radians(-6))
def solids(f):
    out = []
    for t in f['things']: R, p = mat(t['q']), np.array(t['p']); out.append((lambda x, R=R, p=p: slab((x - p) @ R, (-.1575, 0, -.0024), (.1575, .315, .0024))) if t['kind'] == 'cover' else (lambda x, R=R, p=p: record((x - p) @ R)))
    R = rot((0, 1, 0), f['arm']['y']) @ rot((1, 0, 0), f['arm']['x']); shell = PIVOT + R @ np.array((.002, -.007, .198)); w = lambda x, y, z: shell + R @ HEAD @ np.array((x, z, -y)); p, q, e = w(.009, -.042, .001), w(.016, -.044, .0015), w(.022, -.046, .005)
    parts = [capsule(p, q, .0011), capsule(q, e, .0011), lambda x: slab((x - shell) @ (R @ HEAD), (-.0095, -.010, -.004), (.0095, .003, .05)), capsule(PIVOT + R @ np.array((0, .001, -.05)), PIVOT + R @ np.array((.01, -.004, .19)), .009)]
    return out + [lambda x: np.min([d(x) for d in parts], 0), lambda x: np.minimum(deck(x - SPINDLE), platter(x - SPINDLE))]
ids = np.where(far < .03)[0]; of = np.stack([g(f'f{f}1', f'f{f}2', f'f{f}3') for f in range(1, 6)], 1)[ids]; finger = np.where(of.sum(1) > .5, of.argmax(1) + 1, 0); tips = last[ids] > .2
kept = {s: load(SRC, s) for s in ('left', 'right')}; delta = {s: kept[s][0][one] - v for s in kept}          # what each hand has of its own round the thumb
blended = lambda M, i: (W[i] @ M.reshape(len(B), 12)).reshape(-1, 3, 4)
def pose(M, x, i): T = blended(M, i); return (T[:, :, :3] @ x[:, :, None])[:, :, 0] + T[:, :, 3]
world = lambda p, s: p * (-1, 1, 1) if s == 'left' else p
moments = [(f, s, np.array(f[s]).reshape(-1, 3, 4)) for f in J['frames'] for s in ('left', 'right') if s in f]; near, pairs = [], []
for f, s, M in moments:                                          # skin within 8 mm of something
    p = world(pose(M, (v + delta[s])[ids], ids), s)
    for d in solids(f):
        o = d(p); q = np.where(o < .008)[0]
        if len(q): near.append((s, M, d, ids[q], o[q]))
for f, s, M in moments[::9]:                                     # and skin of one finger beside that of another, or of the palm
    x = v + delta[s]; whole = pose(M, x, np.arange(n)); p, face = whole[ids], normals(whole)[ids]
    for a, b in ((1, 2), (1, 3), (2, 3), (3, 4), (4, 5), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0)):
        for i, j in ((a, b), (b, a)):
            A_, B_ = np.where((finger == i) & (tips | (j > 0)))[0], np.where((finger == j) & (tips | (i > 0) | (j == 0)))[0]
            if not len(A_) or not len(B_): continue
            D = ((p[A_][:, None] - p[B_][None]) ** 2).sum(-1); c = D.argmin(1); m = (np.sqrt(D[np.arange(len(A_)), c]) < .006) & ((face[A_] * face[B_[c]]).sum(1) < .2)
            if m.any(): q, r = A_[m], B_[c[m]]; pairs.append((s, M, ids[q], ids[r], ((p[q] - p[r]) * face[r]).sum(1), face[r]))
k = np.ones(n); back_by = lambda old, new, goal: np.where((new < goal) & (new < old), np.clip((old - goal) / np.maximum(old - new, 1e-7), 0, 1), 1)
for turn in range(14):
    x = N * (G * k)[:, None]; cut = np.ones(n)
    for s, M, d, i, old in near: np.minimum.at(cut, i, back_by(old, d(world(pose(M, (v + delta[s] + x)[i], i), s)), np.minimum(old, .0002) - .00004))
    for s, M, i, j, old, face in pairs:
        go = lambda q: np.einsum('vij,vj->vi', blended(M, q)[:, :, :3], x[q]); r = back_by(old, old + ((go(i) - go(j)) * face).sum(1), np.minimum(old, .0001)); np.minimum.at(cut, i, r); np.minimum.at(cut, j, r)
    if (cut > .995).all(): break
    if turn < 9: k = k * np.minimum(cut, soft(cut, 3)); k = np.minimum(k, soft(k, 2))          # with a gentle edge
    else: k = k * cut
G = G * k; x = N * G[:, None]; print('held back', int((k < .9).sum()), 'of', n, 'points; most outwards', round(G.max() * 1000, 1), 'mm;', turn + 1, 'rounds; pads moved at most', round(G[pads > .8].max() * 1000, 2), 'mm')

# ---- written as it was read. Light falls on the new skin as on the old, turned by as much as the surface has turned
def turned(o, a, b): c = np.cross(a, b); q = np.concatenate((c, 1 + (a * b).sum(1)[:, None]), 1); q /= np.linalg.norm(q, axis=1, keepdims=True); t = 2 * np.cross(q[:, :3], o); return nrm(o + q[:, 3:] * t + np.cross(q[:, :3], t))
os.makedirs(OUT)
for f in os.listdir(SRC):
    if f not in ('shape.bin', 'arm.npz', 'arm.position.bin', 'arm.normal.bin'): shutil.copyfile(f'{SRC}/{f}', f'{OUT}/{f}')
new = turned(light, normals(v)[back], normals(v + x)[back]); (base + x[back]).astype('f4').tofile(OUT + '/arm.position.bin'); new.astype('f4').tofile(OUT + '/arm.normal.bin')
z = dict(np.load(SRC + '/arm.npz')); z['v'], z['n'] = base + x[back], new; np.savez(OUT + '/arm.npz', **z)
raw = bytearray(open(SRC + '/shape.bin', 'rb').read()); where = json.load(open(SRC + '/pov.json'))['shapes']
for s in ('left', 'right'):
    at, m = where[s]; at += m * 8 + m % 2 * 4; _, own, i = kept[s]; w = v + delta[s]; raw[at:at + m * 3] = (turned(nrm(own), normals(w)[back], normals(w + x)[back])[i] * 127).round().astype('i1').tobytes()
open(OUT + '/shape.bin', 'wb').write(raw)

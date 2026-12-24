"""The exported arm and the things it must not go through, in plain numpy. Runtime axes, metres. Everything is a right arm; a left one is solved mirrored."""
import math, numpy as np
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
FINGERS = [f'f{i}{j}' for i in range(1, 6) for j in (1, 2, 3)]

def rot(axis, a):
    x, y, z = axis; c, s = math.cos(a), math.sin(a); C = 1 - c
    return np.array(((c + x*x*C, x*y*C - z*s, x*z*C + y*s), (y*x*C + z*s, c + y*y*C, y*z*C - x*s), (z*x*C - y*s, z*y*C + x*s, c + z*z*C)))
def rotvec(p): a = np.linalg.norm(p); return rot(p / a, a) if a > 1e-9 else np.eye(3)
def about(axis, a, p): M = np.eye(4); M[:3, :3] = rot(axis, a); M[:3, 3] = p - M[:3, :3] @ p; return M
def quat(R):
    t = np.trace(R); q = np.array((R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1], 1 + t)) if t > -.5 else None
    if q is None:
        i = int(np.argmax(np.diag(R))); j, k = (i + 1) % 3, (i + 2) % 3; q = np.zeros(4); q[i] = 1 + R[i, i] - R[j, j] - R[k, k]; q[j] = R[j, i] + R[i, j]; q[k] = R[k, i] + R[i, k]; q[3] = R[k, j] - R[j, k]
    q = q / np.linalg.norm(q); return [round(float(c), 6) for c in q]

class Arm:
    def __init__(s, path):
        z = np.load(path, allow_pickle=False); s.v, s.n, s.W, s.tri = z['v'], z['n'], z['W'], z['tri']; s.bones = [str(b) for b in z['bones']]; s.j = {str(k): p for k, p in zip(z['joints'], z['at'])}
        s.fwd = unit((s.j['f21'] + s.j['f51']) / 2); t = s.j['f21'] - s.j['f51']; s.side = unit(t - s.fwd * (t @ s.fwd)); s.palm = np.cross(s.side, s.fwd)
        s.el = unit(s.j['elbow']); s.L = float(np.linalg.norm(s.j['elbow'])); s.axis, s.pad, s.paddir, s.tipdir = {}, {}, {}, {}
        s.main = s.W.argmax(1)
        for f in range(1, 6):
            h, e = s.j[f'f{f}3'], s.j[f'f{f}t']; d = unit(e - h); own = np.where(s.W[:, s.bones.index(f'f{f}3')] > .6)[0]; q = s.v[own] - h
            along = q @ d / np.linalg.norm(e - h); off = q - np.outer(q @ d, d); mid = (along > .2) & (along < .9)
            thin = unit(np.linalg.svd(off[mid] - off[mid].mean(0), full_matrices=False)[2][1]); to = s.palm if f > 1 else unit(s.palm + .6 * s.fwd - .4 * s.side)
            thin -= d * (thin @ d); thin = unit(thin) * np.sign(thin @ to); s.paddir[f] = thin; s.tipdir[f] = d
            sel = own[(along > .6) & (along < .85)]; s.pad[f] = int(sel[np.argmax((s.v[sel] - h) @ thin)]); s.axis[f] = unit(np.cross(d, thin if f == 1 else s.palm))
    def local(s, p):
        """Joint rotations from 17 angles: thumb (spread, base, twist, middle, end), then (splay, knuckle, middle) for each finger. The end joint follows the middle one."""
        t = p[:5]; j = s.j; R = {'f11': rot(s.palm, t[0]) @ rot(s.axis[1], t[1]) @ rot(unit(j['f12'] - j['f11']), t[2]), 'f12': rot(s.axis[1], t[3]), 'f13': rot(s.axis[1], t[4])}
        for f in (2, 3, 4, 5): a = p[5 + (f - 2) * 3:][:3]; R[f'f{f}1'] = rot(s.palm, a[0]) @ rot(s.axis[f], a[1]); R[f'f{f}2'] = rot(s.axis[f], a[2]); R[f'f{f}3'] = rot(s.axis[f], a[2] * .6)
        return R
    def matrices(s, R, root, fore=None):
        """World transform of every bone from rest. fore: rotation of the forearm, as one piece here; None leaves it as at rest."""
        M = {'hand': root}; w = root[:3, 3]
        F = np.eye(4); F[:3, :3] = root[:3, :3] if fore is None else fore; F[:3, 3] = w
        for b in ('cuff', 'mid', 'fore', 'upper'): M[b] = F
        for f in range(1, 6):
            c = root
            for k in (1, 2, 3): b = f'f{f}{k}'; L = np.eye(4); L[:3, :3] = R[b]; L[:3, 3] = s.j[b] - R[b] @ s.j[b]; c = c @ L; M[b] = c
        return M
    def skin(s, M, ids=slice(None)):
        A = (s.W[ids] @ np.array([M[b] for b in s.bones])[:, :3].reshape(len(s.bones), 12)).reshape(-1, 3, 4); return (A[:, :, :3] @ s.v[ids][:, :, None])[:, :, 0] + A[:, :, 3]

def lm(res, p, steps=60, eps=1e-5):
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

# ---- solids, all relative to the record's own origin: the middle of its underside when it lies on the platter. From scene/modules/records.py and turntable.py
def lathe(profile):
    P = np.array(profile, float)
    def d(v):
        """Distance to a turned solid, negative inside."""
        q = np.stack((np.hypot(v[:, 0], v[:, 2]), v[:, 1]), 1); a, b = P, np.roll(P, -1, 0); e = b - a; w = q[:, None] - a
        t = np.clip((w * e).sum(-1) / (e * e).sum(-1), 0, 1); dist = np.linalg.norm(w - t[..., None] * e, axis=-1).min(1)
        up = (a[:, 1] <= q[:, None, 1]) != (b[:, 1] <= q[:, None, 1]); x = a[:, 0] + (q[:, None, 1] - a[:, 1]) / np.where(e[:, 1] == 0, 1e-12, e[:, 1]) * e[:, 0]
        return np.where((up & (q[:, None, 0] < x)).sum(1) % 2 == 1, -dist, dist)
    return d
def capsule(a, b, r):
    a, b = np.array(a, float), np.array(b, float); e = b - a
    return lambda v: np.linalg.norm(v - a - np.clip((v - a) @ e / (e @ e), 0, 1)[:, None] * e, axis=1) - r
R = .1508
record = lathe([(0, 0), (.1495, 0), (.1508, .0008), (.1508, .0013), (.1495, .0020), (.1455, .0017), (0, .0021)])
platter = lathe([(0, -.0263), (.150, -.0263), (.153, -.0233), (.1535, -.0063), (.1525, -.0038), (.147, -.0031), (.1465, -.0005), (.143, -.0001), (0, -.0001)])
deck = lambda v: np.where((np.abs(v[:, 0] - .055) < .225) & (np.abs(v[:, 2]) < .175), v[:, 1] + .0278, 1.)
_arm = [capsule((.215, .0215, -.12), (.215, .015, .10), .0075), capsule((.217, .014, .10), (.214, .012, .165), .0115), capsule((.225, .016, .155), (.232, .018, .160), .003), capsule((.215, -.03, -.085), (.215, -.004, -.085), .038),
        capsule((.215, 0, -.085), (.215, .026, -.085), .015), capsule((.215, .021, -.12), (.215, .021, -.155), .017), capsule((.215, -.03, .073), (.215, .014, .073), .0065)]
tonearm = lambda v: np.min([f(v) for f in _arm], 0)
def fat(v, spare=0.):
    """How far each point is inside the record made 5 cm thick, measured to its rim. A finger straddling the thin plate is never 'deep' in it, so this is what finds it."""
    return np.where((v[:, 1] > -.028) & (v[:, 1] < .022), np.minimum(R + spare - np.hypot(v[:, 0], v[:, 2]), np.minimum(v[:, 1] + .028, .022 - v[:, 1]) * 3), 0).clip(0)
def crossing(v, tri):
    """Furthest that the skin itself cuts through the plate, in from the rim."""
    e = np.concatenate((tri[:, :2], tri[:, 1:], tri[:, ::2])); a, b = v[e[:, 0]], v[e[:, 1]]; y0, y1 = a[:, 1] - .00105, b[:, 1] - .00105; k = y0 * y1 < 0
    if not k.any(): return 0.
    t = (y0[k] / (y0[k] - y1[k]))[:, None]; p = a[k] + t * (b[k] - a[k]); return float(max(0, R - np.hypot(p[:, 0], p[:, 2]).min()))
SOLIDS = {'record': record, 'platter': platter, 'deck': deck, 'tonearm': tonearm}

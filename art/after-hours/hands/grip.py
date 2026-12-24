"""Fits the MakeHuman hand to the rim of a record: joint angles and wrist position that put all five pads on the edge.
Plain numpy, no Blender rig needed, so the same solver can later fit a cue or a knob: only contact() is about records.
Metres, Blender axes. The hand is always solved as a right hand; a left one is solved mirrored in x."""
import numpy as np, math

F = {1: 'thumb', 2: 'index', 3: 'middle', 4: 'ring', 5: 'little'}
unit = lambda v: v / np.linalg.norm(v)

def rot(axis, a):
    x, y, z = axis; c, s = math.cos(a), math.sin(a); C = 1 - c
    return np.array(((c + x*x*C, x*y*C - z*s, x*z*C + y*s), (y*x*C + z*s, c + y*y*C, y*z*C - x*s), (z*x*C - y*s, z*y*C + x*s, c + z*z*C)))

def about(axis, a, p):
    M = np.eye(4); M[:3, :3] = rot(axis, a); M[:3, 3] = p - M[:3, :3] @ p; return M

class Hand:
    """Rest shape, weights and hinge axes taken from the mesh and rig that sources.makehuman() builds."""
    def __init__(s, ob, arm):
        s.v = np.array([v.co for v in ob.data.vertices]); s.n = np.array([v.normal for v in ob.data.vertices])
        s.head = {b.name: np.array(b.head_local) for b in arm.data.bones}; s.tail = {b.name: np.array(b.tail_local) for b in arm.data.bones}
        s.bones = [g.name for g in ob.vertex_groups]; W = np.zeros((len(s.v), len(s.bones)))
        for v in ob.data.vertices:
            for g in v.groups: W[v.index, g.group] = g.weight
        s.W = W / W.sum(1, keepdims=True)
        w, i, l = s.head['wrist.R'], s.head['finger2-1.R'], s.head['finger5-1.R']
        s.fwd = unit((i + l) / 2 - w); s.palm = unit(np.cross(l - w, i - w))
        pads = np.mean([s.tail[f'finger{f}-3.R'] - s.head[f'finger{f}-1.R'] for f in (2, 3, 4, 5)], 0)
        if pads @ s.palm < 0: s.palm = -s.palm              # relaxed fingers already bend towards the palm
        s.side = np.cross(s.palm, s.fwd); s.side *= np.sign(s.side @ (i - l))         # towards the thumb
        s.pad, s.paddir, s.axis = {}, {}, {}
        for f in F:
            b = f'finger{f}-3.R'; h, t = s.head[b], s.tail[b]; d = unit(t - h); own = np.where(s.W[:, s.bones.index(b)] > .6)[0]
            q = s.v[own] - h; along = q @ d / np.linalg.norm(t - h); off = q - np.outer(q @ d, d); mid = (along > .2) & (along < .9)
            thin = unit(np.linalg.svd(off[mid] - off[mid].mean(0), full_matrices=False)[2][1])       # nail to pad is the thin way through a fingertip
            to = s.palm if f > 1 else unit(s.palm + .6 * s.fwd - .4 * s.side)
            thin -= d * (thin @ d); thin = unit(thin) * np.sign(thin @ to); s.paddir[f] = thin
            sel = own[(along > .55) & (along < .85)]; s.pad[f] = sel[np.argmax((s.v[sel] - h) @ thin)]; s.axis[f] = unit(np.cross(d, thin))
        # order of the unknowns: hand rotation vector 3, position 3, wrist bend 2, thumb 5, then splay, knuckle, middle joint for each finger
        s.rest = np.radians([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 10, 15] + [0, 30, 35] * 4); s.rest[3:6] = 0

    def matrices(s, p, base, at):
        """Bone transforms from rest. base is the starting hand rotation, at the starting wrist position."""
        a = np.linalg.norm(p[:3]); R = (rot(p[:3] / a, a) if a > 1e-9 else np.eye(3)) @ base; w = s.head['wrist.R']
        root = np.eye(4); root[:3, :3] = R; root[:3, 3] = at + p[3:6] - R @ w; M = {}
        fore = root @ about(s.side, p[6], w) @ about(s.palm, p[7], w)
        for b in s.bones: M[b] = fore if b.startswith('lowerarm') else root
        h = lambda f, i: s.head[f'finger{f}-{i}.R']; t = p[8:13]
        c = root @ about(s.palm, t[0], h(1, 1)) @ about(s.axis[1], t[1], h(1, 1)) @ about(unit(h(1, 2) - h(1, 1)), t[2], h(1, 1)); M['finger1-1.R'] = c
        c = c @ about(s.axis[1], t[3], h(1, 2)); M['finger1-2.R'] = c; M['finger1-3.R'] = c @ about(s.axis[1], t[4], h(1, 3))
        for f in (2, 3, 4, 5):
            sp, k, m = p[13 + (f - 2) * 3:][:3]
            c = root @ about(s.palm, sp, h(f, 1)) @ about(s.axis[f], k, h(f, 1)); M[f'finger{f}-1.R'] = c
            c = c @ about(s.axis[f], m, h(f, 2)); M[f'finger{f}-2.R'] = c; M[f'finger{f}-3.R'] = c @ about(s.axis[f], m * .6, h(f, 3))
        return M

    def skin(s, M, ids=slice(None)):
        A = (s.W[ids] @ np.array([M[b] for b in s.bones])[:, :3].reshape(len(s.bones), 12)).reshape(-1, 3, 4); return (A[:, :, :3] @ s.v[ids][:, :, None])[:, :, 0] + A[:, :, 3]

def solve(h, centre, R, phi, elbow, base, thick=.0021, spread=(9, 7.5, 0, -7.3, -14), steps=70, inset=(.009, .007), tilt=(-93, 99)):
    """Edge hold: fingertips under the outermost centimetre of the record, thumb on top of its edge.
    phi: rim angle of the middle finger in degrees, spread: rim angle of thumb..little from there, seen from above.
    inset: how far in from the rim the thumb and the fingers touch. tilt: how far each pad faces up from level, in degrees."""
    centre = np.array(centre, float); elbow = np.array(elbow, float); rim, face, tang = {}, {}, {}
    for f, d in zip(F, spread):
        t = math.radians(phi + d); o = np.array((math.cos(t), math.sin(t), 0)); i = 0 if f == 1 else 1; e = math.radians(tilt[i])
        rim[f] = centre + o * (R - inset[i]) + np.array((0, 0, thick if f == 1 else 0)); face[f] = -o * math.cos(e) + np.array((0, 0, math.sin(e))); tang[f] = np.array((-o[1], o[0], 0))
    mid = np.mean([rim[f] for f in (2, 3, 4, 5)], 0); at = mid - base @ (h.v[h.pad[3]] - h.head['wrist.R'])
    lo = np.radians([-25, -30, -55, -25, -38] + [-9, -10, 8] * 4); hi = np.radians([45, 55, 55, 50, 60] + [9, 80, 95] * 4)
    of = lambda *names: h.W[:, [b.startswith(names) for b in h.bones]].sum(1)
    thumb = of('finger1') > .5; under = of('finger2', 'finger3', 'finger4', 'finger5') > .5
    near = np.union1d(np.where(of('lowerarm') < .2)[0][::2], list(h.pad.values()))
    def depth(v):
        """How far each vertex is inside the record. The thumb has to stay above it, the fingers below; the palm may be either."""
        d = v - centre; up = thick - d[:, 2]; down = d[:, 2]
        return np.clip(np.minimum((R - np.hypot(d[:, 0], d[:, 1])) * 4, np.where(thumb, up, np.where(under, down, np.minimum(up, down)))), 0, None)
    def res(p):
        M = h.matrices(p, base, at); v = np.full((len(h.v), 3), 9.); v[near] = h.skin(M, near); r = []
        for f in F:
            q = v[h.pad[f]] - rim[f]; n = face[f]; m = M[f'finger{f}-3.R'][:3, :3]; k = np.cross(n, tang[f])
            r += [q @ n * 900, q @ k * 300, q @ tang[f] * (150 if f > 1 else 40)]; r += list((m @ h.paddir[f] - n) * (.7 if f > 1 else .9))
        r += list(depth(v)[near] * 700)
        r += list((p[8:] - h.rest[8:]) * .9); r += list(p[6:8] * .6); r += list(p[:3] * .05)
        # neighbouring fingers bend by similar amounts
        for i in range(3): r += [(p[14 + 3*i] - p[17 + 3*i]) * 2, (p[15 + 3*i] - p[18 + 3*i]) * 2]
        r += list(np.clip(lo - p[8:], 0, None) * 25) + list(np.clip(p[8:] - hi, 0, None) * 25); r += list(np.clip(np.abs(p[6:8]) - np.radians((50, 25)), 0, None) * 12)
        fore = M['lowerarm02.R'][:3, :3] @ unit(h.head['lowerarm01.R'] - h.head['wrist.R']); wr = at + p[3:6]
        r += list((fore - unit(elbow - wr)) * 5); return np.array(r)
    p = h.rest.copy(); p[:8] = 0; lam = 1e-2; r = res(p); c = r @ r
    for _ in range(steps):
        J = np.empty((len(r), len(p)))
        for i in range(len(p)): q = p.copy(); q[i] += 1e-5; J[:, i] = (res(q) - r) / 1e-5
        A, g = J.T @ J, J.T @ r; old = c
        for _ in range(8):
            q = p - np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-6), g); rq = res(q); cq = rq @ rq
            if cq < c: p, r, c = q, rq, cq; lam *= .4; break
            lam *= 4
        if old - c < 1e-7 * old: break
    M = h.matrices(p, base, at); v = h.skin(M); inside = depth(v)
    fore = M['lowerarm02.R'][:3, :3] @ unit(h.head['lowerarm01.R'] - h.head['wrist.R']); wr = at + p[3:6]
    rep = {'elbow off degrees': round(math.degrees(math.acos(min(1, fore @ unit(elbow - wr))))), 'wrist at': wr.round(3).tolist(), 'cost': round(float(c), 4), 'pad gap mm': {F[f]: round(float(-(v[h.pad[f]] - rim[f]) @ face[f]) * 1000, 2) for f in F}, 'deepest vertex in record mm': round(float(inside.max()) * 1000, 2), 'where': (h.bones[int(h.W[(j := int(inside.argmax()))].argmax())], round(float(np.hypot(*(v[j] - centre)[:2]) - R) * 1000, 1), round(float(v[j][2] - centre[2]) * 1000, 1)), 'vertices over 1 mm deep': int((inside > .001).sum()),
           'degrees': dict(zip(('wrist', 'wrist side', 'th spread', 'th cmc', 'th twist', 'th mp', 'th ip', *(f'{F[f]} {j}' for f in (2, 3, 4, 5) for j in ('splay', 'knuckle', 'middle'))), np.degrees(p[6:]).round(0).astype(int).tolist()))}
    return p, M, v, rep

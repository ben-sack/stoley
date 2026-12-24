"""Grips for the storyboard stills: thumb and pointer finger on two given points of any solid. Stills only, nothing here is tested in motion.
AH_ASSETS/venv/bin/python fit_beats.py <work folder> [still]        Writes <work folder>/beats.json for the harness."""
import sys, os, json
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from body import *
D = sys.argv[1]; A = Arm(D + '/arm.npz'); SP = np.array((-.655, .8463, -1.7)); PRESS = .0004; V = lambda *a: np.array(a, float)
Rx = lambda a: rot((1, 0, 0), a); Ry = lambda a: rot((0, 1, 0), a)
def solid(f, R, p): return lambda v: f((v - p) @ R)                         # a solid given in its own space, placed in the room
box = lambda a, b: (lambda v: (lambda q: np.linalg.norm(np.clip(q, 0, None), axis=1) + np.minimum(q.max(1), 0))(np.maximum(V(*a) - v, v - V(*b))))
SLEEVE = box((-.1575, 0, -.0024), (.1575, .315, .0024))
UP = {'left': 1.3, 'right': 1.3}; ROOM = [box((-1.42, 1.18, -2.0), (.4, 1.215, -1.90)), solid(deck, np.eye(3), SP), box((-1.38, .2, -2), (.38, .72, -1.5))]
def sleeve(centre, pitch): R = Rx(pitch); p = V(*centre) - R @ V(0, .1575, 0); return R, p
def on(R, p, x, y, z): return p + R @ V(x, y, z)

# --- the four moments. eye, look and lens; what the hands hold; where thumb and pointer touch (point, direction out of the surface)
S = {}
def card(R, p): return lambda v: (lambda q: (np.minimum(.1575 - np.abs(q[:, 0]), np.minimum(q[:, 1], .315 - q[:, 1])), q[:, 2], .0024))((v - p) @ R)        # how far in from the edge, height over the middle, half its thickness
def disc(R, p): return lambda v: (lambda q: (.1508 - np.hypot(q[:, 0], q[:, 2]), q[:, 1] - .00105, .00105))((v - p) @ R)
R, p = sleeve((-.5, 1.425, -1.80), -.10); f = R @ V(0, 0, 1); hold = solid(SLEEVE, R, p)
S['pick-sleeve'] = dict(eye=(-.5, 1.62, -1.06), look=(-.5, 1.375, -1.85), fov=42, body=(-.5, 1.34, -1.10), nodes={'sleeve_seeking-pleasure': (p, R)}, hands={
    'right': dict(obj=hold, plate=card(R, p), thumb=(on(R, p, .128, .150, .0024), f), index=(on(R, p, .108, .166, -.0024), -f), fwd=(-.85, .4, -.3), palm=(-.3, .1, 1), relax=[(0, 24, 26), (0, 30, 28), (-2, 34, 30)]),
    'left': dict(obj=hold, plate=card(R, p), thumb=(on(R, p, -.130, .105, .0024), f), index=(on(R, p, -.110, .124, -.0024), -f), fwd=(.85, .4, -.3), palm=(.3, .1, 1), relax=[(0, 18, 22), (0, 24, 24), (-3, 26, 26)])}, solids=[hold, *ROOM])
R, p = sleeve((-.60, 1.235, -1.555), -.62); f = R @ V(0, 0, 1); hold = solid(SLEEVE, R, p); c = V(-.60, 1.235, -1.555) + V(.215, 0, 0); Q = Rx(math.pi / 2 - .62); rec = solid(record, Q, c + Q @ V(0, -.00105, 0)); base = c + Q @ V(0, -.00105, 0); top = Q @ V(0, 1, 0)
rim = lambda a, r, y: base + Q @ V(r * math.cos(a), y, -r * math.sin(a))
S['slide-record'] = dict(eye=(-.52, 1.6, -1.12), look=(-.47, 1.215, -1.58), fov=44, body=(-.52, 1.33, -1.12), nodes={'sleeve_seeking-pleasure': (p, R), 'record_seeking-pleasure': (base, Q)}, hands={
    'left': dict(obj=hold, plate=card(R, p), thumb=(on(R, p, -.136, .10, .0024), f), index=(on(R, p, -.120, .118, -.0024), -f), fwd=(.75, .5, -.45), palm=(.2, .3, 1), relax=[(0, 18, 22), (0, 24, 24), (-3, 26, 26)]),
    'right': dict(obj=rec, plate=disc(Q, base), thumb=(rim(-.12, .1425, .0018), top), index=(rim(.02, .138, 0), -top), fwd=(-.88, .2, -.35), palm=(-.3, .45, 1), relax=[(0, 30, 34), (0, 36, 38), (-2, 40, 38)])}, solids=[hold, rec, *ROOM])
ya, xa = -.47, -.035; Rt = Ry(ya) @ Rx(xa); piv = V(-.44, .8675, -1.785); hs = Ry(math.radians(-6)); wire = lambda x, y, z: piv + Rt @ (V(.002, -.007, .198) + hs @ V(x, z, -y))       # Blender's x, y, z of the finger lift
a, b, e = wire(.009, -.042, .001), wire(.016, -.044, .0015), wire(.022, -.046, .005); lift = lambda v: np.minimum(capsule(a, b, .0011)(v), capsule(b, e, .0011)(v)); m = b * .35 + e * .65; along = unit(e - a); n = unit(V(0, .75, .6) - along * (V(0, .75, .6) @ along))
shell = solid(box((-.0095, -.010, -.004), (.0095, .003, .05)), Rt @ hs, piv + Rt @ V(.002, -.007, .198)); tube_ = capsule(piv, piv + Rt @ V(.01, -.004, .19), .009); laid = solid(record, np.eye(3), SP)
S['move-tonearm'] = dict(eye=(-.60, 1.56, -1.24), look=(-.535, .865, -1.615), fov=30, body=(-.60, 1.3, -1.2), nodes={'tt_tonearm': ('angles', [xa, ya]), 'record_test-loop-a': (SP, np.eye(3))}, hands={
    'right': dict(obj=lift, thumb=(m + n * .0011, n), index=(m - n * .0011, -n), fwd=(-.55, -.35, -.7), palm=(-.65, -.45, .2), relax=[(0, 40, 44), (0, 48, 50), (-2, 52, 48)])}, solids=[lift, shell, tube_, laid, *ROOM])

lo = np.radians([-25, -30, -50, -20, -25] + [-12, -20, -8] * 4); hi = np.radians([48, 55, 50, 50, 65] + [12, 85, 95] * 4); UPPER = .3; HINT = V(.72, -.6, .3)
def elbow_of(w, Sh):
    d = w - Sh; L = np.linalg.norm(d); most = (UPPER + A.L) * .985
    if L > most: Sh = Sh + d * (1 - most / L); L = most
    d = unit(d); x = (UPPER ** 2 - A.L ** 2 + L * L) / (2 * L); o = unit(HINT - d * (HINT @ d)); return Sh + d * x + o * math.sqrt(max(0, UPPER ** 2 - x * x))
def solve(st, side):
    k = st['hands'][side]; s = V(1 if side == 'right' else -1, 1, 1); far = lambda f: (lambda v: f(v * s)); obj, solids = far(k['obj']), [far(f) for f in st['solids']]      # a left hand is solved mirrored
    T = {1: (k['thumb'][0] * s, unit(k['thumb'][1] * s)), 2: (k['index'][0] * s, unit(k['index'][1] * s))}; Sh = V(*st['body']) * s + V(.205, 0, 0)
    ids = np.union1d(np.where(~np.isin(A.main, [A.bones.index(b) for b in ('upper', 'fore', 'mid')]))[0][::3], [A.pad[1], A.pad[2]]); nm = np.array(A.bones)[A.main[ids]]; tips = {f: np.where(nm == f'f{f}3')[0] for f in (1, 2)}; pi = {f: int(np.where(ids == A.pad[f])[0][0]) for f in (1, 2)}
    thumbs = np.char.startswith(nm, 'f1'); web = np.where(np.isin(nm, ['hand', 'f11', 'f21', 'cuff']), .012, 0.)       # the edge may sit in the fork between thumb and finger
    plate = far(k['plate']) if 'plate' in k else None
    prior = np.radians([18, 14, -8, 10, 18, 0, 34, 26] + [x for r in k['relax'] for x in r]); F0, P0 = unit(V(*k['fwd']) * s), V(*k['palm']) * s; P0 = unit(P0 - F0 * (P0 @ F0)); best = None
    def root(p, base): M = np.eye(4); M[:3, :3] = rotvec(p[:3]) @ base; M[:3, 3] = p[3:6]; return M
    def bend(p, base): e = unit(p[3:6] - elbow_of(p[3:6], Sh)); f = (rotvec(p[:3]) @ base).T @ e; return math.atan2(-(f @ A.palm), f @ A.fwd), math.asin(np.clip(f @ A.side, -1, 1))
    def res(p, base):
        r0 = root(p, base); e = unit(elbow_of(p[3:6], Sh) - p[3:6]); q = r0[:3, :3] @ A.el; ax = np.cross(q, e); n = np.linalg.norm(ax); fore = (rot(ax / n, math.atan2(n, q @ e)) if n > 1e-9 else np.eye(3)) @ r0[:3, :3]
        M = A.matrices(A.local(p[6:]), r0, fore); v = A.skin(M, ids); r = []
        for f in (1, 2):
            c, n = T[f]; q = v[pi[f]] - c; r += [(obj(v[tips[f]]).min() + PRESS) * 2500]; r += list((q - n * (q @ n)) * 320) + [q @ n * 250]; r += list((M[f'f{f}3'][:3, :3] @ A.paddir[f] + n) * 1.0)
        if plate:                  # a thin sheet: the thumb belongs in front of it and all the rest behind, or beside it
            inn, z, h = plate(v); inn = inn - web; wrong = np.where(thumbs, h - z, z + h) - PRESS * 1.5; r += list(np.clip(np.minimum(inn, wrong), 0, .03) * 400)
        for g in solids: r += list(np.clip(-g(v) - PRESS * 1.5, 0, None) * 500)
        r += list((p[6:] - prior) * np.r_[[.5] * 5, .9, .9, .9, [1.2, .9, .9] * 3]) + list(np.clip(lo - p[6:], 0, None) * 25) + list(np.clip(p[6:] - hi, 0, None) * 25)
        a, b = bend(p, base); r += [a * .7, b * 1.0, max(0, abs(a) - .8) * 12, max(0, abs(b) - .32) * 14]; return np.array(r)
    for roll in (-1.1, -.5, 0, .5, 1.1):
        for tip in (-.4, .3):
            base = rot(F0, roll) @ np.stack((F0, P0, np.cross(F0, P0)), 1) @ np.stack((A.fwd, A.palm, np.cross(A.fwd, A.palm)), 1).T; base = rot(np.cross(F0, P0), tip) @ base
            p0 = np.r_[0, 0, 0, (T[1][0] + T[2][0]) / 2 - base @ A.fwd * .15 - P0 * .03, prior]; p, c = lm(lambda p: res(p, base), p0, 45)
            if best is None or c < best[0]: best = (c, p, base)
    c, p, base = best; p, c = lm(lambda p: res(p, base), p, 60); best = (c, p, base)
    c, p, base = best; M = A.matrices(A.local(p[6:]), root(p, base)); v = A.skin(M); hand = A.main >= A.bones.index('hand')
    print(side, 'cost', round(float(c), 2), 'wrist', [round(math.degrees(x)) for x in bend(p, base)], 'gap mm', [round(float(obj(v[A.main == A.bones.index(f'f{f}3')]).min()) * 1000, 2) for f in (1, 2)], 'through the sheet mm', [round(float(np.clip(np.minimum(i, np.where(np.char.startswith(np.array(A.bones)[A.main], 'f1'), h - z, z + h)), 0, None).max()) * 1000, 1) for i, z, h in ([plate(v)] if plate else [])], 'deepest mm', [round(float(g(v[hand]).min()) * 1000, 1) for g in solids], flush=True)
    return {'p': p[3:6].round(6).tolist(), 'q': quat(M['hand'][:3, :3]), 'fingers': {b: quat(R) for b, R in A.local(p[6:]).items()}}
if __name__ == '__main__':
    f = D + '/beats.json'; out = json.load(open(f)) if os.path.exists(f) else {}
    for name, st in S.items():
        if len(sys.argv) > 2 and name not in sys.argv[2:]: continue
        print('==', name); hands = {h: solve(st, h) for h in st['hands']}
        nodes = {n: {'angles': r} if isinstance(q, str) else {'p': q.round(6).tolist(), 'q': quat(r)} for n, (q, r) in st['nodes'].items()}
        out = json.load(open(f)) if os.path.exists(f) else {}
        out[name] = {'eye': st['eye'], 'look': st['look'], 'fov': st['fov'], 'body': st['body'], 'nodes': nodes, 'hands': hands}
        json.dump(out, open(f, 'w'), indent=1)

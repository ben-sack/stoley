"""Thumb and pointer finger on two given points of an object, for the steps after the first: the tonearm's finger lift and the sides of a sleeve.
Joint ranges are those of a relaxed hand from the start, as in fit_hold.py. AH_ASSETS/venv/bin/python fit_grip.py <work folder> <grip> [left|right] [polish]
Writes the grip into <work folder>/grips.json: wrist in the object's own space, and the joint angles."""
import sys, os, json
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from body import *
D, NAME = sys.argv[1:3]; A = Arm(D + '/arm.npz'); SP = np.array((-.655, .8463, -1.7)); PRESS = .0003; V = lambda *a: np.array(a, float); rad = math.radians
Rx, Ry = (lambda a: rot((1, 0, 0), a)), (lambda a: rot((0, 1, 0), a))
at = lambda f, R, p: (lambda v: f((v - p) @ R))
box = lambda a, b: (lambda v: (lambda q: np.linalg.norm(np.clip(q, 0, None), axis=1) + np.minimum(q.max(1), 0))(np.maximum(V(*a) - v, v - V(*b))))
laid, table = at(record, np.eye(3), SP), at(deck, np.eye(3), SP)

def tonearm_grip():
    PIV = V(-.44, .8675, -1.785); hs = Ry(rad(-6)); MID = -.36; UP = -.05
    def arm(y, x): R = Ry(y) @ Rx(x); w = lambda *q: PIV + R @ (V(.002, -.007, .198) + hs @ V(q[0], q[2], -q[1])); return R, w           # the lift in Blender's x, y, z
    def solids(y, x):
        R, w = arm(y, x); a, b, e = w(.009, -.042, .001), w(.016, -.044, .0015), w(.022, -.046, .005); wire = lambda v: np.minimum(capsule(a, b, .0011)(v), capsule(b, e, .0011)(v)); shell = at(box((-.0095, -.010, -.004), (.0095, .003, .05)), R @ hs, PIV + R @ V(.002, -.007, .198)); return wire, shell, b * .3 + e * .7, unit(e - a)
    wire, shell, m, along = solids(MID, UP); n = V(0, .72, .69); n = unit(n - along * (n @ along)); R0, _ = arm(MID, UP); moves = []
    for y, x in ((0, 0), (0, UP), (-.572, UP), (-.572, 0), (-.948, 0)):             # the hand turns half as far as the arm, round the point it holds
        c = solids(y, x)[2]; T = Ry((y - MID) * .5); moves.append((lambda v, c=c, T=T: (v - m) @ T.T + c, [table] + ([laid] if y else []) + [solids(y, x)[1]]))
    return dict(obj=wire, touch={1: (m + n * .0011, n), 2: (m - n * .0011, -n)}, node=(R0, PIV), solids=[shell], moves=moves, body=V(-.645, 1.3, -1.2), eye=V(-.645, 1.6, -1.25), starts=[((-.55, -.35, -.7), (-.65, -.45, .2)), ((-.7, -.5, -.4), (-.4, -.7, .3)), ((-.35, -.5, -.75), (-.7, -.3, .1))],
                curl=((0, 38, 42), (0, 45, 48), (-2, 50, 46)), bent=(38, 34), view=.35, extra=dict(point=(R0.T @ (m - PIV)).tolist(), mid=MID, share=.5))
DEPTH = float(os.environ.get('DEPTH', '.134'))
def sleeve_grip():
    p = V(-.5, 1.212, -1.937); R = Rx(rad(-8)); f = R @ V(0, 0, 1); H = .0024; on = lambda x, y, z: p + R @ V(x, y, z); own = at(box((-.1575, 0, -H), (.1575, .315, H)), R, p); s = 1 if SIDE == 'right' else -1; y = .128 if s == 1 else .112
    def rules(v, thumb, finger):
        q = (v - p) @ R; x = q[:, 0] * s; inn = np.minimum(.1575 - x, np.minimum(q[:, 1], .315 - q[:, 1])); next_ = np.minimum(x - .1875, H + .002 - q[:, 2]); other = ~thumb & ~finger
        return np.r_[np.where(thumb, np.minimum(inn, H - q[:, 2]), 0), np.where(finger, np.minimum(inn, q[:, 2] + H), 0), np.where(other, np.minimum(inn - .002, H - q[:, 2]), 0), np.where(finger, next_, np.minimum(x - .1875, H - q[:, 2]))].clip(0, .03)          # thumb and palm in front, fingers round the edge behind, nothing through the next sleeve
    wall = lambda v: v[:, 2] + 2.0; ledge = box((-1.42, 1.18, -2.0), (.4, 1.212, -1.914))
    # 'edge': fingertips on the side of the card, thumb in front; the way to take it from the row, where there is no room behind
    edge = 'edge' in sys.argv; second = (on(s * .1575, y + .028, 0), V(s, 0, 0)) if edge else (on(s * DEPTH, y + .030, -H), -f)
    return dict(obj=own, touch={1: (on(s * .132, y, H), f), 2: second}, node=(R, p), solids=[own, wall, ledge], moves=[], rules=rules, body=V(-.5, 1.34, -1.22), eye=V(-.5, 1.6, -1.2), starts=[((-.34 * s, .50, -.80), (-.9 * s, 0, .3)), ((-.34 * s, .50, -.80), (-.7 * s, .1, .6)), ((-.05 * s, .35, -.93), (-1. * s, 0, .05)), ((-.05 * s, .6, -.8), (-1. * s, .05, .05)), ((-.2 * s, .2, -.95), (-.95 * s, 0, .2)), ((-.2 * s, .5, -.85), (-.95 * s, .1, .2))],
                curl=((0, 26, 24), (0, 30, 26), (-2, 34, 26)) if edge else ((0, 24, 72), (0, 26, 74), (-2, 30, 70)), bent=(24, 22) if edge else (20, 72), view=.35, extra={})
SIDE = 'right' if NAME == 'tonearm' or 'right' in sys.argv else 'left'; G = {'tonearm': tonearm_grip, 'sleeve': sleeve_grip}[NAME](); s = V(1 if SIDE == 'right' else -1, 1, 1); POLISH = 'polish' in sys.argv
far = lambda f: (lambda v: f(v * s)); obj = far(G['obj']); SH = G['body'] * s + V(.205, 0, 0); EYE = G['eye'] * s; T = {f: (c * s, unit(n * s)) for f, (c, n) in G['touch'].items()}; HINT = V(.72, -.6, .3); UPPER = .3
lo = np.radians([-20, -20, -24, -3, -3] + [-10, 2, 4] + [-8, 8, 10] * 3); hi = np.radians([42, 26, 24, 34, 40] + [10, 80, 95] + [8, 80, 95] * 3); prior = np.radians([14, 5, 0, 10, 14, 0, *G['bent']] + [x for c in G['curl'] for x in c]); weight = np.r_[[.5, .7, .9, .8, .9], 1., .9, .9, [1.5, 1.1, 1.1] * 3]
ids = np.where(~np.isin(A.main, [A.bones.index(b) for b in ('upper', 'fore', 'mid')]))[0][::1 if POLISH else 3]; ids = np.union1d(ids, [A.pad[1], A.pad[2]]); nm = np.array(A.bones)[A.main[ids]]; pi = {f: int(np.where(ids == A.pad[f])[0][0]) for f in (1, 2)}; tips = {f: np.where(nm == f'f{f}3')[0] for f in (1, 2)}
thumb = np.char.startswith(nm, 'f1'); finger = np.array([k[0] == 'f' and k[1] in '2345' and k != 'fore' and k[1:] != 'ore' for k in nm])
def elbow(w):
    d = w - SH; L = np.linalg.norm(d); S, most = SH, (UPPER + A.L) * .985
    if L > most: S = SH + d * (1 - most / L); L = most
    d = unit(d); x = (UPPER ** 2 - A.L ** 2 + L * L) / (2 * L); o = unit(HINT - d * (HINT @ d)); return S + d * x + o * math.sqrt(max(0, UPPER ** 2 - x * x))
FORE = unit(V(.34, -.50, .80)) if NAME == 'sleeve' else None
def place(p, base):
    M = np.eye(4); M[:3, :3] = rotvec(p[:3]) @ base; M[:3, 3] = p[3:6]; e = FORE if FORE is not None else unit(elbow(p[3:6]) - p[3:6]); q = M[:3, :3] @ A.el; ax = np.cross(q, e); n = np.linalg.norm(ax); return M, (rot(ax / n, math.atan2(n, q @ e)) if n > 1e-9 else np.eye(3)) @ M[:3, :3], e
def wrist(M, e): f = M[:3, :3].T @ -e; return math.atan2(-(f @ A.palm), f @ A.fwd), math.asin(np.clip(f @ A.side, -1, 1))
def res(p, base, fast=False):
    M0, fore, e = place(p, base); M = A.matrices(A.local(p[6:]), M0, fore); v = A.skin(M, ids); r = []
    for f in (1, 2): c, n = T[f]; q = v[pi[f]] - c; m = M[f'f{f}3'][:3, :3]; r += [(obj(v[tips[f]]).min() + PRESS) * (6000 if POLISH else 2000), q @ n * 250]; r += list((q - n * (q @ n)) * 200) + list((m @ A.paddir[f] + n) * 1.0)
    m = M['f13'][:3, :3]; r += [max(0, G['view'] - float(-(m @ A.paddir[1]) @ unit(EYE - v[pi[1]]))) * 3]
    if not fast:
        for g in G['solids']: r += list(np.clip(-far(g)(v) - PRESS * 1.5, 0, None) * (1200 if POLISH else 500))
        for go, gs in G['moves']:
            u = go(v * s)
            for g in gs: r += list(np.clip(.003 - g(u), 0, None) * (2500 if POLISH else 500))
        if 'rules' in G: r += list(G['rules'](v * s, thumb, finger) * (1200 if POLISH else 400))
    r += list((p[6:] - prior) * weight) + list(np.clip(lo - p[6:], 0, None) * 30) + list(np.clip(p[6:] - hi, 0, None) * 30); a, b = wrist(M0, e); k = (5, 5, .28, .16) if FORE is not None else (.6, .9, .8, .36); r += [a * k[0], b * k[1], max(0, abs(a) - k[2]) * 14, max(0, abs(b) - k[3]) * 14]; return np.array(r)
f = D + '/grips.json'; key = NAME if NAME == 'tonearm' else f'{NAME}-{SIDE}' + ('-edge' if 'edge' in sys.argv else ''); saved = json.load(open(f)) if os.path.exists(f) else {}
if POLISH: q = saved[key]['solve']; p, base = np.array(q['p']), np.array(q['base']); p, c = lm(lambda p: res(p, base), p, 70)
else:
    first = []
    for F0, P0 in G['starts']:
        for roll in (-.5, 0, .5):
            for tip in (-.3, .15):
                F, Q = unit(V(*F0) * s), V(*P0) * s; Q = unit(Q - F * (Q @ F)); b = rot(F, roll) @ np.stack((F, Q, np.cross(F, Q)), 1) @ np.stack((A.fwd, A.palm, np.cross(A.fwd, A.palm)), 1).T; b = rot(np.cross(F, Q), tip) @ b
                p, c = lm(lambda p: res(p, b, True), np.r_[0, 0, 0, (T[1][0] + T[2][0]) / 2 - b @ A.fwd * .14 - Q * .03, prior], 25); first.append((c + .15 * min(400, float((res(p, b) ** 2).sum())), len(first), p, b))
    first.sort(key=lambda x: x[:2]); best = None
    for _, _, p, b in first[:7]:
        p, c = lm(lambda p: res(p, b), p, 45); print('  ', round(float(c), 1), flush=True)
        if best is None or c < best[0]: best = (c, p, b)
    c, p, base = best; p, c = lm(lambda p: res(p, base), p, 40)
M0, fore, e = place(p, base); v = A.skin(A.matrices(A.local(p[6:]), M0, fore)); hand = A.main >= A.bones.index('cuff'); full = np.array(A.bones)[A.main]; d = np.degrees
rep = {'cost': round(float(c), 1), 'wrist': [round(float(d(x))) for x in wrist(M0, e)], 'thumb': d(p[6:11]).round().tolist(), 'pointer': d(p[11:14]).round().tolist(), 'others': d(p[14:]).round().tolist(), 'gap mm': [round(float(obj(v[full == f'f{k}3']).min()) * 1000, 2) for k in (1, 2)], 'deepest mm': [round(float(far(g)(v[hand]).min()) * 1000, 1) for g in G['solids']], 'moved, mm': [[round(float(g(go(v[hand] * s)).min()) * 1000, 1) for g in gs] for go, gs in G['moves']]}
if 'rules' in G: rep['through the sheets mm'] = round(float(G['rules'](v[hand] * s, np.char.startswith(full[hand], 'f1'), np.array([k[0] == 'f' and k[1] in '2345' for k in full[hand]])).max()) * 1000, 1)
print(key, rep); R, o = G['node']; sm = np.diag(s); Rm, om = sm @ R @ sm, o * s; saved = json.load(open(f)) if os.path.exists(f) else {}
saved[key] = {'position': (Rm.T @ (M0[:3, 3] - om)).round(6).tolist(), 'rotation': quat(Rm.T @ M0[:3, :3]), 'angles': p[6:].round(6).tolist(), 'extra': G['extra'], 'solve': {'p': p.round(6).tolist(), 'base': base.round(6).tolist()}}; json.dump(saved, open(f, 'w'), indent=1); np.savez(f'{D}/grip_{key}.npz', v=v * s)

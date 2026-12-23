"""The two-handed hold, second version. A real hand seen from above is the measure: thumb nearly straight with its nail towards the eyes, an open web,
the pointer finger bent, the other three in one even curl with clear air to the thumb. The rim contact is as before.
AH_ASSETS/venv/bin/python fit_hold.py <work folder> left|right [starts|seed|keep|polish|from <npz> [turns in degrees]]
        Writes fit_<hand>.npz as fit_grips.py did."""
import sys, os, math, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from body import *
D, side = sys.argv[1:3]; mode = sys.argv[3] if len(sys.argv) > 3 else 'starts'; A = Arm(D + '/arm.npz'); PRESS = .0003; rad = math.radians
K = {'right': dict(index=-3, thumb=-41, curl=((0, 42, 46), (-1, 47, 48), (-3, 51, 46)), bent=(33, 30), arm=True),
     'left': dict(index=9, thumb=-29, curl=((0, 36, 42), (0, 42, 45), (-4, 46, 43)), bent=(29, 26), arm=False)}[side]
s = 1 if side == 'right' else -1; C = np.array((-.655, .8463, -1.7)); EYE = (np.array((-.645, 1.6, -1.25)) - C) * (s, 1, 1); SH = (np.array((-.645 + s * .205, 1.3, -1.2)) - C) * (s, 1, 1); HINT = np.array((.72, -.6, .3)); UPPER = .3
# what the joints of a relaxed hand can do, in degrees: thumb (spread, base, twist, middle, end), then (splay, knuckle, middle) for each finger
lo = np.radians([-20, -20, -22, -4, -4] + [-10, 5, 8] + [-8, 10, 12] * 3); hi = np.radians([40, 24, 22, 32, 34] + [10, 75, 75] + [8, 75, 80] * 3)
prior = np.radians([14, 4, 0, 8, 12, 0, *K['bent']] + [x for c in K['curl'] for x in c]); weight = np.r_[[.5, .7, .9, .8, .9], 1., 1.1, 1.1, [1.5, 1.2, 1.2] * 3]
TILT = {1: rad(34), 2: rad(18)}                 # the thumb presses in and a little down on the edge, inside what friction holds; the pointer finger straight in
out = {f: np.array((math.cos(rad(a)), 0, -math.sin(rad(a)))) for f, a in ((1, K['thumb']), (2, K['index']))}; normal = {f: out[f] * math.cos(TILT[f]) + np.array((0, math.sin(TILT[f]), 0)) for f in out}
spot = {f: out[f] * (R - .0004) + np.array((0, .0011 + .0008 * (f == 1), 0)) for f in out}
ids = np.where(~np.isin(A.main, [A.bones.index(b) for b in ('upper', 'fore', 'mid')]))[0][::1 if mode == 'polish' else 3]; ids = np.union1d(ids, [A.pad[1], A.pad[2]]); nm = np.array(A.bones)[A.main[ids]]
at = {f: int(np.where(ids == A.pad[f])[0][0]) for f in (1, 2)}; tips = {f: np.where(nm == f'f{f}3')[0] for f in (1, 2)}; loose = np.where(np.isin(nm, [f'f{i}{j}' for i in (3, 4, 5) for j in (1, 2, 3)]))[0]; rest = np.where(np.isin(nm, ['f11', 'f12', 'f21', 'f22', 'hand', 'cuff']))[0]
def elbow(w):
    d = w - SH; L = np.linalg.norm(d); S, most = SH, (UPPER + A.L) * .985
    if L > most: S = SH + d * (1 - most / L); L = most
    d = unit(d); x = (UPPER ** 2 - A.L ** 2 + L * L) / (2 * L); o = unit(HINT - d * (HINT @ d)); return S + d * x + o * math.sqrt(max(0, UPPER ** 2 - x * x))
def place(p, base):
    M = np.eye(4); M[:3, :3] = rotvec(p[:3]) @ base; M[:3, 3] = p[3:6]; e = unit(elbow(p[3:6]) - p[3:6]); q = M[:3, :3] @ A.el; ax = np.cross(q, e); n = np.linalg.norm(ax)
    return M, (rot(ax / n, math.atan2(n, q @ e)) if n > 1e-9 else np.eye(3)) @ M[:3, :3], e
def wrist(M, e): f = M[:3, :3].T @ -e; return math.atan2(-(f @ A.palm), f @ A.fwd), math.asin(np.clip(f @ A.side, -1, 1))
def seg(a, b, c, d):
    """nearest distance of two bones, sampled"""
    t = np.linspace(0, 1, 6)[:, None]; p, q = a + t * (b - a), c + t * (d - c); return np.sqrt(((p[:, None] - q[None]) ** 2).sum(-1).min())
def joint(M, k): b = k if k in A.bones else k[:2] + '3'; return (M[b] @ np.append(A.j[k], 1))[:3]
def looks(M):
    """thumb and pointer as the eyes have them: how much of the nail side, and how much of the true length"""
    r = {}
    for f in (1, 2): m = M[f'f{f}3'][:3, :3]; p = joint(M, f'f{f}3'); e = unit(EYE - p); a, b = joint(M, f'f{f}2'), joint(M, f'f{f}t'); r[f] = (float(-(m @ A.paddir[f]) @ e), float(np.linalg.norm(np.cross(unit(b - a), e))))
    return r
FAST = np.union1d(np.concatenate([tips[1], tips[2]]), [at[1], at[2]]); fat_ = {f: (int(np.where(FAST == at[f])[0][0]), np.where(np.isin(FAST, tips[f]))[0]) for f in (1, 2)}
def res(p, base, fast=False):
    M0, fore, e = place(p, base); M = A.matrices(A.local(p[6:]), M0, fore); v = A.skin(M, ids[FAST] if fast else ids); r = []
    for f in (1, 2):
        a_, t_ = fat_[f] if fast else (at[f], tips[f]); q = v[a_] - spot[f]; t = np.cross(out[f], (0, 1, 0)); m = M[f'f{f}3'][:3, :3]
        near = record(v[t_]).min(); r += [(near + PRESS) * (7000 if mode == 'polish' else 1500), q @ normal[f] * 350, q @ np.cross(normal[f], t) * 350, q @ t * 45]; r += list((m @ A.paddir[f] + normal[f]) * 1.1)
        u = v[t_]; r += list(np.clip(np.minimum(R - PRESS * 2 - np.hypot(u[:, 0], u[:, 2]), .0021 - PRESS - u[:, 1]), 0, None) * (u[:, 1] > -.03) * (1600 if mode == 'polish' else 500))
    u = v[fat_[1][1] if fast else tips[1]]; r += [max(0, (R - np.hypot(u[:, 0], u[:, 2])).max() - .010) * 250]                # the thumb may lean over the edge by a centimetre, not lie on the record
    if not fast: r += list(fat(v[loose], .005) * 500) + list(fat(v[rest]) * 500) + list(np.clip(.0012 - platter(v), 0, None) * 600) + list(np.clip(.003 - deck(v), 0, None) * 500)
    if K['arm'] and not fast: r += [x for h in (0, .012, .024, .036) for x in np.clip(.0055 - tonearm(v - (0, h, 0)), 0, None) * 700]      # as a wall: the hand comes down and goes up beside it
    see = looks(M); r += [max(0, .64 - see[1][0]) * 7, max(0, .84 - see[1][1]) * 8, max(0, .1 - see[2][0]) * 1.5, max(0, .8 - see[2][1]) * 2]
    J = {k: joint(M, k) for k in [f'f{i}{j}' for i in range(1, 6) for j in (1, 2, 3)] + [f'f{i}t' for i in range(1, 6)]}; bones = lambda f, js='123t': [(J[f'f{f}{a}'], J[f'f{f}{b}']) for a, b in zip(js, js[1:])]
    for f in (2, 3, 4, 5): r += [max(0, (.030 if f > 2 else .026) - min(seg(*a, *b) for a in bones(1, '23t') for b in bones(f, '23t'))) * 160]
    for f in (2, 3, 4): r += [max(0, .0178 - min(seg(*a, *b) for a in bones(f, '23t') for b in bones(f + 1, '23t'))) * 140]
    r += list((p[6:] - prior) * weight) + list(np.clip(lo - p[6:], 0, None) * 30) + list(np.clip(p[6:] - hi, 0, None) * 30); a, b = wrist(M0, e); r += [a * .5, b * .8, max(0, abs(a) - .66) * 12, max(0, abs(b) - .36) * 12]; return np.array(r)
def report(p, base, c):
    M0, fore, e = place(p, base); M = A.matrices(A.local(p[6:]), M0, fore); v = A.skin(M); see = looks(M); d = np.degrees
    J = lambda f: [(joint(M, f'f{f}{a}'), joint(M, f'f{f}{b}')) for a, b in ('23', '3t')]
    return M, v, fore, {'cost': round(float(c), 2), 'wrist': [round(float(d(x))) for x in wrist(M0, e)], 'thumb (spread, base, twist, middle, end)': d(p[6:11]).round().tolist(), 'pointer': d(p[11:14]).round().tolist(), 'others': d(p[14:]).round().reshape(3, 3).tolist(), 'nail to the eyes (1 is square on), length seen': {n: [round(x, 2) for x in see[f]] for f, n in ((1, 'thumb'), (2, 'pointer'))},
        'gap mm': [round(float(record(v[A.main == A.bones.index(b)]).min()) * 1000, 2) for b in ('f13', 'f23')], 'air thumb to others, bones, mm': [round(min(seg(*a, *b) for a in J(1) for b in J(f)) * 1000) for f in (2, 3, 4, 5)], 'through plate mm': round(crossing(v, A.tri) * 1000, 1), 'deepest mm': {n: round(float(g(v).min()) * 1000, 1) for n, g in SOLIDS.items() if n != 'tonearm' or K['arm']}}
SEEDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hold.json')
if __name__ == '__main__':
    import json
    if mode == 'seed': q = json.load(open(SEEDS))[side]; np.savez(f'{D}/hold_{side}.npz', p=np.array(q['p']), base=np.array(q['base'])); sys.exit()          # the chosen answer
    if mode == 'keep': q = json.load(open(SEEDS)) if os.path.exists(SEEDS) else {}; z = np.load(f'{D}/hold_{side}.npz'); q[side] = {k: z[k].round(6).tolist() for k in ('p', 'base')}; json.dump(q, open(SEEDS, 'w'), indent=1); sys.exit()
    best = None; f0 = f'{D}/hold_{side}.npz'
    if mode == 'polish': z = np.load(f0); starts = [(z['p'], z['base'])]
    elif mode == 'from':                              # from another answer, first turned round the record's axis a little, then left to settle
        z = np.load(sys.argv[4]); starts = []
        for turn in (map(float, sys.argv[5].split(',')) if len(sys.argv) > 5 else (0,)):
            T = rot((0, 1, 0), -rad(turn)); b = T @ rotvec(z['p'][:3]) @ z['base']; q = z['p'].copy(); q[:3] = 0; q[3:6] = T @ z['p'][3:6]; starts.append((q, b))
    else:
        first = []; mid = (spot[1] + spot[2]) / 2
        for down in (.2, .6, 1.2, 2.5):                # how much the palm looks down
            for ahead in (.1, .6, 1.3):                # how much the fingers point away from the viewer
                for dip in (.15, .7):                  # and how steeply they point down
                    F = unit((-.75, -dip, -ahead)); P0 = np.array((-.75, -down, .15)); P0 = unit(P0 - F * (P0 @ F)); base = np.stack((F, P0, np.cross(F, P0)), 1) @ np.stack((A.fwd, A.palm, np.cross(A.fwd, A.palm)), 1).T
                    p, c = lm(lambda p: res(p, base, True), np.r_[0, 0, 0, mid - F * .13 - P0 * .035, prior], 50); q = np.r_[p]; c2 = float((res(q, base) ** 2).sum()); first.append((c + .05 * min(c2, 400), len(first), p, base, c, c2))
        first.sort(key=lambda x: x[:2]); print('fast', [(round(x[4], 1), round(x[5], 1)) for x in first[:8]], flush=True); starts = [(x[2], x[3]) for x in first[:4]]
    for p0, base in starts:
        p, c = lm(lambda p: res(p, base), p0, 90 if mode == 'polish' else 45)
        if mode != 'polish': print('  ', round(float(c), 2), flush=True)
        if best is None or c < best[0]: best = (c, p, base)
    c, p, base = best
    if mode != 'polish': p, c = lm(lambda p: res(p, base), p, 60)
    M, v, fore, rep = report(p, base, c); print(side, rep); np.savez(f0, p=p, base=base, root=M['hand'], fore=fore, v=v)

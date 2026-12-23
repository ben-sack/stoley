"""How each hand holds the record by its rim alone: the pads of thumb and pointer finger press on the edge from both sides, nothing is under it.
Solved where it is hardest, with the record lying on the platter.
AH_ASSETS/venv/bin/python fit_grips.py <work folder> [left|right] [again|polish]
again: start only from the earlier answers. seeds: put the chosen answers from grips.json there. keep: write them. polish: only improve the earlier answers, with the contact measured on the whole fingertip"""
import sys, os, json, math, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from body import *
D = sys.argv[1]; A = Arm(D + '/arm.npz'); POLISH = 'polish' in sys.argv
PRESS = .0003                   # skin gives way by this much
# Angles round the record in degrees, 0 at the outside, positive away from the viewer. The two hands differ on purpose; the tonearm stands beside the right one.
HANDS = {
    'right': dict(index=5, thumb=-31, elbow=(.27, .22, .37), relax=[(0, 38, 46), (-1, 46, 54), (-3, 50, 50)], arm=True),
    'left': dict(index=5, thumb=-26, elbow=(.29, .18, .37), relax=[(0, 32, 40), (0, 40, 50), (-4, 42, 46)], arm=False),
}
lo = np.radians([-25, -30, -50, -20, -25] + [-12, -20, -8] * 4); hi = np.radians([45, 50, 50, 50, 60] + [12, 80, 90] * 4)

def solve(side, log=False):
    k = HANDS[side]
    ids = np.where(~np.isin(A.main, [A.bones.index(b) for b in ('upper', 'fore')]))[0][::1 if POLISH else 3]; pads = [A.pad[1], A.pad[2]]; ids = np.union1d(ids, pads); pi = [int(np.where(ids == p)[0][0]) for p in pads]
    at = [np.array((R * math.cos(math.radians(a)), .00105, -R * math.sin(math.radians(a)))) for a in (k['thumb'], k['index'])]; out = [unit(a * (1, 0, 1)) for a in at]; tang = [np.cross(o, (0, 1, 0)) for o in out]
    prior = np.radians([5, 5, 0, 10, 15, 0, 34, 24] + [x for r in k['relax'] for x in r]); names = np.array(A.bones)[A.main[ids]]; elbow = np.array(k['elbow'])
    loose = np.where(np.isin(names, [f'f{i}{j}' for i in (3, 4, 5) for j in (1, 2, 3)]))[0]; rest = np.where(np.isin(names, ['f11', 'f12', 'f21', 'f22', 'hand', 'cuff', 'mid']))[0]; tips = {f: np.where(names == f'f{f}3')[0] for f in (1, 2)}; mid = (at[0] + at[1]) / 2; best = None
    def build(p, base):
        root = np.eye(4); root[:3, :3] = rotvec(p[:3]) @ base; root[:3, 3] = p[3:6]; to = unit(elbow - p[3:6]); e = root[:3, :3] @ A.el
        ax = np.cross(e, to); s = np.linalg.norm(ax); fore = (rot(ax / s, math.atan2(s, e @ to)) if s > 1e-9 else np.eye(3)) @ root[:3, :3]; return A.matrices(A.local(p[6:]), root, fore)
    def wrist(p, base):
        r = rotvec(p[:3]) @ base; f = r.T @ -unit(elbow - p[3:6]); return math.atan2(-(f @ A.palm), f @ A.fwd), math.asin(np.clip(f @ A.side, -1, 1))
    def res(p, base):
        M = build(p, base); v = A.skin(M, ids); r = []
        for i, f in enumerate((1, 2)):
            q = v[pi[i]] - at[i]; m = M[f'f{f}3'][:3, :3]; near = record(v[tips[f]]).min() if POLISH else q @ out[i]; r += [(near + PRESS) * (4000 if POLISH else 1500), q @ out[i] * (150 if POLISH else 0), q[1] * (250 if POLISH else 500), q @ tang[i] * 60]; r += list((m @ A.paddir[f] + out[i]) * .8)
            r.append(min(0, .35 + (m @ A.tipdir[f]) @ np.array((0, -1, 0))) * 1.0)
        r += list(np.clip(-record(v) - PRESS * 1.4, 0, None) * 900) + list(np.clip(.0012 - platter(v), 0, None) * 700) + list(np.clip(.003 - deck(v), 0, None) * 500)
        r += list(fat(v[loose], .004) * 500) + list(fat(v[rest]) * 500)               # the relaxed fingers stay clear of the record, above and below
        for f in (1, 2) if POLISH else ():                                                               # the two gripping tips may lean over the edge but not cut into it
            q = v[tips[f]]; r += list(np.where((q[:, 1] > -.004) & (q[:, 1] < .0045), R - PRESS * 1.5 - np.hypot(q[:, 0], q[:, 2]), 0).clip(0) * 150)
        if k['arm']: r += list(np.clip(.004 - tonearm(v), 0, None) * 500)
        r += list((p[6:] - prior) * np.r_[[.5] * 5, .9, 1.4, 2.1, [1.4, 1.3, 1.3] * 3]); r += list(np.clip(lo - p[6:], 0, None) * 25) + list(np.clip(p[6:] - hi, 0, None) * 25)
        a, b = wrist(p, base); r += [a * .5, b * .9, max(0, abs(a) - .75) * 10, max(0, abs(b) - .30) * 14]; return np.array(r)
    starts = ([] if POLISH or 'again' in sys.argv else [(l, y) for l in (-.2, .2, .6, 1.0) for y in (-.3, .4)]) + [np.load(f'{D}/fit_{h}.npz') for h in (HANDS if not POLISH else [side]) if os.path.exists(f'{D}/fit_{h}.npz') and 'base' in np.load(f'{D}/fit_{h}.npz').files]
    for st in starts:
        for _ in (0,):
            lean, yaw = st if isinstance(st, tuple) else (.2, 0)
            F = unit((-.45 - yaw * .5, -.75, -.6)); P0 = unit(np.array((-1, -lean, .1))); P0 = unit(P0 - F * (P0 @ F)); base = np.stack((F, P0, np.cross(F, P0)), 1) @ np.stack((A.fwd, A.palm, np.cross(A.fwd, A.palm)), 1).T
            p0 = np.r_[0, 0, 0, mid + np.array((.05, 0, .0)) - F * .13 , prior]
            if not isinstance(st, tuple): p0, base = st['p'], st['base']
            f = lambda p: res(p, base); p, c = lm(f, p0, 90); M = build(p, base); v = A.skin(M)
            rep = {'skin through plate mm': round(crossing(v, A.tri) * 1000, 2), 'cost': round(float(c), 3), 'wrist': [round(math.degrees(x)) for x in wrist(p, base)], 'at': (M['hand'][:3, 3] * 1000).round().tolist(), 'gap mm': [round(float(record(v[A.main == A.bones.index(b)]).min()) * 1000, 2) for b in ('f13', 'f23')], 'at rim height mm': [round(float(v[q][1]) * 1000, 1) for q in pads],
                   'deepest mm': {n: round(float(s(v).min()) * 1000, 2) for n, s in SOLIDS.items() if n != 'tonearm' or k['arm']}, 'thumb': np.degrees(p[6:11]).round().tolist(), 'fingers': np.degrees(p[11:]).round().reshape(4, 3).tolist()}
            if log: print('  ', lean if isinstance(st, tuple) else 'earlier fit', yaw, rep['cost'], rep['wrist'], rep['skin through plate mm'], rep['gap mm'], rep['deepest mm'])
            if best is None or c < best[0]: best = (c, p, M, v, rep, base)
    return best
SEEDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'grips.json')
if __name__ == '__main__':
    if 'seeds' in sys.argv:            # the chosen answers, so that a rebuild polishes these and does not search again
        for h, q in json.load(open(SEEDS)).items(): np.savez(f'{D}/fit_{h}.npz', p=np.array(q['p']), base=np.array(q['base']))
        sys.exit()
    if 'keep' in sys.argv: json.dump({h: {k: np.load(f'{D}/fit_{h}.npz')[k].round(6).tolist() for k in ('p', 'base')} for h in HANDS}, open(SEEDS, 'w'), indent=1); sys.exit()
    out = {}
    for h in ([a for a in sys.argv[2:] if a in HANDS] or HANDS):
        c, p, M, v, rep, base = solve(h, True); print(h, rep); np.savez(f'{D}/new_{h}.npz', p=p, root=M['hand'], fore=M['fore'], v=v, base=base); os.replace(f'{D}/new_{h}.npz', f'{D}/fit_{h}.npz')

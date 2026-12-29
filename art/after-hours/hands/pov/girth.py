"""The arm in the sizes a doctor would take, right hand with its shape applied. python girth.py <arm data folder> [<another one>]
Round means a tape held tight round the section: the hull."""
import sys, os, json, struct, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from body import *
def hull(p):
    p = sorted(set(map(tuple, p.round(7)))); h = []
    for q in (p, p[::-1]):
        k = []
        for x in q:
            while len(k) > 1 and (k[-1][0]-k[-2][0])*(x[1]-k[-2][1]) - (k[-1][1]-k[-2][1])*(x[0]-k[-2][0]) <= 0: k.pop()
            k.append(x)
        h += k[:-1]
    return np.array(h)
def section(v, tri, p, d, near=.09):
    d = unit(d); s = (v - p) @ d; e = np.concatenate((tri[:, :2], tri[:, 1:], tri[:, ::2])); a, b = s[e[:, 0]], s[e[:, 1]]; k = a * b < 0; t = (a[k] / (a[k] - b[k]))[:, None]; q = v[e[k, 0]] + t * (v[e[k, 1]] - v[e[k, 0]]); q = q[np.linalg.norm(q - p, axis=1) < near]
    x = unit(np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0))); h = hull(np.stack((q @ x, q @ np.cross(d, x)), 1)); r = np.linalg.norm(h - np.roll(h, 1, 0), axis=1).sum()
    w = min((np.ptp(h @ np.array((math.cos(t), math.sin(t)))), np.ptp(h @ np.array((-math.sin(t), math.cos(t))))) for t in np.linspace(0, math.pi, 90)); return [round(1000 * r), round(1000 * w[1]), round(1000 * w[0])]
def load(D, side='right'):
    f = lambda n, t: np.fromfile(f'{D}/arm.{n}.bin', t); v, n = f('position', 'f4').reshape(-1, 3).astype(float), f('normal', 'f4').reshape(-1, 3).astype(float); at, k = json.load(open(D + '/pov.json'))['shapes'][side]; b = open(D + '/shape.bin', 'rb').read(); pad = k % 2 * 2
    i = np.frombuffer(b, '<u2', k, at); v[i] += np.frombuffer(b, '<i2', k * 3, at + k * 2 + pad).reshape(-1, 3) * 1e-6; n[i] = np.frombuffer(b, 'i1', k * 3, at + k * 8 + pad * 2).reshape(-1, 3) / 127; return v, n, i
def sizes(D, A):
    v, _, _ = load(D); o = {}
    for x in (0, 30, 100, 200): o[f'{x} mm behind the wrist'] = section(v, A.tri, A.el * x / 1000, A.el)
    hand = np.isin(A.main, [A.bones.index(b) for b in ('hand', 'f21', 'f31', 'f41', 'f51')]); t = A.tri[hand[A.tri].all(1)]; m = np.mean([A.j[f'f{k}1'] for k in (2, 3, 4, 5)], 0); o['across the knuckles'] = section(v, t, m, np.cross(unit(A.j['f21'] - A.j['f51']), A.palm))
    for k in (1, 2, 3, 4, 5): a, b = A.j[f'f{k}2'], A.j[f'f{k}3']; own = A.W[:, [A.bones.index(f'f{k}{q}') for q in (1, 2, 3)]].sum(1) > .5; o[('thumb', 'pointer', 'middle', 'ring', 'little')[k - 1] + ', middle part'] = section(v, A.tri[own[A.tri].all(1)], (a + b) / 2, b - a, .03)
    return o
if __name__ == '__main__':
    A = Arm(sys.argv[1] + '/arm.npz'); all_ = [sizes(D, A) for D in sys.argv[1:]]
    for k in all_[0]: print(f'{k:28}', '   ->   '.join('{:4} round, {:3} x {:2}'.format(*x[k]) for x in all_))

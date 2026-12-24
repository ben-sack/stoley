"""Gives the web and the base of the thumb back what plain skinning takes from them in the hold. corrective.py <work folder> left|right
The skin that listens to thumb, pointer finger and palm at once is laid out again so that every small patch keeps the shape it has at rest
(as rigid as possible, Sorkine and Alexa 2007), held by the skin around it. The result is stored as a change to the rest shape, so the
browser skins as before. Writes shape_<hand>.npz."""
import sys, os
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from body import *
D, side = sys.argv[1:3]; A = Arm(D + '/arm.npz'); z = np.load(f'{D}/hold_{side}.npz'); B = A.bones; W = A.W
M = A.matrices(A.local(z['p'][6:]), z['root'], z['fore']); T = (W @ np.array([M[b] for b in B])[:, :3].reshape(len(B), 12)).reshape(-1, 3, 4)
_, one, back = np.unique(A.v.round(7), axis=0, return_index=True, return_inverse=True); back = back.ravel(); rest = A.v[one]; posed = A.skin(M)[one]; w = W[one]; tri = back[A.tri]; n = len(rest)
g = lambda *k: w[:, [B.index(x) for x in k]].sum(1); thumb, near = g('f11', 'f12'), g('hand', 'f21')
free = (np.minimum(thumb, near) > .015) | (np.minimum(g('f11'), g('f12')) > .03) | (np.minimum(g('hand'), g('f21')) > .05)
E = np.unique(np.sort(np.concatenate((tri[:, :2], tri[:, 1:], tri[:, ::2])), 1), axis=0); E = E[E[:, 0] != E[:, 1]]
for _ in range(2): grow = free.copy(); grow[E[free[E[:, 0]], 1]] = True; grow[E[free[E[:, 1]], 0]] = True; free = grow             # a soft margin
c = {}                                                           # cotangent weights of the rest shape
for a, b, d in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
    u, v = rest[tri[:, a]] - rest[tri[:, d]], rest[tri[:, b]] - rest[tri[:, d]]; k = (u * v).sum(1) / (np.linalg.norm(np.cross(u, v), axis=1) + 1e-12)
    for i, j, q in zip(tri[:, a], tri[:, b], k): e = (min(i, j), max(i, j)); c[e] = c.get(e, 0) + .5 * q
I = np.array(list(c)); C = np.clip(np.array(list(c.values())), .05, 5); use = free[I].any(1); I, C = I[use], C[use]; f = np.where(free)[0]; no = -np.ones(n, int); no[f] = np.arange(len(f)); L = np.zeros((len(f), len(f)))
for (i, j), k in zip(I, C):
    for a, b in ((i, j), (j, i)):
        if free[a]: L[no[a], no[a]] += k; L[no[a], no[b]] -= k if free[b] else 0
L[np.arange(len(f)), np.arange(len(f))] += .02                   # and a faint wish to stay where the bones put it
Li = np.linalg.inv(L); x = posed.copy(); er = rest[I[:, 0]] - rest[I[:, 1]]
for _ in range(60):
    ep = x[I[:, 0]] - x[I[:, 1]]; S = np.zeros((n, 3, 3)); o = np.einsum('e,ei,ej->eij', C, er, ep); np.add.at(S, I[:, 0], o); np.add.at(S, I[:, 1], o)
    U, _, Vt = np.linalg.svd(S); R_ = np.swapaxes(Vt, 1, 2) @ np.swapaxes(U, 1, 2); flip = np.linalg.det(R_) < 0; Vt[flip, 2] *= -1; R_ = np.swapaxes(Vt, 1, 2) @ np.swapaxes(U, 1, 2)
    d = .5 * C[:, None] * np.einsum('eij,ej->ei', R_[I[:, 0]] + R_[I[:, 1]], er); b = np.zeros((n, 3)); np.add.at(b, I[:, 0], d); np.add.at(b, I[:, 1], -d)
    for a, q in ((0, 1), (1, 0)): k = free[I[:, a]] & ~free[I[:, q]]; np.add.at(b, I[k, a], C[k, None] * x[I[k, q]])
    x[f] = Li @ (b[f] + .02 * posed[f])
full = x[back]; N = np.zeros((n, 3)); fn = np.cross(x[tri[:, 1]] - x[tri[:, 0]], x[tri[:, 2]] - x[tri[:, 0]])
for k in range(3): np.add.at(N, tri[:, k], fn)
N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; old = A.skin(M); on = free[back]; v = A.v.copy(); nn = A.n.copy()
inv = np.linalg.inv(T[:, :, :3]); v[on] = np.einsum('vij,vj->vi', inv[on], full[on] - T[on, :, 3]); q = np.einsum('vji,vj->vi', T[on, :, :3], N[back][on]); nn[on] = q / np.linalg.norm(q, axis=1, keepdims=True)
np.savez(f'{D}/shape_{side}.npz', v=v, n=nn, on=on); m = np.linalg.norm(full - old, axis=1) * 1000
ar = lambda y, t: np.linalg.norm(np.cross(y[t[:, 1]] - y[t[:, 0]], y[t[:, 2]] - y[t[:, 0]]), axis=1).sum(); t = A.tri[on[A.tri].all(1)]
print(side, int(on.sum()), 'vertices reshaped, most', round(float(m.max()), 1), 'mm, typical', round(float(np.median(m[on])), 1), 'mm; skin area there', f'{100 * (ar(old, t) / ar(A.v, t) - 1):+.0f}% -> {100 * (ar(full, t) / ar(A.v, t) - 1):+.0f}%', 'triangles under half', f'{100*np.mean([np.linalg.norm(np.cross(y[t[:,1]]-y[t[:,0]],y[t[:,2]]-y[t[:,0]]),axis=1)/np.linalg.norm(np.cross(A.v[t[:,1]]-A.v[t[:,0]],A.v[t[:,2]]-A.v[t[:,0]]),axis=1)<.5 for y in (old,)]):.0f}% ->', f'{100*np.mean(np.linalg.norm(np.cross(full[t[:,1]]-full[t[:,0]],full[t[:,2]]-full[t[:,0]]),axis=1)/np.linalg.norm(np.cross(A.v[t[:,1]]-A.v[t[:,0]],A.v[t[:,2]]-A.v[t[:,0]]),axis=1)<.5):.0f}%')

"""Quick grey pictures of solved grips, on the processor: no GPU lock needed.   python draft.py <work folder> <out.png> [suffix]
Top row as the eyes see it, then from the side, from above and from low in front."""
import sys, os, math, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from body import *
from PIL import Image
CENTRE = np.array((-.655, .8463, -1.7)); EYE, LOOK, FOV = np.array((-.645, 1.58, -1.25)), np.array((-.645, .87, -1.64)), 44

def raster(meshes, eye, look, fov, w, h, up=(0, 1, 0)):
    f = unit(np.array(look) - eye); r = unit(np.cross(f, up)); u = np.cross(r, f); k = h / 2 / math.tan(math.radians(fov / 2)); z = np.full((h, w), 1e9); im = np.full((h, w, 3), .16)
    for v, tri, col in meshes:
        q = (v - eye) @ np.stack((r, u, f), 1); X = q[:, 0] / q[:, 2] * k + w / 2; Y = h / 2 - q[:, 1] / q[:, 2] * k; n = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]]); vn = np.zeros_like(v)
        for i in range(3): np.add.at(vn, tri[:, i], n)
        vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12; L = unit((-.3, 1, .35)); sh = .25 + .75 * np.clip(vn @ L, 0, 1) + .12 * np.clip(vn @ unit((.9, .1, .4)), 0, 1)
        for t in tri:
            if q[t, 2].min() < .03: continue
            x, y = X[t], Y[t]; x0, x1, y0, y1 = max(0, int(x.min())), min(w - 1, int(x.max()) + 1), max(0, int(y.min())), min(h - 1, int(y.max()) + 1)
            if x0 > x1 or y0 > y1: continue
            d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(d) < 1e-9: continue
            gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1]; a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d; b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d; c = 1 - a - b; ok = (a >= -.001) & (b >= -.001) & (c >= -.001)
            zz = a * q[t[0], 2] + b * q[t[1], 2] + c * q[t[2], 2]; ok &= zz < z[y0:y1 + 1, x0:x1 + 1]
            if not ok.any(): continue
            s = a * sh[t[0]] + b * sh[t[1]] + c * sh[t[2]]; z[y0:y1 + 1, x0:x1 + 1][ok] = zz[ok]; im[y0:y1 + 1, x0:x1 + 1][ok] = (np.array(col) * s[..., None])[ok]
    return (np.clip(im, 0, 1) ** (1 / 1.6) * 255).astype('uint8')
def turned(p, n=72):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False); v = np.array([(r * math.cos(t), y, r * math.sin(t)) for r, y in p for t in a]); T = []
    for i in range(len(p) - 1):
        for j in range(n): a0, a1, b0, b1 = i * n + j, i * n + (j + 1) % n, (i + 1) * n + j, (i + 1) * n + (j + 1) % n; T += [(a0, a1, b1), (a0, b1, b0)]
    return v, np.array(T)
def cube(a, b): a, b = np.array(a), np.array(b); v = np.array([(x, y, z) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]); return v, np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
def scene():
    out = []
    for (v, t), c in ((turned([(.0036, .0021), (.0502, .0021)]), (.75, .3, .2)), (turned([(.0502, .0018), (.1495, .002), (.1508, .0013), (.1508, .0008), (.1495, 0)]), (.06, .06, .07)), (turned([(.0, -.0001), (.147, -.0005), (.1525, -.0038), (.1535, -.0063), (.153, -.0263)]), (.5, .5, .52)),
                      (cube((-.168, -.10, -.173), (.278, -.0288, .173)), (.3, .2, .12)), (cube((.209, .012, -.12), (.221, .024, .1)), (.7, .7, .72)), (cube((.205, .002, .1), (.224, .014, .16)), (.1, .1, .1)), (cube((-.9, -.13, .19), (.9, -.1263, -.31)), (.25, .16, .1)), (turned([(0, .011), (.0036, .0082), (.0036, 0)], 16), (.8, .8, .8))): out.append((v + CENTRE, t, c))
    return out
def views(meshes, w=700, h=440):
    C = CENTRE; a = raster(meshes, EYE, LOOK, FOV, w, h); b = raster(meshes, C + (0, .06, .75), C + (0, .03, 0), 40, w, h); c = raster(meshes, C + (0, .85, .001), C, 40, w, h, (0, 0, -1)); d = raster(meshes, C + (.05, .30, .55), C + (.1, .03, 0), 42, w, h)
    return np.concatenate((np.concatenate((a, b), 1), np.concatenate((c, d), 1)), 0)
if __name__ == '__main__':
    D, out = sys.argv[1:3]; A = Arm(D + '/arm.npz'); m = scene()
    for h, s in (('right', 1), ('left', -1)):
        if os.path.exists(f'{D}/fit_{h}.npz'): m.append((np.load(f'{D}/fit_{h}.npz')['v'] * (s, 1, 1) + CENTRE, A.tri if s == 1 else A.tri[:, ::-1], (.8, .6, .5)))
    Image.fromarray(views(m)).save(out)

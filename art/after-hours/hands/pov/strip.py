"""Frames of the movement drawn on the processor, as the eyes see them.   strip.py <work> <frames folder> <out.png> <t,t,...> [eye|side|top]"""
import sys, os, json
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from draft import *
import draft
D, F, out, ts = sys.argv[1:5]; view = sys.argv[5] if len(sys.argv) > 5 else 'eye'; A = Arm(D + '/arm.npz'); J = json.load(open(F + '/frames.json')); n = len(A.v); C = CENTRE
def mat(q): x, y, z, w = q; return np.array(((1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)), (2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)), (2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y))))
E = np.array((-.645, 1.6, -1.25)); cams = {'eye': (E, (-.645, .87, -1.645), 35), 'side': (C + (0, .07, .8), C + (0, .03, 0), 40), 'top': (C + (0, .9, .001), C, 40)}; W, H = (560, 350) if view != 'phone' else (230, 500); cams['phone'] = (E, (-.645, .87, -1.645), 2 * math.degrees(math.atan(math.tan(math.radians(18.5)) / .46)))
base = scene(); rec, still = base[:2], base[2:]; ims = []; raw = {s: np.memmap(f'{F}/{s}.f32', 'f4', 'r').reshape(-1, n, 3) for s in ('left', 'right')}
for t in map(float, ts.split(',')):
    i = min(len(J['frames']) - 1, round(t * J['fps'])); f = J['frames'][i]; R, p = mat(f['record']['q']), np.array(f['record']['p'])
    m = still + [((v - C) @ R.T + p, tr, c) for v, tr, c in rec] + [(np.asarray(raw[s][i], float), A.tri if s == 'right' else A.tri[:, ::-1], (.8, .6, .5)) for s in raw]
    ims.append(raster(m, *cams[view], W, H, (0, 0, -1) if view == 'top' else (0, 1, 0)))
c = 3 if view != 'phone' else 8; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); Image.fromarray(np.concatenate([np.concatenate(ims[k:k + c], 1) for k in range(0, len(ims), c)], 0)).save(out)

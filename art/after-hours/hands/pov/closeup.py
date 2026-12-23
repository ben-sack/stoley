"""Both hands close up as the eyes have them, drawn on the processor.   closeup.py <out.png> <folder with hold_*.npz or fit_*.npz> [more folders: one row each]"""
import sys, os
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from draft import *
E = np.array((-.645, 1.6, -1.25)); rows = []
for D in sys.argv[2:]:
    A = Arm(D + '/arm.npz'); m = scene(); at = {}
    for h, s in (('left', -1), ('right', 1)):
        f = next(x for x in (f'{D}/hold_{h}.npz', f'{D}/fit_{h}.npz') if os.path.exists(x)); v = np.load(f)['v'] * (s, 1, 1) + CENTRE; m.append((v, A.tri if s == 1 else A.tri[:, ::-1], (.82, .62, .52))); at[h] = v[A.main > A.bones.index('hand')].mean(0)
    rows.append(np.concatenate([raster(m, E, at[h] + np.array((0, 0, .01)), 12.5, 760, 620) for h in ('left', 'right')], 1))
Image.fromarray(np.concatenate(rows, 0)).save(sys.argv[1])

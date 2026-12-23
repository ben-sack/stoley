"""Draws the solved sleeve grips at the shelf, from the eyes and from above. grip_view.py <work folder> <out.png>"""
import sys, os
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from draft import *
D, out = sys.argv[1:]; A = Arm(D + '/arm.npz'); R = rot((1, 0, 0), math.radians(-8)); m = []
for x in (-.845, -.5, -.155): v, t = cube((-.1575, 0, -.0024), (.1575, .315, .0024)); m.append((v @ R.T + (x, 1.212, -1.937), t, (.35, .5, .65) if x == -.5 else (.5, .35, .3)))
v, t = cube((-1.4, 1.18, -2), (.4, 1.212, -1.914)); m.append((v, t, (.35, .22, .14)))
for h in ('left', 'right'): m.append((np.load(f'{D}/grip_sleeve-{h}.npz')['v'], A.tri if h == 'right' else A.tri[:, ::-1], (.82, .62, .52)))
a = raster(m, np.array((-.5, 1.6, -1.15)), (-.5, 1.36, -1.93), 40, 800, 520); b = raster(m, np.array((-.5, 2.1, -1.90)), (-.5, 1.3, -1.92), 32, 800, 520, (0, 0, -1)); c = [raster(m, np.array((x, 1.40, -1.2)), (x, 1.34, -1.93), 17, 800, 520) for x in (-.68, -.32)]
Image.fromarray(np.concatenate((np.concatenate((a, b), 1), np.concatenate(c, 1)), 0)).save(out)

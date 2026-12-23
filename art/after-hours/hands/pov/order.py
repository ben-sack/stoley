"""order.py <work folder> out|in     Hands the triangle list to order.mjs and takes the new order back into arm.npz."""
import sys, os, numpy as np
D, way = sys.argv[1:3]; z = dict(np.load(D + '/arm.npz', allow_pickle=False))
if way == 'out': z['tri'].astype('u4').tofile(D + '/order.index.u32')
else:
    new = np.fromfile(D + '/order.remap.u32', 'u4').astype(int); assert sorted(new) == list(range(len(z['v']))); old = np.argsort(new)
    for k in ('v', 'n', 'uv', 'W'): z[k] = z[k][old]
    t = np.fromfile(D + '/order.index.new.u32', 'u4').reshape(-1, 3); same = np.sort(np.sort(new[z['tri']], 1).view('i8,i8,i8'), 0) == np.sort(np.sort(t.astype('i8'), 1).view('i8,i8,i8'), 0); assert same.all()
    z['tri'] = t.astype(int); np.savez(D + '/ordered.npz', **z); os.replace(D + '/ordered.npz', D + '/arm.npz'); print('new order kept')

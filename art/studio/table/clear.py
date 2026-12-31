"""How near the arms, cloth, sleeves and records come to the console through the whole record change.

  Blender -b --factory-startup --python clear.py -- <sweep.bin> [oak | walnut | now: the live deck as it is, to compare]
sweep.bin: float32 x, y, z, kind in the page's axes, every pose of all five records at both page sizes, desktop and phone, taken out of the site's own animation; kinds 0 hand, 1 cloth, 2 record, 3 its sleeve.
For the console use the sweep that sweep.mjs makes with the shelf moved by HUNG - GROUP (.3354); here it all goes along by GROUP."""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from studio.common import *
from studio import room
from studio.table import console
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; room.build(True); kind = a[1] if len(a) > 1 else 'oak'; now = kind == 'now'; now or console.build(kind, records=True)
P = np.fromfile(a[0], np.float32).reshape(-1, 4); K = P[:, 3].astype(int); P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1); names = ('hand', 'cloth', 'record', 'sleeve'); P[:, 0] += 0 if now else console.GROUP
def under(n): o = bpy.data.objects[n]; return [o] + o.children_recursive
D = bpy.data.objects; plat, arm, rec = (set(o.name for o in under(n)) for n in ('tt_platter', 'tt_tonearm', 'tt_record')); G = {} if now else {'mixer': under('djm'), 'player right': under('cdj2'), 'player left': under('cdj1'), 'second turntable': under('tt2')}; G |= {'live deck, plate and arm foot': [o for o in under('turntable') if o.name not in plat | arm], 'live deck, platter': [o for o in under('tt_platter') if o.name not in rec], 'live deck, arm': under('tt_tonearm')}
pre = lambda *n: [o for o in D if o.name.startswith(n)]; G |= {} if now else {'rail': [D['dj_rail']], 'other wood': [o for o in pre('dj_') if o.name != 'dj_rail'], 'records below': pre('lp_'), 'plant': pre('plant_'), 'shelf': pre('ledge_'), 'bag': pre('bag_'), 'crate': pre('cr_'), 'television': pre('tv'), 'flight case': pre('fc_')}
print('POINTS', len(P)); print('%-30s' % 'CLEARANCE, mm (120 = more)', ''.join('%9s' % n for n in names))
for g, obs in G.items():
    V, F = [], []
    for o in obs:
        if o.type not in ('MESH', 'CURVE'): continue
        me = o.data if o.type == 'MESH' else bpy.data.meshes.new_from_object(o); k = len(V); W = o.matrix_world; V += [W @ v.co for v in me.vertices]; F += [[k + i for i in p.vertices] for p in me.polygons]
    if not F: print(g, 'EMPTY'); continue
    q = np.array(V); lo, hi = q.min(0) - .12, q.max(0) + .12; T = BVHTree.FromPolygons(V, F); row, where = [], []
    for j in range(4):
        p = P[(K == j) & (P > lo).all(1) & (P < hi).all(1)]; best = .12; at = None
        if len(p):
            _, ix = np.unique((p / .004).round().astype(int), axis=0, return_index=True); p2 = p[ix]; r = []
            for v in p2:
                d = T.find_nearest(Vector(v.tolist()), .12)[3]; r.append(.12 if d is None else d)
            r = np.array(r); near = p2[r < r.min() + .007]; keys = set(map(tuple, (near / .004).round().astype(int))); full = p[[tuple(k) in keys for k in (p / .004).round().astype(int)]] if len(near) < 4000 else near     # the nearest few again, every point
            for v in full:
                d = T.find_nearest(Vector(v.tolist()), .12)[3]
                if d is not None and d < best: best, at = d, v
        row.append('%9.1f' % (best * 1000)); where.append('' if at is None or best > .02 else f'{names[j]} at ' + ' '.join('%.3f' % c for c in at))
    print('%-30s' % g, ''.join(row), '; '.join(w for w in where if w))

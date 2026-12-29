"""Second step: cuts a loose tube of cotton for each posed arm and lets it fall on it, so that the folds are real ones. Processor only.
  python ~/Projects/stoley-tools/ah-blender.py art/after-hours/hands/sleeve/sew.py -- <work folder> [right-raised,...]
Writes <pose>.cloth.f32: the settled grid, ROWS x AROUND points, rows from the hem upwards."""
import bpy, json, sys, numpy as np
D, *only = sys.argv[sys.argv.index('--') + 1:]; STIFF = float(only[1]) if len(only) > 1 else 20.; WIDE = float(only[2]) if len(only) > 2 else 1.; J = json.load(open(D + '/poses.json')); L = J['L']; sc = bpy.context.scene
AROUND, STEP, HEM = 88, .005, -.002                      # points round the arm, their distance along it, and where the cloth begins: the base of the hand
CUFF = .06                                               # a ribbed cuff, only a little narrower than the sleeve
TOP = L + .235
K = np.array(((1, 0, 0), (0, 0, -1), (0, 1, 0)), float)    # runtime axes to Blender's
def turn(q, v): u, w = np.array(q[:3]), q[3]; t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)
curve = lambda pts: (lambda x: np.interp(x, *zip(*pts)))
ease = lambda y, n: np.convolve(np.pad(y, n, 'edge'), np.ones(2 * n + 1) / (2 * n + 1), 'valid')
GIRTH = [(0, .243), (.054, .246), (.068, .286), (.10, .318), (.18, .372), (.25, .408), (.33, .425), (.5, .425)]          # round the cloth, by distance along it from the hem
SLACK = [(0, 1), (.056, 1), (.072, 1.13), (.11, 1.13), (.15, 1.08), (.20, 1.08), (.25, 1.13), (.30, 1.08), (.36, 1.03), (.5, 1.02)]      # cloth cut per arm length

def settle(o, frames=50, seed=1):
    name = f"{o['side']}-{o['name']}"; rng = np.random.default_rng(seed)
    skin = np.fromfile(f'{D}/{name}.f32', 'f4').reshape(-1, 3).astype(float) @ K.T; tri = np.fromfile(D + '/index.u32', 'u4').reshape(-1, 3)
    keep = (skin @ K - np.array(o['pose']['wrist'])) @ (np.array(o['pose']['elbow']) - np.array(o['pose']['wrist'])) / L > -.03; tri = tri[keep[tri].all(1)]
    s0, P0, Q0 = np.array(o['s']), np.array([r['p'] for r in o['rows']]), np.array([r['q'] for r in o['rows']]); Q0 *= np.sign((Q0 * Q0[:1]).sum(1))[:, None]
    fine = np.linspace(HEM, TOP, 2000); cloth = np.concatenate(([0], np.cumsum((curve(SLACK)(fine[1:] - HEM)) * np.diff(fine)))); rows = int(round(cloth[-1] / STEP)) + 1
    m = np.linspace(0, cloth[-1], rows); s = np.interp(m, cloth, fine); at = lambda A: np.stack([np.interp(s, s0, A[:, i]) for i in range(A.shape[1])], 1); P, Q = at(P0), at(Q0)
    me = bpy.data.meshes.new(name + '_arm'); me.from_pydata(skin.tolist(), [], tri.tolist()); me.validate(); body = bpy.data.objects.new(name + '_arm', me); sc.collection.objects.link(body); me.shade_smooth()
    body.modifiers.new('c', 'COLLISION'); body.collision.thickness_outer = .003; body.collision.cloth_friction = 9; body.collision.damping = .6
    girth = ease(curve(GIRTH)(s - HEM), 4); girth = girth[0] + (girth - girth[0]) * WIDE; a = np.linspace(0, 2 * np.pi, AROUND, endpoint=False); start, drops = [], []
    down = o['round']; soft = lambda n, k: sum(rng.normal() * np.cos(j * a[None] + rng.uniform(0, 6.28) + i * m[:, None] * 6.283 / n) / (1 + abs(i) + j) for j in range(1, 4) for i in range(-3, 4)) * k
    bump = soft(.16, .0045)
    for i in range(rows):
        q, p = Q[i] / np.linalg.norm(Q[i]), P[i]; y, z, x = turn(q, np.array((0, 1., 0))), turn(q, np.array((0, 0, 1.))), turn(q, np.array((1., 0, 0))); r = girth[i] / (2 * np.pi)
        v = (skin @ K - p); on = np.abs(v @ x) < .012; v = v[on & (np.linalg.norm(v, axis=1) < .1)]; yy, zz = v @ y, v @ z; c = ((yy.max() + yy.min()) / 2, (zz.max() + zz.min()) / 2) if len(v) > 3 and s[i] < L + .17 else c
        reach = np.hypot(yy - c[0], zz - c[1]).max() + .004 if len(v) > 3 else 0; edge = np.clip((m[i] - CUFF + .006) / .045, 0, 1)
        R = max(r, reach * edge + (1 - edge) * r) + bump[i] * edge
        # the cuff hangs on the wrist: as low as its upper side lets it, a little taller than wide
        d_, t_ = (yy - c[0]) * np.cos(down) + (zz - c[1]) * np.sin(down), (zz - c[1]) * np.cos(down) - (yy - c[0]) * np.sin(down); tall = 1 + .055 * (1 - edge); lows = np.linspace(0, .02, 41); worst = [(((t_ / (R.mean() / tall - .0035)) ** 2 + ((d_ - x_) / (R.mean() * tall - .0035)) ** 2).max() if len(v) > 3 else 0) for x_ in lows]; fits = [x_ for x_, w_ in zip(lows, worst) if w_ <= 1]
        drops.append((fits[-1] if fits else lows[int(np.argmin(worst))]) * (1 - edge)); drop = np.mean(drops[-5:]); cy, cz = c[0] + drop * np.cos(down), c[1] + drop * np.sin(down); wave = (1 - edge) * (.0016 * np.cos(2 * a + seed) + .0011 * np.cos(3 * a + 2.1 * seed)); slip = (1 - edge) * (.0022 * np.cos(a + 1.7 * seed) + .0013 * np.cos(2 * a + .6 * seed)); e1, e2 = (R + wave) * tall * np.cos(a - down), (R + wave) / tall * np.sin(a - down); start.append(p + np.outer(slip, x) + np.outer(cy + e1 * np.cos(down) - e2 * np.sin(down), y) + np.outer(cz + e1 * np.sin(down) + e2 * np.cos(down), z))
    start = np.array(start); v = (start.reshape(-1, 3)) @ K.T
    # the cut: a tube in which every edge has the length it is sewn with
    flat = np.stack([np.stack((g / (2 * np.pi) * np.cos(a), g / (2 * np.pi) * np.sin(a), np.full(AROUND, h)), 1) for g, h in zip(girth, m)]).reshape(-1, 3)
    F = [(i * AROUND + j, i * AROUND + (j + 1) % AROUND, (i + 1) * AROUND + (j + 1) % AROUND, (i + 1) * AROUND + j) for i in range(rows - 1) for j in range(AROUND)]
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], F); c_ = bpy.data.objects.new(name, me); sc.collection.objects.link(c_); me.shade_smooth()
    c_.shape_key_add(name='Basis'); rest = c_.shape_key_add(name='cut'); rest.data.foreach_set('co', flat.ravel().astype('f')); rest.value = 0
    pin = c_.vertex_groups.new(name='pin'); held = int((m < .009).sum()); pin.add([*range(AROUND * held), *range(AROUND * (rows - 2), AROUND * rows)], 1, 'REPLACE')
    k = c_.modifiers.new('cloth', 'CLOTH'); t = k.settings; t.quality = 5; t.mass = .22; t.tension_stiffness = 25; t.compression_stiffness = 25; t.shear_stiffness = 6; t.bending_model = 'ANGULAR'; t.bending_stiffness = STIFF; t.bending_damping = .5; t.air_damping = 1.5; t.tension_damping = t.compression_damping = 8
    t.vertex_group_mass = 'pin'; t.rest_shape_key = rest; h = k.collision_settings; h.distance_min = .0015; h.collision_quality = 2; h.use_self_collision = True; h.self_distance_min = .002; h.self_friction = 5; k.point_cache.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    e = c_.evaluated_get(bpy.context.evaluated_depsgraph_get()); co = np.empty(len(v) * 3, 'f4'); e.data.vertices.foreach_get('co', co); co = co.reshape(rows, AROUND, 3) @ K
    co.astype('f4').tofile(f'{D}/{name}.cloth.f32'); print(name, rows, 'rows; cuff hangs', round(drops[0] * 1000, 1), 'mm; reaches', np.abs(co - start).max().round(3), 'finite', np.isfinite(co).all(), flush=True)
    bpy.data.objects.remove(c_); bpy.data.objects.remove(body); sc.frame_set(1); return {'name': name, 'rows': rows, 'cloth': m.tolist(), 's': s.tolist()}

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc.gravity = (0, 0, -9.81); sc.frame_end = 200; made = []
for i, o in enumerate(J['poses']):
    if not only or f"{o['side']}-{o['name']}" in only[0].split(','): made.append(settle(o, seed=11 + i))
for x in made: json.dump({'around': AROUND, **x}, open(f"{D}/{x['name']}.cloth.json", 'w'))

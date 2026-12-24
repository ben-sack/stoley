"""Contact, overlap, joints and speed for the steps that dump_step.mjs writes, and pictures of chosen moments.
AH_ASSETS/venv/bin/python measure_step.py <work folder> <frames folder> [out.png t,t,...]"""
import sys, os, json
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from body import *
D, F = sys.argv[1:3]; A = Arm(D + '/arm.npz'); J = json.load(open(F + '/frames.json')); fr = J['frames']; n = len(A.v); SP = np.array((-.655, .8463, -1.7)); V = lambda *a: np.array(a, float); full = np.array(A.bones)[A.main]; hand = A.main >= A.bones.index('cuff')
raw = {s: np.memmap(f'{F}/{s}.f32', 'f4', 'r').reshape(-1, n, 3) for s in ('left', 'right')}; Rx, Ry = (lambda a: rot((1, 0, 0), a)), (lambda a: rot((0, 1, 0), a))
def mat(q): x, y, z, w = q; return np.array(((1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)), (2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)), (2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y))))
at = lambda f, R, p: (lambda v: f((v - p) @ R)); box = lambda a, b: (lambda v: (lambda q: np.linalg.norm(np.clip(q, 0, None), axis=1) + np.minimum(q.max(1), 0))(np.maximum(V(*a) - v, v - V(*b))))
PIV = V(-.44, .8675, -1.785); HS = Ry(math.radians(-6))
def arm(a):
    R = Ry(a['y']) @ Rx(a['x']); w = lambda x, y, z: PIV + R @ (V(.002, -.007, .198) + HS @ V(x, z, -y)); p, q, e = w(.009, -.042, .001), w(.016, -.044, .0015), w(.022, -.046, .005)
    return {'finger lift': lambda v: np.minimum(capsule(p, q, .0011)(v), capsule(q, e, .0011)(v)), 'headshell': at(box((-.0095, -.010, -.004), (.0095, .003, .05)), R @ HS, PIV + R @ V(.002, -.007, .198)), 'arm tube': capsule(PIV + R @ V(0, .001, -.05), PIV + R @ V(.01, -.004, .19), .009)}
FIXED = {'lamp': lambda v: np.maximum(np.hypot(v[:, 0] + 1.14, v[:, 2] + 1.72) - .14, np.maximum(.93 - v[:, 1], v[:, 1] - 1.125)), 'deck': at(deck, np.eye(3), SP), 'platter': at(platter, np.eye(3), SP), 'console': box((-1.38, .2, -2), (.38, .72, -1.5)), 'wall': lambda v: v[:, 2] + 2.0, 'ledge': box((-1.42, 1.18, -2.0), (.4, 1.212, -1.914))}
JACKET = box((-.1575, 0, -.0024), (.1575, .315, .0024)); out = {}; E = V(-.645, 1.6, -1.25)
def camera(f): return f.get('camera') or {'position': E.tolist(), 'target': [-.645, .87, -1.645], 'fov': 35}
def seen(v, c): e, l = np.array(c['position']), np.array(c['target']); k = unit(l - e); r = unit(np.cross(k, (0, 1, 0))); u = np.cross(r, k); q = (v - e) @ np.stack((r, u, k), 1); t = math.tan(math.radians(c['fov'] / 2)); return ((np.abs(q[:, 1] / q[:, 2]) < t) & (np.abs(q[:, 0] / q[:, 2]) < 1.6 * t) & (q[:, 2] > 0))
r3 = lambda x: round(float(x), 2); grips = {'tonearm': 'finger lift', 'sleeve': 'sleeve'}
def through(v, R, p, half, thumbs):
    """how far skin cuts through a sleeve, in from its edge"""
    q = (v - p) @ R; e = np.concatenate((A.tri[:, :2], A.tri[:, 1:], A.tri[:, ::2])); a, b = q[e[:, 0]], q[e[:, 1]]; k = a[:, 2] * b[:, 2] < 0; c = a[k] + (a[k, 2] / (a[k, 2] - b[k, 2]))[:, None] * (b[k] - a[k]); inn = np.minimum(.1575 - np.abs(c[:, 0]), np.minimum(c[:, 1], .315 - c[:, 1])); return max(0, inn.max()) if len(inn) else 0
rep = {}
grid = np.array([(x, y, z) for x in np.linspace(-.1575, .1575, 15) for y in np.linspace(0, .315, 15) for z in (-.0024, .0024)]); disc_ = np.array([(r * math.cos(a), y, r * math.sin(a)) for r in (.05, .1, .1508) for a in np.linspace(0, 6.28, 48) for y in (0, .002)])
if any(f.get('sleeve') for f in fr):
    near = {}
    for f in fr:
        for k, pts in (('sleeve', grid), ('record', disc_)):
            if f.get(k) and f[k].get('visible', True):
                p = pts @ mat(f[k]['q']).T + np.array(f[k]['p'])
                for n_, g in {**FIXED, 'arm': arm({'x': 0, 'y': 0})['arm tube'], 'headshell': arm({'x': 0, 'y': 0})['headshell']}.items():
                    d = float(g(p).min() * 1000); key = f'{k} to {n_}, mm'
                    if d < near.get(key, (99, 0))[0]: near[key] = (round(d, 1), round(f['t'], 2))
    rep['objects'] = near
for s in raw:
    rows = []
    for i, f in enumerate(fr):
        if s not in f: continue
        v = np.asarray(raw[s][i], float); h = v[hand]; c = camera(f); g = dict(FIXED); row = {'t': f['t'], 'seen': bool(seen(v, c).any()), 'hand seen': bool(seen(h, c).mean() > .1), 'held': f['held'].get(s, False), **{k: f[s]['angles'][k] for k in ('bend', 'side')}, 'wrist': f[s]['wrist'], 'elbow': f[s]['elbow']}
        if 'arm' in f: a = arm(f['arm']); g.update(a); g['record'] = at(record, np.eye(3), SP); hold = a['finger lift']
        if 'sleeve' in f and f['sleeve']: R, p = mat(f['sleeve']['q']), np.array(f['sleeve']['p']); g['sleeve'] = at(JACKET, R, p); hold = g['sleeve']; row['through sleeve'] = through(v, R, p, .0024, None) * 1000; slot = np.array(fr[0 if J['step'] != 'sleeve-home' else -1]['sleeve']['p']); row['through the neighbours'] = max(through(v, Rx(math.radians(-8)), slot + (d, 0, 0), .0024, None) for d in (-.345, .345)) * 1000
        if f.get('record') and 'arm' not in f: R, p = mat(f['record']['q']), np.array(f['record']['p']); g['record'] = at(record, R, p); row['through record'] = crossing((v - p) @ R, A.tri) * 1000
        on = f.get('held', {}).get(s + ' on'); hold = g['record'] if on == 'record' else hold
        for k, x in g.items(): row['near ' + k] = float(x(h).min() * 1000)
        for q, k in ((1, 'thumb'), (2, 'pointer')): row[k] = float(hold(v[full == f'f{q}3']).min() * 1000)
        rows.append(row)
    if not rows: continue
    o = rep[s] = {}; held = [r for r in rows if r['held']]; look = [r for r in rows if r['seen']]; o['arm in the picture, s'] = [r3(look[0]['t']), r3(look[-1]['t'])]; o['holds, s'] = [r3(held[0]['t']), r3(held[-1]['t'])]
    for k in ('thumb', 'pointer'): o[k + ' while held, mm'] = [r3(min(r[k] for r in held)), r3(max(r[k] for r in held))]
    for k in rows[0]:
        if k.startswith('near'): m = min(rows, key=lambda r: r.get(k, 99)); o[k + ', mm'] = [r3(m[k]), 'at ' + str(r3(m['t']))]
        if k.startswith('through'): m = max(rows, key=lambda r: r.get(k, 0)); o[k + ', mm'] = [r3(m[k]), 'at ' + str(r3(m['t']))]
    vis = [r for r in rows if r['hand seen']]
    for k in ('bend', 'side'): o['wrist ' + k] = [r3(min(r[k] for r in vis)), r3(max(r[k] for r in vis))]
    for k in ('wrist', 'elbow'):
        p = np.array([r[k] for r in rows]); see = np.array([r['seen'] for r in rows]); x = np.diff(p, axis=0) * 60; q = [];
        for _ in range(3): m = np.linalg.norm(x, axis=1) * see[:len(x)]; q.append(r3(m.max())); x = np.diff(x, axis=0) * 60
        o[k + ' speed, acceleration, jerk'] = q
print(json.dumps(rep, indent=0)); json.dump(rep, open(F + '.json', 'w'), indent=1)
if len(sys.argv) > 3:
    from draft import raster, scene, turned, cube, CENTRE
    from PIL import Image
    base = scene(); ims = []; q = lambda c, R, p: (cube(*c)[0] @ R.T + p, cube(*c)[1])
    for t in map(float, sys.argv[4].split(',')):
        i = min(len(fr) - 1, round(t * 60)); f = fr[i]; c = camera(f); m = [x for x in base[2:4]] + [base[6], base[7]] if False else [x for k, x in enumerate(base) if k not in (4, 5)]
        if not f.get('arm') and f.get('record'): m = m[2:] + [((v - CENTRE) @ mat(f['record']['q']).T + np.array(f['record']['p']), tr, col) for v, tr, col in base[:2]]
        elif not f.get('arm'): m = m[2:]
        a = f.get('arm') or {'x': 0, 'y': 0}; R = Ry(a['y']) @ Rx(a['x'])
        for lo, hi, col in (((-.0045, -.005, -.05), (.0045, .004, .195), (.7, .7, .72)), ((-.0095, -.017, .19), (.0095, -.004, .25), (.12, .12, .12)), ((.008, -.007, .236), (.026, -.0045, .243), (.85, .85, .87))): v, tr = q((lo, hi), R, PIV); m.append((v, tr, col))
        for y in (-.845, -.5, -.155):
            own = f.get('sleeve') and abs(y + .5) < 1e-6; Rs, p = (mat(f['sleeve']['q']), np.array(f['sleeve']['p'])) if own else (Rx(math.radians(-8)), V(y, 1.212, -1.937)); v, tr = q(((-.1575, 0, -.0024), (.1575, .315, .0024)), Rs, p); m.append((v, tr, (.35, .5, .65) if own else (.5, .35, .3)))
        v, tr = q(((-1.42, 1.18, -2.), (.4, 1.212, -1.914)), np.eye(3), V(0, 0, 0)); m.append((v, tr, (.35, .22, .14)))
        for s in raw:
            if s in f: m.append((np.asarray(raw[s][i], float), A.tri if s == 'right' else A.tri[:, ::-1], (.82, .62, .52)))
        ims.append(raster(m, np.array(c['position']), np.array(c['target']), c['fov'], 640, 400))
    ims += [np.zeros_like(ims[0])] * (-len(ims) % 3); Image.fromarray(np.concatenate([np.concatenate(ims[k:k + 3], 1) for k in range(0, len(ims), 3)], 0)).save(sys.argv[3])

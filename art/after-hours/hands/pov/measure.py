"""Judges the movement in numbers, from the skinned vertices of every frame (dump.mjs or check_pov.mjs).
AH_ASSETS/venv/bin/python measure.py <work folder> <frames folder> <out.json>"""
import sys, os, json, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from body import *
D, F, OUT = sys.argv[1:4]; A = Arm(D + '/arm.npz'); J = json.load(open(F + '/frames.json')); fr = J['frames']; fps = J['fps']; n = len(A.v); C = np.array((-.655, .8463, -1.7)); EYE = np.array((-.645, 1.6, -1.25))
def mat(q): x, y, z, w = q; return np.array(((1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)), (2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)), (2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y))))
box = lambda a, b: (lambda v: np.max(np.maximum(np.array(a) - v, v - np.array(b)), 1))
WORLD = {'platter': platter, 'deck': deck, 'tonearm': tonearm, 'plinth': box((-.18, -.0983, -.185), (.29, -.0308, .185)), 'console': box((-.725, -.6463, -.3), (1.035, -.1263, .2))}
tips = {f: np.where(A.main == A.bones.index(f'f{f}3'))[0] for f in (1, 2)}; other = np.where(~np.isin(A.main, [A.bones.index(b) for b in ('f13', 'f23')]))[0]
ring = np.array([(r * math.cos(a), y, r * math.sin(a)) for r, y in ((.1495, 0), (.1508, .0008), (.1455, 0), (.1, 0)) for a in np.linspace(0, 2 * math.pi, 180, endpoint=False)])
raw = {s: np.memmap(f'{F}/{s}.f32', 'f4', 'r').reshape(len(fr), n, 3) for s in ('left', 'right')}; rows = []; keep = {s: [] for s in raw}
_f = unit(np.array((-.645, .87, -1.645)) - EYE); _r = unit(np.cross(_f, (0, 1, 0))); _u = np.cross(_r, _f)
def seen(v): q = (v - EYE) @ np.stack((_r, _u, _f), 1); t = math.tan(math.radians(17.5)); return ((np.abs(q[:, 1] / q[:, 2]) < t) & (np.abs(q[:, 0] / q[:, 2]) < t * 1.6) & (q[:, 2] > 0)).mean()
for i, f in enumerate(fr):
    Rm = mat(f['record']['q']); p = np.array(f['record']['p']); row = {'t': round(f['t'], 4), 'record_y': float(p[1] - C[1])}
    rim = ring @ Rm.T + p - C; row['record_to_platter'] = float(platter(rim).min() * 1000); y = p[1] - C[1]; row['record_to_furniture'] = float(min(WORLD['plinth'](rim).min(), WORLD['console'](rim).min()) * 1000)
    hole = np.hypot(p[0] - C[0], p[2] - C[2]); row['hole_off'] = float(hole * 1000) if y < .0111 and np.hypot(p[0] - C[0], p[2] - C[2]) < .1 else None
    row['tilt'] = math.degrees(math.acos(min(1, Rm[1, 1])))
    for s in raw:
        v = np.asarray(raw[s][i], float); r = (v - p) @ Rm; w = v - C; tri = A.tri; k = {}
        k['gap'] = {('thumb', 'pointer')[q - 1]: float(record(r[tips[q]]).min() * 1000) for q in tips}; k['through_plate'] = crossing(r, tri) * 1000; k['others_in_record'] = float(fat(r[other]).max() * 1000)
        for name, g in WORLD.items(): k[name] = float(g(w).min() * 1000)
        k['eye'] = float(np.linalg.norm(v - EYE, axis=1).min()); k['pads'] = [r[A.pad[q]].tolist() for q in (1, 2)]; k['tip'] = v[A.pad[2]].tolist(); k['thumb'] = v[A.pad[1]].tolist(); k['wrist'] = f['wrist'][s]; k['elbow_at'] = f['elbow'][s]; k['held'] = f['held'][s]; k['seen'] = seen(v[A.main >= A.bones.index('hand')]) > .1; k['any'] = seen(v) > 0; k['angles'] = f['angles'][s]; k['turn'] = f['bones'][s]; row[s] = k
    a, b = (np.asarray(raw[s][i], float)[::6] for s in ('left', 'right')); row['between_hands'] = float(np.sqrt(((a[:, None, ::1] - b[None, ::1]) ** 2).sum(-1).min()) * 1000); rows.append(row)
rep = {'source': J['source'], 'frames': len(rows), 'fps': fps, 'seconds': round(fr[-1]['t'], 2)}; r3 = lambda x: round(float(x), 3)
def when(vals, fn): i = int(fn(vals)); return [r3(vals[i]), 'at ' + str(rows[i]['t'])]
rep['record'] = {'nearest to the platter, mm (minus is overlap)': when([r['record_to_platter'] for r in rows], np.argmin), 'nearest to turntable or console before it is over the platter, mm': when([r['record_to_furniture'] for r in rows], np.argmin), 'hole off the spindle once around it, mm': r3(max([r['hole_off'] for r in rows if r['hole_off'] is not None], default=0)), 'most tilt while around it, degrees': r3(max([r['tilt'] for r in rows if r['hole_off'] is not None], default=0))}
P3 = np.array([f['record']['p'] for f in fr]); vel = np.diff(P3, axis=0) * fps; rep['record']['top speed, m/s'] = when(np.linalg.norm(vel, axis=1), np.argmax); land = next((i for i, f in enumerate(fr) if f['landed']), None)
down = -np.gradient([r['record_to_platter'] for r in rows]) * fps / 1000; touch = next(i for i, r in enumerate(rows) if r['record_to_platter'] < .15); rep['record'].update({'first touch, s': rows[touch]['t']}) if land else None; rep['record']['speed of the edge 0.1 s before it touches, m/s'] = r3(down[max(0, touch - int(.1 * fps))]); rep['record'].update({'flat, s': rows[land]['t']}) if land else None
for s in raw:
    k = [r[s] for r in rows]; held = [x for x in k if x['held']]; h = {}; before = [x for i, x in enumerate(k) if not x['held'] and i < 90]
    if before and not k[0]['held']: h['taking hold: skin through the edge, last eight frames, mm'] = [r3(x['through_plate']) for x in before[-8:]]
    q0 = np.array(held[0]['pads']); h['in the picture, s'] = [rows[i]['t'] for i in (lambda q: (q[0], q[-1]))([i for i, x in enumerate(k) if x['seen']])]; h['held for, s'] = r3(len(held) / fps)
    for a in ('thumb', 'pointer'): g = [x['gap'][a] for x in held]; h[f'{a} to record while held, mm'] = [r3(min(g)), r3(max(g))]
    gone = [i for i, x in enumerate(k) if not x['held'] and i > 60]
    if gone and gone[0] > 90: h['letting go: deepest thumb and pointer after release, mm'] = [r3(min(k[i]['gap'][a] for i in gone)) for a in ('thumb', 'pointer')]
    if gone and gone[0] > 90: h['letting go: skin through the edge, first eight frames, mm'] = [r3(k[i]['through_plate']) for i in gone[:8]]
    h['sliding while held, mm'] = r3(max(np.linalg.norm(np.array(x['pads']) - q0, axis=1).max() for x in held) * 1000)
    h['skin through the record, mm'] = when([x['through_plate'] for x in k], np.argmax); h['other fingers into the record, mm'] = when([x['others_in_record'] for x in k], np.argmax)
    for name in WORLD: h[f'nearest to {name}, mm'] = when([x[name] for x in k], np.argmin)
    h['nearest to the eyes, m'] = when([x['eye'] for x in k], np.argmin)
    for part in ('wrist', 'tip', 'thumb', 'elbow_at'):
        p = np.array([x[part] for x in k]); v = np.diff(p, axis=0) * fps; a = np.diff(v, axis=0) * fps; j = np.diff(a, axis=0) * fps; nm = {'tip': 'pointer tip', 'thumb': 'thumb tip', 'elbow_at': 'elbow'}.get(part, part)
        h[f'{nm} in the picture: top speed m/s, acceleration m/s2, jerk m/s3'] = [when(np.linalg.norm(x, axis=1) * np.array([q['any'] for q in k][:len(x)]), np.argmax) for x in (v, a, j)]
    for a in ('bend', 'side', 'twist', 'elbow', 'lean'): g = [x['angles'][a] for x in k]; gh = [x['angles'][a] for x in held if x['seen']]; g = [x['angles'][a] for x in k if x['seen']]; h[f'{"wrist " if a in ("bend", "side") else "forearm " if a == "twist" else ""}{a}'] = {'held and in the picture': [r3(min(gh)), r3(max(gh))], 'in the picture': [r3(min(g)), r3(max(g))]}
    turn = lambda b: np.degrees([2 * math.acos(min(1, abs(np.dot(k[i][ 'turn'][b], k[i + 1]['turn'][b])))) for i in range(len(k) - 1)]) * fps
    h['fastest turning, degrees/s'] = {b: when(turn(b) * np.array([q['any'] for q in k][:-1]), np.argmax) for b in ('hand', 'fore', 'f11', 'f21', 'f31')}; rep[s] = h
rep['nearest the two hands come, mm'] = when([r['between_hands'] for r in rows], np.argmin)
seen0 = next(i for i, r in enumerate(rows) if seen(ring @ mat(fr[i]['record']['q']).T + np.array(fr[i]['record']['p'])) > 0); rep['record']['enters the picture, s'] = rows[seen0]['t']
for s in raw: q = [i for i, r in enumerate(rows) if r[s]['any']]; rep[s]['any part of the arm in the picture, s'] = [rows[q[0]]['t'], rows[q[-1]]['t']]
json.dump({'summary': rep, 'rows': [{'t': r['t'], 'record_height_mm': round(r['record_y'] * 1000, 3), 'tilt': round(r['tilt'], 3), **{s: {'held': r[s]['held'], 'thumb_mm': round(r[s]['gap']['thumb'], 3), 'pointer_mm': round(r[s]['gap']['pointer'], 3), 'through_mm': round(r[s]['through_plate'], 3), 'wrist': [round(c, 5) for c in r[s]['wrist']]} for s in raw}} for r in rows]}, open(OUT, 'w'), indent=1)
print(json.dumps(rep, indent=1))

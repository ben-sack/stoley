#!/usr/bin/env python3
"""Floor plan options for After Hours: one description, used for the drawings, the clearance checks and the massing renders.

  $AH_ASSETS/venv/bin/python docs/after-hours/plans/plan.py        writes option-{a,b,c}.svg, layout.json, checks.md; exits 1 on a failure

Metres, plan axes as in Blender: x to the right, y away from the arrival camera. Runtime z is -y.
No GPU. Boxes and prisms only: this tests space and sightlines, not looks."""
import json, math, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
IN = .0254
PLAY = (78 * IN, 39 * IN)              # 7 ft playing surface, cushion nose to cushion nose
OUTER, BED, RAIL_TOP = (2.36, 1.37), .76, .813
CUE, SWING = 58 * IN, 6 * IN           # standard cue, back swing allowance
NEED = CUE + SWING                     # clear space wanted on every side of the playing surface, in any direction
ROUTE, CAM_GAP = .90, .25              # walking width; smallest gap between a camera path and any object
H, WT = 2.8, .22

# ------------------------------------------------------------------ shapes
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def disc(x, y, r, n=16): return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def turned(x, y, w, d, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(x + a * c - b * s, y + a * s + b * c) for a, b in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
def solid(id, poly, z1, kind, label='', z0=0., at=None): return dict(id=id, poly=[tuple(p) for p in poly], z0=z0, z1=z1, kind=kind, label=label, at=at)
def wall(id, x0, y0, x1, y1, z0=0.): return solid(id, rect(x0, y0, x1, y1), H, 'wall', z0=z0)

# The corner as built, measured from the Blender scene at bdbc7db. The front right (booth, posters) is new and the same in every option.
CORNER = [
    wall('back_wall', -2.6, 2.0, 1.32, 2.22), wall('left_wall', -2.6, -4.1, -2.4, 2.0), wall('front_wall', -2.6, -4.2, 4.7, -4.0),
    wall('right_wall', 4.5, -4.0, 4.7, 2.22), wall('header', 1.32, 2.0, 2.8, 2.22, z0=2.38),
    solid('speaker_l', turned(-1.70, 1.70, .40, .33, 9), .94, 'built'), solid('speaker_r', turned(.72, 1.70, .40, .33, -9), .94, 'built'),
    solid('cabinet', rect(-1.35, 1.47, .35, 1.95), .90, 'built', 'records + turntable'),
    solid('chair', disc(1.187, .54, .61), .87, 'built', 'chair'), solid('side_table', disc(.914, 1.048, .17), .66, 'built'),
    solid('lamp_pole', disc(1.60, 1.38, .02), 1.36, 'built'), solid('lamp_base', disc(1.60, 1.38, .137), .03, 'built'), solid('lamp_shade', disc(1.60, 1.38, .217), 1.55, 'shade', z0=1.27), solid('plant', disc(-2.05, .91, .34), .88, 'built'),
    solid('dj_booth', rect(3.0, -1.6, 3.7, .1), 1.0, 'later', 'DJ booth', at=(3.35, -.75, 90)),
    solid('posters', rect(4.45, .55, 4.5, 2.05), 2.0, 'later', 'posters', z0=1.0, at=(4.30, 1.3, 90)),
]
RUG = (.05, .12, 2.68, 1.94, -3)

# What stands in the room today, for walking about freely: option A and the corner without the pieces that are not modelled yet, and with the
# pieces that were modelled to other sizes. Written to lib/after-hours/free/room.json, which is the only map the site walks on.
MISSING = ('dj_booth', 'posters', 'sofa')
# Pieces that are being modelled, by module. Each stands on the map from the moment its file is in scene/modules: before that it would be an
# invisible wall. Outlines from their makers.
AWAITED = {
    'entrance': [solid('entrance_door', rect(-.04, -4.0, 1.14, -3.96), 2.22, 'built'), solid('coats', rect(-1.46, -4.0, -.28, -3.78), 1.72, 'built', z0=.55)],
    'wall_frames': [solid('wall_shelf', rect(-3.2, 2.26, -2.86, 3.10), 2.45, 'lounge'), solid('wall_crate', rect(-3.2, 3.12, -2.78, 3.56), .36, 'lounge'), solid('wall_records', rect(-3.2, 3.62, -2.83, 4.27), .32, 'lounge')],
    'wall_games': [solid('cue_rack', rect(-3.2, 6.056, -3.105, 6.514), 1.8, 'bar'), solid('ledge', rect(-3.2, 6.53, -3.05, 7.06), 1.4, 'bar')],
    'floor_clutter': [solid('crates', rect(-3.2, 5.69, -2.86, 6.04), .83, 'bar'), solid('flight_case', rect(-.62, 8.565, -.04, 8.9), .81, 'bar')],
    'tv_corner': [solid('tv_shelf', rect(-1.66, 2.22, -.64, 2.43), 1.56, 'lounge', z0=1.17)],      # SHELF in tv_corner.py. The rugs are flat; the rest hangs over the stand or above head height
    # SOLIDS in corner_walls.py
    'corner_walls': [solid('umbrellas', rect(1.20, -4.0, 1.44, -3.72), .92, 'built'), solid('bench', rect(1.50, -4.0, 2.46, -3.58), .62, 'built'), solid('guitar_case', rect(2.46, -4.0, 2.94, -3.56), 1.12, 'built'), solid('leaning_shelf', rect(2.96, -4.0, 3.92, -3.46), 2.12, 'built'),
        solid('paper_lamp', rect(4.02, -3.25, 4.36, -2.91), 1.52, 'built'), solid('corner_plant', rect(-2.40, -4.0, -1.72, -3.36), 1.62, 'built'), solid('speaker_boxes', rect(-2.40, -3.30, -1.90, -2.66), 1.42, 'built'), solid('piano', rect(-2.40, -2.52, -1.78, -1.34), .98, 'built'), solid('piano_stool', rect(-1.94, -2.12, -1.56, -1.76), .50, 'built')],
    'sofa': [solid('sofa', rect(-2.95, 4.728, -.95, 5.672), .934, 'lounge', 'sofa')],
}
def modelled(name): return os.path.exists(f'{HERE}/../../../art/after-hours/scene/modules/{name}.py')
TV_AT, TV_W, STAND = (-2.088, 2.535), .672, (1.16, .58, .42)            # PLACE in scene/zones.py; tv.py
def as_built(option):
    s = [x for x in CORNER + option['solids'] if x['id'] not in MISSING + ('tv', 'tv_stand')]
    x, y = TV_AT
    return s + [
        solid('low_table', disc(-.36, -.10, .35), .48, 'built'),        # scene/modules/foreground.py, up to the candle
        solid('tv_stand', rect(x - STAND[0] / 2, y - STAND[1] / 2, x + STAND[0] / 2, y + STAND[1] / 2), STAND[2], 'lounge'),
        solid('tv', rect(x - TV_W / 2, 2.25, x + TV_W / 2, 2.66), .88, 'lounge', z0=STAND[2]),
    ] + [x for m, xs in AWAITED.items() if modelled(m) for x in xs]
# Where the television corner could first be seen from. Closed until it has loaded. free.test.ts checks that it hides all of it
GATE = rect(1.32, 1.80, 4.5, 1.90)
# What can be used, as boxes to point at. `own` are the solids that are part of the thing, so they do not hide it
THINGS = {
    'records': dict(own=('cabinet', 'back_wall'), boxes=[(rect(-1.40, 1.90, .40, 2.0), 1.18, 1.56), (rect(-1.35, 1.47, .35, 1.95), .10, .72)]),   # the ledge with its sleeves; the console
    'turntable': dict(own=('cabinet', 'back_wall'), boxes=[(rect(-.80, 1.50, -.32, 1.89), .72, .92)]),
    'pool': dict(own=('pool_table', 'pool_lamp'), boxes=[(rect(1.69, 4.605, 3.06, 6.965), 0., .84), (rect(2.19, 5.03, 2.56, 6.54), 1.80, 2.12)]),
    'tv': dict(own=('tv', 'tv_stand'), boxes=[(rect(x0 := TV_AT[0] - STAND[0] / 2, 2.245, x0 + STAND[0], 2.825), 0., STAND[2]), (rect(TV_AT[0] - TV_W / 2, 2.25, TV_AT[0] + TV_W / 2, 2.67), STAND[2], .88)]),
}
def posters():
    """Places from scene/modules/posters.py, sizes from its atlas; both stay the only source."""
    src = open(HERE + '/../../../art/after-hours/scene/modules/posters.py').read()
    size = json.load(open(os.path.expanduser(os.environ.get('AH_ASSETS') or '~/Projects/stoley-assets') + '/tex/posters/atlas.json'))
    moulding = float(re.search(r'^MOULDING.*?= ([.\d]+)', src, re.M).group(1)); out = []
    for n, wall, along, z, how in re.findall(r"'(\w+)':\s*\('(far|right)', ([\d.]+), ([\d.]+), [-\d.]+, dict\((.*)\)\),", src):
        w, h = size[n]['size']; edge = 2 * (moulding + float((re.search(r'mat=([.\d]+)', how) or [0, 0])[1])) if 'frame' in how else 0
        out.append(dict(id=n, wall=wall, along=float(along), z=float(z), size=[round(w + edge, 4), round(h + edge, 4)]))
    return out
def write_room():
    num = lambda p: [[round(float(a), 4) for a in q] for q in p]
    room = dict(solids=[dict(id=s['id'], poly=num(s['poly']), z0=s['z0'], z1=s['z1']) for s in as_built(OPTIONS['a'])], gate=num(GATE), walls=dict(far=8.9, right=4.5),
                things={k: dict(own=v['own'], boxes=[dict(poly=num(p), z0=a, z1=b) for p, a, b in v['boxes']]) for k, v in THINGS.items()}, posters=posters())
    json.dump(room, open(HERE + '/../../../lib/after-hours/free/room.json', 'w'), separators=(',', ':'))

def pool(cx, cy, along):
    f = (lambda s: s) if along == 'x' else (lambda s: s[::-1])
    r = lambda s: rect(cx - f(s)[0] / 2, cy - f(s)[1] / 2, cx + f(s)[0] / 2, cy + f(s)[1] / 2)
    return dict(play=r(PLAY), solids=[solid('pool_table', r(OUTER), RAIL_TOP, 'pool', 'pool table', at=(cx, cy, 0 if along == 'x' else 90)),
                                      solid('pool_lamp', r((1.5, .34)), 2.05, 'overhead', z0=1.80)])
def tv(cx, y, face, stand=.52):
    """600 x 470 x 460 mm set (Poly Haven Television_01) on a stand. face is the y direction the screen looks."""
    y0, y1 = (y - .47, y) if face > 0 else (y, y + .47)
    s = y + face * .005
    return [solid('tv_stand', rect(cx - .45, y0 - .01, cx + .45, y1 + .01), stand, 'lounge'),
            solid('tv', rect(cx - .30, y0, cx + .30, y1), stand + .457, 'lounge', 'TV')], dict(c=(cx - .06, s, stand + .25), w=.38, h=.30, n=(0, face))
def bottles(id, x0, y0, x1, y1): return solid(id, rect(x0, y0, x1, y1), 1.92, 'bar', z0=1.60)

OPTIONS = {}
# ------------------------------------------------------------------ A: pool straight ahead
_p = pool(2.375, 5.785, 'y'); _t, _s = tv(-1.95, 2.79, 1)
OPTIONS['a'] = dict(name='Pool ahead', sub='One back room, 7.7 x 6.7 m', bounds=(-3.2, 2.22, 4.5, 8.9), areas=[rect(-3.2, 2.22, 4.5, 8.9)], sizes=[(-.1, 8.68)], pool=_p, screen=_s,
    solids=[wall('far_wall', -3.4, 8.9, 4.7, 9.1), wall('far_left', -3.4, 2.0, -3.2, 8.9), wall('far_right', 4.5, 2.22, 4.7, 8.9), wall('brick_ext', -3.2, 2.0, -2.6, 2.22)]
    + _p['solids'] + _t + [
        solid('sofa', rect(-2.95, 4.728, -.95, 5.672), .934, 'lounge', 'sofa'),     # no story table: it would block the view of the television
        solid('counter', rect(-3.2, 7.10, -.70, 7.65), 1.07, 'bar', 'bar'), solid('back_bar', rect(-3.2, 8.57, -.70, 8.9), .95, 'bar'), bottles('bar_bottles', -3.0, 8.65, -.90, 8.9),
        *[solid(f'stool_{i}', disc(-2.75 + i * .75, 6.80, .18), .75, 'bar') for i in range(3)],
        bottles('far_shelf', 1.9, 8.68, 4.1, 8.9)],
    routes={'to the back room': [(.42, -2.85), (2.35, -.9), (2.35, 2.72)], 'to the TV lounge': [(2.35, 2.72), (2.3, 2.69), (-.22, 2.69), (-.75, 3.30), (-1.9, 3.34)],
            'to the bar': [(-.20, 2.69), (-.20, 6.13), (-2.4, 6.13)], 'behind the bar': [(-.20, 6.13), (-.20, 8.11), (-2.4, 8.11)]},
    cams={'pool': dict(path=[(.42, -2.85), (2.3, -1.0), (2.35, 1.6), (2.375, 3.55)], z=1.62, target=(2.375, 5.9, .78), fov=50, see='pool_table'),
          'lounge': dict(path=[(.42, -2.85), (2.3, -1.0), (2.35, 2.72), (-.10, 2.75), (-.70, 3.50), (-1.95, 3.58)], z=1.10, target=(-2.0, 2.79, .78), fov=42, see='tv'),
          'bar': dict(path=[(.42, -2.85), (2.3, -1.0), (2.35, 2.72), (-.12, 2.72), (-.20, 5.6), (-1.0, 6.10)], z=1.50, target=(-1.95, 7.3, 1.1), fov=48, see='counter')})

# ------------------------------------------------------------------ B: television straight ahead, pool hidden on the left
_p = pool(-1.625, 4.345, 'x'); _t, _s = tv(2.95, 5.99, -1)
OPTIONS['b'] = dict(name='TV lounge ahead', sub='One wide back room, 11.35 x 4.3 m', bounds=(-4.25, 2.22, 7.10, 6.5), areas=[rect(-4.25, 2.22, 7.10, 6.5)], sizes=[(1.0, 6.25)], pool=_p, screen=_s,
    solids=[wall('far_wall', -4.45, 6.5, 7.30, 6.7), wall('far_left', -4.45, 2.0, -4.25, 6.5), wall('far_right', 7.10, 2.0, 7.30, 6.5),
            wall('brick_ext', -4.25, 2.0, -2.6, 2.22), wall('front_ext', 4.7, 2.0, 7.10, 2.22)]
    + _p['solids'] + _t + [
        solid('sofa', rect(1.95, 3.20, 3.95, 4.10), .80, 'lounge', 'sofa'), solid('story_table', rect(2.50, 4.45, 3.40, 4.90), .42, 'lounge', 'story'),
        solid('counter', rect(5.32, 2.22, 5.87, 5.10), 1.07, 'bar', 'bar', at=(5.6, 3.7, 90)), solid('back_bar', rect(6.80, 2.22, 7.10, 5.10), .95, 'bar'), bottles('bar_bottles', 6.88, 2.4, 7.10, 4.9),
        *[solid(f'stool_{i}', disc(5.07, 2.75 + i * .75, .18), .75, 'bar') for i in range(3)]],
    routes={'to the back room': [(.42, -2.85), (2.35, -.9), (2.35, 2.70)], 'to the TV lounge': [(2.35, 2.70), (1.47, 2.70), (1.47, 5.35), (2.9, 5.45)],
            'to the pool table': [(2.35, 2.70), (1.47, 2.70)], 'to the bar': [(2.35, 2.70), (4.42, 2.70), (4.42, 5.75), (6.335, 5.75), (6.335, 3.0)]},
    cams={'pool': dict(path=[(.42, -2.85), (2.3, -1.0), (2.35, 2.65), (1.3, 2.9), (.10, 4.0)], z=1.62, target=(-1.8, 4.345, .78), fov=50, see='pool_table'),
          'lounge': dict(path=[(.42, -2.85), (2.3, -1.0), (2.35, 2.65), (1.47, 2.85), (1.50, 5.25), (2.9, 5.30)], z=1.05, target=(2.89, 5.99, .78), fov=42, see='tv'),
          'bar': dict(path=[(.42, -2.85), (2.3, -1.0), (2.35, 2.65), (4.42, 2.70), (4.42, 4.7)], z=1.50, target=(5.6, 3.7, 1.1), fov=48, see='counter')})

# ------------------------------------------------------------------ C: bar straight ahead, in the space sketched today
_p = pool(-2.72, 4.345, 'x'); _t, _s = tv(6.75, 5.49, -1)
OPTIONS['c'] = dict(name='Bar ahead', sub='Three rooms: pool 5.3 x 4.3 m, bar 4.4 x 3.7 m, lounge 3.4 x 3.8 m', bounds=(-5.35, 2.22, 8.1, 6.5),
    areas=[rect(-5.35, 2.22, -.1, 6.5), rect(.1, 2.22, 4.5, 5.9), rect(4.7, 2.22, 8.1, 6.0)], sizes=[(-5.28, 6.3), (.2, 5.68), (4.8, 5.78)], pool=_p, screen=_s,
    solids=[wall('far_wall_l', -5.55, 6.5, .1, 6.7), wall('far_wall_m', .1, 5.9, 4.7, 6.1), wall('far_wall_r', 4.7, 6.0, 8.3, 6.2), wall('far_left', -5.55, 2.0, -5.35, 6.5),
            wall('brick_ext', -5.35, 2.0, -2.6, 2.22), wall('partition_l', -.1, 3.45, .1, 6.5), wall('partition_r', 4.5, 3.45, 4.7, 6.0),
            wall('front_ext', 4.7, 2.0, 8.1, 2.22), wall('far_right', 8.1, 2.0, 8.3, 6.0)]
    + _p['solids'] + _t + [
        solid('counter', rect(1.25, 4.15, 3.55, 4.70), 1.07, 'bar', 'bar'), solid('back_bar', rect(1.35, 5.62, 3.55, 5.9), .95, 'bar'), bottles('far_shelf', 1.35, 5.68, 3.75, 5.9),
        *[solid(f'stool_{i}', disc(1.65 + i * .75, 3.87, .18), .75, 'bar') for i in range(3)],
        solid('sofa', rect(5.75, 2.30, 7.75, 3.20), .80, 'lounge', 'sofa'), solid('story_table', rect(6.30, 3.55, 7.20, 4.00), .42, 'lounge', 'story')],
    routes={'to the bar': [(.42, -2.85), (2.35, -.9), (2.35, 3.10)], 'to the pool room': [(2.35, 2.85), (.56, 2.85)],
            'to the TV lounge': [(2.35, 2.85), (5.20, 2.85), (5.20, 4.50), (6.7, 4.70)], 'behind the bar': [(2.35, 2.85), (4.03, 2.90), (4.03, 5.16), (2.0, 5.16)]},
    cams={'pool': dict(path=[(.42, -2.85), (2.3, -1.0), (2.35, 2.75), (-.45, 2.86), (-.95, 3.95)], z=1.62, target=(-2.9, 4.345, .78), fov=50, see='pool_table'),
          'lounge': dict(path=[(.42, -2.85), (2.3, -1.0), (2.35, 2.75), (5.05, 2.85), (5.30, 4.2), (6.70, 4.65)], z=1.05, target=(6.69, 5.49, .78), fov=42, see='tv'),
          'bar': dict(path=[(.42, -2.85), (2.3, -1.0), (2.35, 2.75)], z=1.50, target=(2.4, 4.4, 1.1), fov=48, see='counter')})

# ------------------------------------------------------------------ geometry
def seg_dist(a, b, c, d):
    """Smallest distance between segments ab and cd."""
    def cross(o, p, q): return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0: return 0.
    def pt(p, a, b):
        vx, vy = b[0] - a[0], b[1] - a[1]; L = vx * vx + vy * vy
        t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L))
        return math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy)
    return min(pt(a, c, d), pt(b, c, d), pt(c, a, b), pt(d, a, b))
def inside(p, poly):
    r = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0: r = not r
    return r
def edges(poly, closed=True): return list(zip(poly, poly[1:] + poly[:1])) if closed else list(zip(poly, poly[1:]))
def dist(A, B, a_closed=True):
    if inside(A[0], B) or (a_closed and inside(B[0], A)): return 0.
    return min(seg_dist(*e, *f) for e in edges(A, a_closed) for f in edges(B))
def smooth(path, r=.45):
    """The camera path as it would be flown: straight runs with rounded corners."""
    out = [path[0]]
    for a, b, c in zip(path, path[1:], path[2:]):
        la, lc = math.dist(a, b), math.dist(b, c); k = min(r, la / 2, lc / 2)
        p = [b[i] + (a[i] - b[i]) * k / la for i in (0, 1)]; q = [b[i] + (c[i] - b[i]) * k / lc for i in (0, 1)]
        out += [tuple((1 - t) ** 2 * p[i] + 2 * t * (1 - t) * b[i] + t * t * q[i] for i in (0, 1)) for t in np.linspace(0, 1, 9)]
    return out + [path[-1]]
def length(p): return sum(math.dist(a, b) for a, b in edges(p, False))

def cast(o, dirs, solids):
    """First hit of each ray: index of the solid (-1 none) and distance."""
    best = np.full(len(dirs), 1e9); who = np.full(len(dirs), -1)
    for k, s in enumerate(solids):
        P = s['poly']; area = sum(a[0] * b[1] - b[0] * a[1] for a, b in edges(P)); P = P if area > 0 else P[::-1]
        t0 = np.full(len(dirs), 1e-4); t1 = np.full(len(dirs), 1e9)
        planes = [((b[1] - a[1], a[0] - b[0], 0), (b[1] - a[1]) * a[0] + (a[0] - b[0]) * a[1]) for a, b in edges(P)] + [((0, 0, 1), s['z1']), ((0, 0, -1), -s['z0'])]
        for n, d in planes:
            dn = dirs @ np.array(n, float); num = d - np.dot(n, o)
            with np.errstate(divide='ignore', invalid='ignore'): t = num / dn
            t1 = np.where(dn > 1e-12, np.minimum(t1, t), t1); t0 = np.where(dn < -1e-12, np.maximum(t0, t), t0)
            t1 = np.where((abs(dn) <= 1e-12) & (num < 0), -1, t1)
        hit = (t0 < t1) & (t0 < best); best[hit] = t0[hit]; who[hit] = k
    return who, best
def camera(pos, target, fov, aspect, w=480, look=0.):
    f = np.subtract(target, pos).astype(float); D = np.linalg.norm(f); f /= D
    r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r)
    if look: f = np.array(target) + r * look * D * .075 - pos; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r)
    u = np.cross(r, f); h = round(w / aspect); T = math.tan(math.radians(fov / 2))
    X, Y = np.meshgrid((np.arange(w) + .5) / w * 2 - 1, 1 - (np.arange(h) + .5) / h * 2)
    d = f + X[..., None] * r * T * aspect + Y[..., None] * u * T
    return d.reshape(-1, 3), (h, w)
def seen(eye, pts, solids, ignore):
    d = np.array(pts) - eye; who, t = cast(np.array(eye, float), d, [s for s in solids if s['id'] not in ignore])
    return float(np.mean((who < 0) | (t > .999)))

WIDE = dict(pos=(.42, -2.85, 1.50), target=(-.06, 1.60, .95), fov=38); TALL = dict(pos=(.10, -2.85, 1.50), target=(-.42, 1.70, 1.0), fov=50)
GROUPS = {'pool table': ('pool_table',), 'pool lamp': ('pool_lamp',), 'TV': ('tv',), 'sofa': ('sofa',), 'bar': ('counter', 'back_bar', 'bar_bottles', 'far_shelf', 'stool_0', 'stool_1', 'stool_2')}

def check(key, o):
    S = CORNER + o['solids']; res = []; bad = []
    def row(what, got, need, ok): res.append((what, got, need, ok)); bad.append(what) if not ok else None
    # cue room: distance from the playing surface, in every direction, to anything a cue could hit
    block = [s for s in S if s['id'] not in ('pool_table', 'pool_lamp')]
    x0, y0, x1, y1 = o['pool']['play'][0] + o['pool']['play'][2]
    sides = {'left': rect(x0 - 3, y0, x0, y1), 'right': rect(x1, y0, x1 + 3, y1), 'near': rect(x0, y0 - 3, x1, y0), 'far': rect(x0, y1, x1, y1 + 3)}
    for n, strip in sides.items():
        near = [(dist(o['pool']['play'], s['poly']), s['id']) for s in block if dist(strip, s['poly']) == 0 and s['z0'] < 1.2]
        d, who = min(near) if near else (3., 'nothing within 3 m')
        row(f'cue room, {n} side', f'{d:.2f} m to {who}', f'{NEED:.2f} m', d >= NEED - 1e-6)
    d, who = min((dist(o['pool']['play'], s['poly']), s['id']) for s in block if s['z0'] < 1.2)
    row('cue room, any direction', f'{d:.2f} m to {who}', f'{NEED:.2f} m', d >= NEED - 1e-6)
    # walking routes
    for n, p in o['routes'].items():
        d, who = min((dist(p, s['poly'], False), s['id']) for s in S if s['z0'] < 2.0 and s['id'] != 'posters')
        row(f'route {n}', f'{2 * d:.2f} m wide at {who}', f'{ROUTE:.2f} m', 2 * d >= ROUTE - 1e-6)
        c = dist(p, o['pool']['play'], False) - ROUTE / 2 - CUE
        row(f'route {n}, outside the cue space', f'{c:+.2f} m', '0.00 m', c >= -1e-6)
    # cameras
    for n, c in o['cams'].items():
        p = smooth(c['path']); c['flown'] = p
        d, who = min((dist(p, s['poly'], False), s['id']) for s in S if s['z0'] < 2.2)
        row(f'camera to {n}', f'{d:.2f} m to {who}, {length(p):.1f} m long', f'{CAM_GAP:.2f} m', d >= CAM_GAP)
        ray = np.array([np.subtract(c['target'], (*p[-1], c['z']))]); who, t = cast(np.array((*p[-1], c['z'])), ray, S)
        first = S[who[0]]['id'] if who[0] >= 0 and t[0] < 1.2 else 'nothing'
        row(f'camera at {n} faces its subject', first, c['see'], first == c['see'])
    # what the opening shows
    shows = {}
    for vn, (v, asp, look) in {'wide 16:10': (WIDE, 1.6, 0), 'wide 16:9': (WIDE, 16 / 9, 0), 'wide 16:10, looking right': (WIDE, 1.6, 1), 'phone 390 x 844': (TALL, 390 / 844, 0)}.items():
        d, _ = camera(v['pos'], v['target'], v['fov'], asp, look=look); who, t = cast(np.array(v['pos']), d, S)
        ids = np.array([s['id'] for s in S] + ['floor or ceiling'])[who]; y = v['pos'][1] + d[:, 1] * t
        far = {s['id'] for s in o['solids']}
        z = np.where(d[:, 2] < 0, (0 - v['pos'][2]) / np.where(d[:, 2] < 0, d[:, 2], -1), (H - v['pos'][2]) / np.where(d[:, 2] > 0, d[:, 2], 1)); yf = v['pos'][1] + d[:, 1] * z
        shows[vn] = {'back room': float(np.mean(np.isin(ids, list(far)) | ((who < 0) & (yf > 2.22)))), **{g: float(np.mean(np.isin(ids, m))) for g, m in GROUPS.items()},
                     'booth or posters': float(np.mean(np.isin(ids, ('dj_booth', 'posters'))))}
    # sightlines out of the listening corner
    px, py = np.meshgrid(np.linspace(x0, x1, 9), np.linspace(y0, y1, 9)); top = [(a, b, RAIL_TOP + .01) for a, b in zip(px.ravel(), py.ravel())]
    s = o['screen']; scr = [(s['c'][0] + a * s['w'] / 2, s['c'][1], s['c'][2] + b * s['h'] / 2) for a in np.linspace(-1, 1, 7) for b in np.linspace(-1, 1, 7)]
    sight = {}
    for n, e in {'standing at the arrival point, free to turn': WIDE['pos'], 'sitting in the chair': (1.19, .54, 1.12), 'standing on the rug': (.05, -.12, 1.60)}.items():
        front = (e[1] - s['c'][1]) * s['n'][1] > 0
        sight[n] = {'pool table top': seen(e, top, S, ('pool_table', 'chair') if 'chair' in n else ('pool_table',)), 'TV screen': seen(e, scr, S, ('tv', 'chair') if 'chair' in n else ('tv',)) if front else 0.}
    return res, bad, shows, sight

# ------------------------------------------------------------------ drawing
PX = 78; FILL = dict(built='#d9cbb8', later='#e7e2f2', pool='#7fa58a', lounge='#e3b98f', bar='#cdb18a', overhead='none', shade='#f3dfa8')
def draw(key, o):
    X0, X1, Y0, Y1 = -5.75, 8.5, -4.35, 9.2; W, HH = (X1 - X0) * PX, (Y1 - Y0) * PX; top = 70; foot = 96
    X = lambda x: round((x - X0) * PX, 1); Y = lambda y: round(top + (Y1 - y) * PX, 1)
    pts = lambda P: ' '.join(f'{X(a)},{Y(b)}' for a, b in P); e = []
    a = e.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {HH + top + foot:.0f}" width="{W:.0f}" height="{HH + top + foot:.0f}" font-family="Helvetica, Arial, sans-serif" font-size="13" fill="#2a2520">')
    a(f'<title>Option {key.upper()}: {o["name"]}</title><rect width="100%" height="100%" fill="#fff"/>')
    a(f'<text x="24" y="34" font-size="24" font-weight="700">Option {key.upper()}: {o["name"]}</text><text x="24" y="56" font-size="14" fill="#6b625a">{o["sub"]}. Scale 1 m grid.</text>')
    a('<g stroke="#efebe6" stroke-width="1">' + ''.join(f'<path d="M{X(i)} {Y(Y0)}V{Y(Y1)}"/>' for i in range(-5, 9)) + ''.join(f'<path d="M{X(X0)} {Y(j)}H{X(X1)}"/>' for j in range(-4, 10)) + '</g>')
    for r in [rect(-2.4, -4, 4.5, 2.22)] + o['areas']: a(f'<polygon points="{pts(r)}" fill="#faf6f0"/>')
    # what the arrival camera sees at 16:10, against the walls only
    S = CORNER + o['solids']; tall = [s for s in S if s['kind'] == 'wall' and s['z0'] == 0]; f = np.subtract(WIDE['target'], WIDE['pos']); mid = math.atan2(f[0], f[1]); half = math.atan(math.tan(math.radians(19)) * 1.6)
    ang = np.linspace(mid - half, mid + half, 240); d = np.stack([np.sin(ang), np.cos(ang), 0 * ang], 1); _, t = cast(np.array(WIDE['pos']), d, tall)
    a(f'<polygon points="{pts([WIDE["pos"][:2]] + [(WIDE["pos"][0] + v[0] * q, WIDE["pos"][1] + v[1] * q) for v, q in zip(d, t)])}" fill="#ffd76a" fill-opacity=".30"/>')
    a(f'<polygon points="{pts(turned(*RUG))}" fill="none" stroke="#b9a48c" stroke-dasharray="2 3"/>')
    # cue space
    x0, y0, x1, y1 = o['pool']['play'][0] + o['pool']['play'][2]
    for c, st in ((NEED, '#2f7d4f'),): a(f'<rect x="{X(x0 - c)}" y="{Y(y1 + c)}" width="{(x1 - x0 + 2 * c) * PX:.1f}" height="{(y1 - y0 + 2 * c) * PX:.1f}" rx="{c * PX:.1f}" fill="#2f7d4f" fill-opacity=".07" stroke="{st}" stroke-width="1.6" stroke-dasharray="7 5"/>')
    for p in o['routes'].values(): a(f'<polyline points="{pts(p)}" fill="none" stroke="#5b8def" stroke-opacity=".20" stroke-width="{ROUTE * PX:.1f}" stroke-linejoin="round" stroke-linecap="round"/>')
    for s in S:
        if s['kind'] == 'wall': a(f'<polygon points="{pts(s["poly"])}" ' + ('fill="#3b332c"/>' if s['z0'] == 0 else 'fill="none" stroke="#3b332c" stroke-dasharray="4 3"/>'))
        elif s['z0'] > 1.2 and s['kind'] != 'shade': a(f'<polygon points="{pts(s["poly"])}" fill="none" stroke="#7a6a58" stroke-width="1" stroke-dasharray="3 2"/>')
        else: a(f'<polygon points="{pts(s["poly"])}" fill="{FILL[s["kind"]]}" stroke="#5a4f45" stroke-width="1.2"/>')
    a(f'<polygon points="{pts(o["pool"]["play"])}" fill="#2f7d4f"/>')
    s = o['screen']; a(f'<path d="M{X(s["c"][0] - s["w"] / 2)} {Y(s["c"][1])}H{X(s["c"][0] + s["w"] / 2)}" stroke="#1769d2" stroke-width="5"/>')
    for n, c in o['cams'].items():
        p = c['flown']; a(f'<polyline points="{pts(p)}" fill="none" stroke="#c2412d" stroke-width="2" stroke-dasharray="1 5" stroke-linecap="round"/>')
        u = np.subtract(c['target'][:2], p[-1]); u = u / np.linalg.norm(u); v = np.array((-u[1], u[0])); q = np.array(p[-1])
        a(f'<polygon points="{pts([tuple(q + u * .16), tuple(q - u * .08 + v * .10), tuple(q - u * .08 - v * .10)])}" fill="#c2412d"/>')
    a(f'<circle cx="{X(.42)}" cy="{Y(-2.85)}" r="7" fill="#c2412d"/><text x="{X(.42) + 13}" y="{Y(-2.85) + 5}">arrival camera</text>')
    for s in S:
        if s['label']:
            cx, cy, r = s['at'] or (*np.mean(s['poly'], 0), 0); w = s['id'] == 'pool_table'
            a(f'<text transform="translate({X(cx)} {Y(cy) + (0 if r else 4.5)}) rotate({-r})" text-anchor="middle"' + (' dy="4.5"' if r else '') + (' fill="#fff" font-weight="700"' if w else '') + f'>{s["label"]}</text>')
    # dimensions
    def dim(p, q, text, off=0):
        (ax, ay), (bx, by) = p, q; v = ax == bx
        a(f'<path d="M{X(ax)} {Y(ay)}L{X(bx)} {Y(by)}" stroke="#2f7d4f" stroke-width="1.2"/>' + ''.join(f'<path d="M{X(i) - (4 if v else 0)} {Y(j) - (0 if v else 4)}{"h8" if v else "v8"}" stroke="#2f7d4f" stroke-width="1.2"/>' for i, j in (p, q)))
        a(f'<text x="{(X(ax) + X(bx)) / 2 + (7 if v else 0)}" y="{(Y(ay) + Y(by)) / 2 + (4 if v else -6)}" fill="#1f5c39" font-size="12" ' + ('' if v else 'text-anchor="middle"') + f'>{text}</text>')
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    dim((x0, cy), (x0 - NEED, cy), f'{NEED:.2f}'); dim((x1, cy), (x1 + NEED, cy), f'{NEED:.2f}'); dim((cx + .25, y1), (cx + .25, y1 + NEED), f'{NEED:.2f}'); dim((cx + .25, y0), (cx + .25, y0 - NEED), f'{NEED:.2f}')
    for r, (lx, ly) in zip(o['areas'], o['sizes']): a(f'<text x="{X(lx)}" y="{Y(ly)}" fill="#6b625a" font-size="12">{r[1][0] - r[0][0] + 1e-6:.1f} x {r[2][1] - r[0][1] + 1e-6:.1f} m</text>')
    a(f'<text x="{X(-2.4) + 8}" y="{Y(-4) - 10}" fill="#6b625a" font-size="12">Listening corner, as built</text>')
    a(f'<text x="{X(3.0)}" y="{Y(1.78)}" fill="#6b625a" font-size="12">opening 3.18 m</text>')
    # legend
    y = top + HH + 22; items = [('<rect width="26" height="14" fill="#ffd76a" fill-opacity=".45"/>', 'seen on arrival (16:10)'), ('<rect width="26" height="14" fill="#5b8def" fill-opacity=".25"/>', 'walking route, 0.9 m wide'),
        ('<path d="M0 7H26" stroke="#c2412d" stroke-width="2" stroke-dasharray="1 5" stroke-linecap="round"/>', 'camera path and end view'), ('<rect width="26" height="14" fill="#2f7d4f" fill-opacity=".07" stroke="#2f7d4f" stroke-dasharray="7 5"/>', f'cue space, {NEED:.2f} m past the cushions'),
        ('<path d="M0 7H26" stroke="#1769d2" stroke-width="5"/>', 'TV screen'), ('<rect width="26" height="14" fill="#e7e2f2" stroke="#5a4f45"/>', 'later zone, space reserved')]
    for i, (g, t) in enumerate(items): a(f'<g transform="translate({24 + (i % 3) * 270} {y + (i // 3) * 26})">{g}<text x="36" y="12">{t}</text></g>')
    a(f'<g transform="translate({W - 3 * PX - 24:.0f} {y + 12})"><path d="M0 0H{3 * PX}M0 -5v10M{PX} -5v10M{2 * PX} -5v10M{3 * PX} -5v10" stroke="#2a2520" stroke-width="1.6"/><text x="0" y="22">0</text><text x="{3 * PX}" y="22" text-anchor="end">3 m</text></g></svg>')
    open(f'{HERE}/option-{key}.svg', 'w').write('\n'.join(e) + '\n')

if __name__ == '__main__':
    md = ['# Floor plan checks', '', 'Written by `plan.py`. Do not edit.', '', f'Table: 7 ft, playing surface {PLAY[0]:.2f} x {PLAY[1]:.2f} m, outside {OUTER[0]} x {OUTER[1]} m. Cue {CUE:.3f} m plus {SWING:.3f} m of back swing gives {NEED:.3f} m.', '']
    fails = {}; table = {}
    for k, o in OPTIONS.items():
        res, bad, shows, sight = check(k, o); fails[k] = bad; draw(k, o)
        area = sum((r[2][0] - r[0][0]) * (r[2][1] - r[0][1]) for r in o['areas'])
        md += [f'## Option {k.upper()}: {o["name"]}', '', f'New floor area {area:.1f} m2. {len(res) - len(bad)} of {len(res)} checks pass.', '', '| Check | Found | Needed | |', '|---|---|---|---|']
        md += [f'| {w} | {g} | {n} | {"pass" if ok else "**FAIL**"} |' for w, g, n, ok in res]
        cols = list(next(iter(shows.values())))
        md += ['', 'Share of the arrival picture:', '', '| View | ' + ' | '.join(cols) + ' |', '|---' * (len(cols) + 1) + '|'] + [f'| {v} | ' + ' | '.join(f'{100 * c[x]:.1f}%' for x in cols) + ' |' for v, c in shows.items()]
        md += ['', 'How much of it can be seen from the listening corner:', '', '| From | Pool table top | TV screen |', '|---|---|---|'] + [f'| {n} | {100 * v["pool table top"]:.0f}% | {100 * v["TV screen"]:.0f}% |' for n, v in sight.items()] + ['']
    open(HERE + '/checks.md', 'w').write('\n'.join(md))
    json.dump({k: dict(name=o['name'], solids=o['solids'], areas=o['areas'], screen=o['screen'], play=o['pool']['play'], cams={n: dict(pos=(*c['path'][-1], c['z']), target=c['target'], fov=c['fov']) for n, c in o['cams'].items()}) for k, o in OPTIONS.items()}, open(HERE + '/layout.json', 'w'), indent=1)
    write_room()
    print('\n'.join(md)); print('FAILED:' if any(fails.values()) else 'all checks pass', {k: v for k, v in fails.items() if v} or '')
    sys.exit(any(map(bool, fails.values())))

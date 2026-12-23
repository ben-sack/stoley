"""Clutter on the floor of the back room: a worn flat-woven rug in the empty middle, two crates by the cue rack, and a flight case with a crate of
empties between the back bar and the posters. Places keep clear of the cue space and the routes in docs/after-hours/plans/plan.py.
A standing table with drinks did not fit: see the report in reviews/clutter-games."""
from ..games_kit import *

GROUP = 'games'
PREVIEW = dict(angle=(-20, 24))
RUG = (.45, 4.28, 1.70, 2.45, 4)                       # middle, width, length, turn in degrees. Stays right of x -0.55: the lounge's rugs lie left of -0.6
CRATES = (-3.02, 5.865, .30, .33)                      # middle, depth (x), width (y): two of them, by the wall
CASE = (-.33, 8.735, .56, .30, .46)                    # middle, width, depth, height

def rug(g):
    """A sheet with waves of a few millimetres and one turned corner. Edge strips close it to the floor."""
    x, y, w, l, t = RUG; m = at(x, y, 0, math.radians(t)); n, k = 10, 14
    def pt(i, j):
        u, v = i / n, j / k; z = .007 + .0025 * math.sin(u * 7 + 1.3 * math.sin(v * 5)) * math.sin(v * 9 + u * 2); c = max(0, 1 - math.hypot((1 - u) * w, (1 - v) * l) / .16); dx = .006 * math.sin(v * 11) * (2 * u - 1)
        return m @ Vector(((u - .5) * w + dx - .045 * c, (v - .5) * l - .045 * c, z + .030 * c * c))
    P = [[pt(i, j) for i in range(n + 1)] for j in range(k + 1)]
    for j in range(k):
        for i in range(n): g.face([P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]], [cell('g_rug', a / n, b / k) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))], lambda c: (0, 0, 1))
    rim = [P[0][i] for i in range(n + 1)] + [P[j][n] for j in range(1, k + 1)] + [P[k][i] for i in range(n - 1, -1, -1)] + [P[j][0] for j in range(k - 1, -1, -1)]; mid = Vector((x, y, 0))
    for a, b in zip(rim, rim[1:]): g.face([a, b, Vector((b.x, b.y, 0)), Vector((a.x, a.y, 0))], [cell('g_dark')] * 4, lambda c: Vector((c.x, c.y, 0)) - mid)
    for v, j in ((0, 0), (1, k)):                                             # fringe, in tufts
        for i in range(46):
            if rng.random() < .16: continue
            u = (i + .5) / 46; s = 1 if v else -1; b = m @ Vector(((u - .5) * w, (v - .5) * l, .006)); e = m @ Vector(((u - .5) * w + rng.uniform(-.016, .016), (v - .5) * l + s * rng.uniform(.030, .058), .002)); r = m.to_3x3() @ Vector((.0085, 0, 0)); g.face([b - r, b + r, e + r * .5, e - r * .5], [cell('g_fringe')] * 4, lambda c: (0, 0, 1))

def crate(g, m, w, d, h, tex):
    """Open wooden crate: slats on corner posts, a floor, and a hand hole in both short ends (a lower top slat)."""
    t = .009; n = 3; s = h / n; uv = dict(full=True)
    for i in range(n):
        z = s * (i + .5); k = s - .012
        for sy in (-1, 1): block(g, (w, t, k), m @ at(0, sy * (d / 2 - t / 2), z, ry=rng.uniform(-.004, .004)), tex, **uv)
        for sx in (-1, 1): block(g, (d - 2 * t, t, k * (1 if i < n - 1 else .62)), m @ at(sx * (w / 2 - t / 2), 0, z - (0 if i < n - 1 else k * .19), math.pi / 2), tex, **uv)
    for sx in (-1, 1):
        for sy in (-1, 1): block(g, (.022, .022, h - .004), m @ at(sx * (w / 2 - t - .011), sy * (d / 2 - t - .011), h / 2), tex)
    block(g, (w - 2 * t, d - 2 * t, .008), m @ at(0, 0, .012), tex, full=True, skip=('-z',))

def empties(p, m, w, d, z, kinds, n):
    nx, ny = n
    for i, k in enumerate(kinds):
        if k: q = m @ Vector((((i % nx + .5) / nx - .5) * (w - .05), ((i // nx + .5) / ny - .5) * (d - .05), 0)); bottle(p, q.x, q.y, z, k, i * 5 % bar.LABELS, rng.uniform(0, 6), 10)

def flight_case(g):
    x, y, w, d, h = CASE; m = at(x, y, 0, math.radians(1.5)); z0 = .035
    block(g, (w, d, h - z0), m @ at(0, 0, z0 + (h - z0) / 2), 'g_case', .004, full=True, skip=('-z',)); e = .012
    for sx in (-1, 1):
        for sy in (-1, 1): block(g, (.026, .026, h - z0 + .002), m @ at(sx * (w / 2 - e + .0015), sy * (d / 2 - e + .0015), z0 + (h - z0) / 2), 'g_alu')
    for z in (z0 + .012, h - .012, h - .130, h - .148):
        for sy in (-1, 1): block(g, (w, .024 if z > h - .02 or z < z0 + .02 else .005, .024 if z > h - .02 or z < z0 + .02 else .015), m @ at(0, sy * (d / 2 - (e if z > h - .02 or z < z0 + .02 else 0) + .0012), z), 'g_alu')
        for sx in (-1, 1): block(g, (.024 if z > h - .02 or z < z0 + .02 else .005, d, .024 if z > h - .02 or z < z0 + .02 else .015), m @ at(sx * (w / 2 - (e if z > h - .02 or z < z0 + .02 else 0) + .0012), 0, z), 'g_alu')
    for sx in (-1, 1):
        for sy in (-1, 1): revolve(g, [(.022, 0), (.022, .018), (.012, .030), (.012, .036)], m @ at(sx * (w / 2 - .05), sy * (d / 2 - .045), 0), 'g_dark', 10); [block(g, (.036, .036, .036), m @ at(sx * (w / 2 - .0155), sy * (d / 2 - .0155), z), 'g_steel', .009) for z in (z0 + .0165, h - .0165)]
        block(g, (.085, .006, .10), m @ at(sx * .15, -d / 2 - .002, h - .139), 'g_steel', .003); block(g, (.030, .012, .050), m @ at(sx * .15, -d / 2 - .008, h - .139), 'g_alu', .004)
    for i, a, b, t, r, o in ((2, -.20, .16, 12, .080, 1), (9, -.05, .11, -6, .075, 0), (0, .07, .20, 8, .070, 1), (17, .19, .14, -15, .075, 1), (12, -.12, .23, 20, .060, 1)):
        q = m @ at(a, -d / 2, z0 + b, ry=math.radians(t)); disc(g, q, r / 2, f'g_sticker_{i}', .0014) if o else flat(g, q, r, r, f'g_sticker_{i}', .0012)
    return m

def build():
    P, B, _ = materials(); g = Geo(); p = Geo(); rug(g)
    x, y, d, w = CRATES; a = at(x, y, 0, math.pi / 2 + .03); b = at(x - .004, y + .004, .268, math.pi / 2 - .07); crate(g, a, w, d, .262, 'g_crate_1'); crate(g, b, w - .01, d - .01, .235, 'g_crate_2')
    empties(p, b, w, d, .268 + .017, ('burgundy_dark', None, 'whisky_amber', 'burgundy_red', None, 'gin_clear'), (3, 2))
    flight_case(g); c = at(CASE[0] + .09, CASE[1] + .005, CASE[4] + .002, .10); crate(g, c, .34, .25, .20, 'g_crate_0'); empties(p, c, .34, .25, CASE[4] + .019, ('gin_teal', 'burgundy_dark', None, 'slim_red', 'bourbon_cork', 'vermouth_green'), (3, 2))
    g.make('floor_clutter', [P]); p.make('floor_empties', [B])

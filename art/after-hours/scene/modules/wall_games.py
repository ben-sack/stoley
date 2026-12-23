"""The left plaster wall of the back room from the cue rack to the back bar (plan y 6.0 to 8.55): cues, a chalkboard over a narrow ledge, and
above the counter Stoley's name in neon with years of snapshots, stubs and stickers round it.

The neon follows the middle lines of the brush strokes in public/logo.png (neon_stoley.json, written by trace_neon.py). Each stroke is one
glass tube. It hangs high because the pendant over the counter would cover anything lower for everybody in the middle of the room.
Its light on the plaster is baked, and the plaster belongs to `beyond`: a change here means baking `beyond` as well."""
from ..games_kit import *

GROUP = 'games'
PREVIEW = dict(angle=(62, 8))
RACK = (6.07, 6.50)                                    # y of its two sides
LEDGE, LEDGE_Z, LEDGE_D = (6.53, 7.06), 1.06, .15
NEON = (7.45, 2.085, 1.00, .045)                       # left end, lowest point, width, how far the tube stands off the wall
TUBE = .0062

def cue(g, foot, top, tex, r0=.0065, r1=.0145):
    """From butt to tip, with the pool table's own cue drawing."""
    a, b = Vector(foot), Vector(top); d = (b - a).normalized(); u = d.orthogonal().normalized(); v = d.cross(u); L = 1.47; rows = []
    for t in (0, .02, .25, .47, .75, .978, 1): r = (r1 + (r0 - r1) * t) * (.8 if t == 0 else .9 if t == 1 else 1); rows.append((t, [a + d * L * t + (u * math.cos(k * math.pi / 4) + v * math.sin(k * math.pi / 4)) * r for k in range(8)]))
    for (t0, p), (t1, q) in zip(rows, rows[1:]):
        c = a + d * L * (t0 + t1) / 2
        for k in range(8): l = (k + 1) % 8; g.face([p[k], p[l], q[l], q[k]], [cell(tex, 1 - t0, k / 8), cell(tex, 1 - t0, (k + 1) / 8), cell(tex, 1 - t1, (k + 1) / 8), cell(tex, 1 - t1, k / 8)], lambda x, c=c: x - c)
    for t, p in (rows[0], rows[-1]): g.face(p, [cell(tex, .995 if t == 0 else .003, .5)] * 8, lambda x, s=1 if t else -1: d * s)

def cue_rack(g, p):
    y0, y1 = RACK; mid = (y0 + y1) / 2; n = y1 - y0 - .028; slots = [y0 + .065 + i * (y1 - y0 - .13) / 4 for i in range(5)]; along = math.pi / 2
    for i, y in enumerate((y0, y1)): plank(g, at(WALL + .015, y, 1.01, ry=along), 1.54, .028, .03, i)
    plank(g, at(WALL + .0475, mid, .2875, along), n, .095, .035, 0); plank(g, at(WALL + .089, mid, .3175, along), n, .012, .035, 1); plank(g, at(WALL + .008, mid, 1.55, along), n, .016, .10, 1)
    for i, y in enumerate(slots):                                             # sprung brass clips
        for s in (-1, 1): block(p, (.030, .003, .016), at(WALL + .030, y + s * .0125, 1.55, s * .10), 'brass')
        if i == 3: continue                                                   # somebody has it, or lost it
        cue(g, (WALL + .052, y + rng.uniform(-.006, .006), .3055), (WALL + .036, y, .3055 + 1.47), f'g_cue_{i % 3}')
    # the triangle on its nail
    m = on_wall(mid + .015, 2.02, .014, 4); r = .165; P = [m @ Vector((r * math.sin(a), 0, r * math.cos(a) - .02)) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]; ring = []
    for i in range(3):
        a, b, c = P[i - 1], P[i], P[(i + 1) % 3]; ring += [b + (a - b) * .14, b + (a - b) * .04 + (c - b) * .04, b + (c - b) * .14]
    pipe(g, ring, .011, 'g_triangle', 6, closed=True); pipe(g, [m @ Vector((0, .013, r - .038)), m @ Vector((0, -.020, r - .034))], .003, 'g_steel', 5)

def ledge(g, p, c):
    y0, y1 = LEDGE; z = LEDGE_Z; plank(g, at(WALL + LEDGE_D / 2, (y0 + y1) / 2, z - .014, math.pi / 2), y1 - y0, LEDGE_D, .028, 0, .004)
    for y in (y0 + .07, y1 - .07): block(p, (.115, .018, .004), at(WALL + .058, y, z - .030), 'steel_dark'); block(p, (.004, .018, .11), at(WALL + .002, y, z - .083), 'steel_dark'); pipe(p, [(WALL + .105, y, z - .032), (WALL + .004, y, z - .130)], .0045, 'steel_dark', 5)
    for x, y, k, n, t in ((.060, 6.585, 'bitters_dark', 4, 1.2), (.100, 6.640, 'gin_teal', 8, 1.9), (.055, 6.945, 'slim_gold', 2, 1.3), (.085, 7.010, 'bitters_dark', 12, 2.2)): bottle(p, WALL + x, y, z, k, n, t, 12)
    for i, (x, y, t) in enumerate(((.088, 6.728, .3), (.062, 6.862, -.5), (.112, 6.790, .9), (.105, 6.905, .2))): block(g, (.092, .092, .003), at(WALL + x, y, z + .0016 + .0031 * (i % 2), t), f'g_coaster_{i}', full=True, skip=('-z',))
    # last orders: a finger of whisky, an empty pint with its foam dried on, a tall one pushed back
    barware.glass(c, 'rocks', WALL + .088, 6.728, z + .0035, 22); barware.drink(p, WALL + .088, 6.728, z + .0035, .0350, .0360, .024, .0145, 'whisky')
    barware.glass(c, 'pint', WALL + .062, 6.862, z + .0065, 20); barware.drink(p, WALL + .062, 6.862, z + .0065, .0290, .0305, .024, .012, 'beer', .003); barware.glass(c, 'high', WALL + .038, 6.785, z, 18)
    napkin(g, at(WALL + .098, 6.800, z + .005, .7)); block(g, (.022, .022, .019), at(WALL + .032, 6.700, z + .0095, .5), 'g_blue', .003)
def napkin(g, m, n=8, s=.062):
    """Paper crushed in a fist and let go."""
    def pt(i, j):
        u, v = i / n * 2 - 1, j / n * 2 - 1; r = max(abs(u), abs(v)); return m @ Vector((u * s * (.62 + .10 * math.sin(j * 2.3)), v * s * (.55 + .12 * math.cos(i * 1.9)), max(0, .030 * (1 - r ** 2) + (.0 if r > .95 else rng.uniform(-.006, .014)))))
    P = [[pt(i, j) for i in range(n + 1)] for j in range(n + 1)]
    for j in range(n):
        for i in range(n):
            for t in (((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 1), (0, 1))): g.face([P[j + b][i + a] for a, b in t], [cell('g_napkin', .1 + .8 * (i + a) / n, .1 + .8 * (j + b) / n) for a, b in t], lambda c: (0, 0, 1)); g.face([P[j + b][i + a] - Vector((0, 0, .0006)) for a, b in t], [cell('g_napkin')] * 3, lambda c: (0, 0, -1))

def chalkboard(g):
    m = on_wall(6.80, 1.665, .012, -1.4); w, h, f = .47, .57, .030; flat(g, m, w, h, 'g_chalk', .002)
    for i, (a, b, l, up) in enumerate(((0, h / 2 + f / 2, w + 2 * f, 0), (0, -h / 2 - f / 2, w + 2 * f, 0), (-w / 2 - f / 2, 0, h, 1), (w / 2 + f / 2, 0, h, 1))): plank(g, m @ at(a, -.003, b, ry=math.pi / 2 * up), l, .022, f, i % 2)
    plank(g, m @ at(0, -.026, -h / 2 - f / 2 - .008), w, .030, .008, 1)
    for x, t in ((-.10, .1), (-.03, -.25), (.12, .05)): pipe(g, [m @ Vector((x, -.028, -h / 2 - f / 2 + .0008)), m @ Vector((x + .045, -.028 + t * .03, -h / 2 - f / 2 + .0008))], .0048, 'g_napkin', 6)
    block(g, (.095, .024, .030), m @ at(.19, -.027, -h / 2 - f / 2 + .011), 'g_dark', .003)

LOGO = json.load(open(HERE + '/neon_stoley.json'))
def tube(g, s, n=10):
    """A lit tube. Its colour follows how far the glass is turned to the room: see glow.png."""
    rows = []
    for i, p in enumerate(s):
        d = (s[min(i + 1, len(s) - 1)] - s[max(i - 1, 0)]).normalized(); x = Vector((1, 0, 0)); x = (x - d * x.dot(d)).normalized(); y = d.cross(x); rows.append([(p + (x * math.cos(a) + y * math.sin(a)) * TUBE, max(0, math.cos(a))) for a in (2 * math.pi * k / n for k in range(n))])
    for a, b, p, q in zip(rows, rows[1:], s, s[1:]):
        for k in range(n): l = (k + 1) % n; g.face([v[0] for v in (a[k], a[l], b[l], b[k])], [cell('g_tube', .04 + .92 * v[1], .5) for v in (a[k], a[l], b[l], b[k])], lambda c, o=(p + q) / 2: c - o)
def lamp_patch(at_, size, power, turn):
    l = bpy.data.lights.new('L_neon', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = (1, .075, .025); o = link(bpy.data.objects.new('L_neon', l)); o.location = at_; o.rotation_euler = (0, turn, 0); o.visible_camera = False
def neon(g, p):
    """One tube for each brush stroke, held by glass stand-offs. Both ends of a tube turn back to the wall, painted black as sign makers do."""
    y0, z0, w, off = NEON; P = {k: [Vector((WALL + off, y0 + x * w, z0 + z * w)) for x, z in s] for k, s in LOGO['strokes'].items()}; ends = []
    for k, s in P.items():
        lift = Vector((.013, 0, 0)) if k in ('T2', 'E3', 'Y1') else Vector(); s = [q + lift for q in s]    # where strokes cross, one passes in front
        tube(g, s)
        for a, b in ((s[0], s[1]), (s[-1], s[-2])):
            d = (a - b).normalized(); r = .0095; bend = [a - d * .007] + [a + d * r * math.sin(t) - Vector((r * (1 - math.cos(t)), 0, 0)) for t in (0, .4, .8, 1.2, math.pi / 2)]; foot = Vector((WALL, bend[-1].y, bend[-1].z)); pipe(g, [*bend, foot], TUBE * 1.10, 'g_blackout', 7); revolve(g, [(.011, 0), (.011, .005), (.008, .010), (.0055, .0105)], Matrix.Translation(foot) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), 'g_porcelain', 8); ends.append(foot)
        L = sum((a - b).length for a, b in zip(s, s[1:])); n = max(1, round(L / .30))
        for i in range(n):
            c = s[round((i + .5) / n * (len(s) - 1))]; pipe(g, [(WALL, c.y, c.z), (c.x - TUBE, c.y, c.z)], .0035, 'g_glassgrey', 5); revolve(g, [(.010, 0), (.010, .003), (0, .004)], at(WALL, c.y, c.z, ry=math.pi / 2), 'g_glassgrey', 7)
        # bake only: what a tube this thin gives cannot be sampled well, so small patches behind it light the plaster
        n = max(2, round(L / .07))
        for i in range(n): lamp_patch(s[round((i + .5) / n * (len(s) - 1))] - Vector((.009, 0, 0)), (.065, .065), WATTS * .30 * L / n, math.pi / 2)
    lamp_patch(Vector((WALL + .075, y0 + w / 2, z0 + w * LOGO['height'] / 2)), (w * LOGO['height'] * .7, w * .8), WATTS * .40 * 3.3, -math.pi / 2)      # and one sheet of light for the room
    # cable between the letters, then down to the transformer
    T = Vector((WALL, 8.36, 1.80)); left = [ends[i:i + 2] for i in range(0, len(ends), 2)]; here = left.pop(0)[1]
    while left:                                                               # from tube to tube, always to the nearest free end
        i, j = min(((i, j) for i in range(len(left)) for j in (0, 1)), key=lambda q: (left[q[0]][q[1]] - here).length); a, b = here, left[i][j]; here = left.pop(i)[1 - j]
        if (a - b).length > .03: pipe(g, [a + Vector((.004, 0, 0)), (a + b) / 2 + Vector((.004, 0, -.04 * (a - b).length)), b + Vector((.004, 0, 0))], .0016, 'g_cable', 4)
    a = min(ends, key=lambda v: abs(v.y - 8.25) + abs(v.z - 2.1)); pipe(g, [a + Vector((.006, 0, 0)), Vector((WALL + .006, 8.30, 2.00)), Vector((WALL + .010, 8.33, 1.90)), T + Vector((.02, -.03, .05))], .0035, 'g_cable', 5)
    block(g, (.075, .17, .10), at(T.x + .0375, T.y, T.z), 'g_box', .006, skip=('-x',)); [block(g, (.004, .004, .070), at(T.x + .0765, T.y - .045 + i * .018, T.z), 'g_dark') for i in range(6)]
    pipe(g, [T + Vector((.02, .03, -.05)), (WALL + .008, 8.41, 1.60), (WALL + .006, 8.395, 1.40), (WALL + .010, 8.42, 1.22), (WALL + .02, 8.43, 1.145)], .0035, 'g_cable', 5); block(g, (.012, .078, .078), at(WALL + .006, 8.43, 1.12), 'g_porcelain', .003, skip=('-x',)); block(g, (.022, .030, .034), at(WALL + .022, 8.43, 1.125), 'g_box', .003)
WATTS = 2.0                                            # for each metre of tube

# ------------------------------------------------------------------ paper. Later things lie on top of earlier ones
# Snapshots, by hand: number, y, z, tilt, curl. They hang in three bunches, where somebody began and others went on
SHOTS = [(0, 7.245, 1.735, 4, .008), (5, 7.330, 1.655, -5, .006), (4, 7.215, 1.625, 2, .004), (6, 7.660, 1.560, -6, .012), (9, 7.745, 1.625, 3, .003), (2, 7.765, 1.495, 7, .009), (8, 7.850, 1.585, -2, .005), (3, 7.690, 1.425, -3, .010),
         (10, 8.150, 1.480, 6, .006), (7, 8.225, 1.405, -4, .004), (1, 8.120, 1.365, -9, .007)]
STUBS = [(0, 7.315, 1.765, 12), (3, 7.262, 1.560, -7), (1, 7.690, 1.665, 80), (4, 7.835, 1.470, 9), (2, 7.640, 1.490, -14), (5, 8.205, 1.520, -8), (0, 8.080, 1.455, 96), (3, 7.795, 1.375, 4)]
# Stickers: one begins, the next goes half over it. Dense patches, bare plaster between them. Middle y and z, how far they stray, how many
PATCHES = ((7.125, 1.885, .036, .070, 13), (7.135, 1.555, .030, .075, 10), (6.800, 1.215, .135, .050, 24), (6.560, 1.330, .022, .060, 5), (8.385, 1.255, .055, .065, 17), (8.300, 1.120, .055, .030, 6), (7.690, 1.265, .060, .040, 9))
ROUND = (0, 1, 2, 3, 5, 10, 12, 13, 14, 15, 17)            # which designs are cut round. The others are square
def torn(g, m, s, tex, lift):
    """A square sticker with a corner ripped off."""
    k = rng.uniform(.35, .75); e = [(1 - k * i / 5 + rng.uniform(-.05, .05) * (0 < i < 5), 1 - k * (1 - i / 5) + rng.uniform(-.06, .06) * (0 < i < 5)) for i in range(6)]; p = [(0, 0), (1, 0), *e, (0, 1)]; f = rng.random() < .5; p = [(1 - u if f else u, v) for u, v in p]; c = m.to_3x3() @ Vector((0, -1, 0))
    g.face([m @ Vector(((u - .5) * s, -lift, (v - .5) * s)) for u, v in p], [cell(tex, u, v) for u, v in p], lambda q: c)
def sticker(g, m, k, size, lift):
    """Few faded ones: they are close to the colour of the plaster, and many of them look like drops of glue."""
    old = rng.random() < .12; i = (k * 7 + k // 18) % 18; n = f'g_old_{k % 10}' if old else f'g_sticker_{i}'; i = (k % 10 * 5 + 3) % 18 if old else i
    if i in ROUND: disc(g, m, size / 2, n, lift, 14)
    elif rng.random() < .45: torn(g, m, size, n, lift)
    else: flat(g, m, size, size, n, lift)
def paper(g):
    """Where stickers overlap, each lies .4 mm above the one below: the published model rounds positions to about .36 mm, so anything closer ends up
    in one plane, and both show through each other."""
    k = 0; lain = []
    for y0, z0, sy, sz, n in PATCHES:
        for q in range(n):
            y, z = rng.gauss(y0, sy), rng.gauss(z0, sz); size = rng.choice((.030, .036, .044, .052, .060, .074, .094))
            if abs(y - 8.43) < .04 + size / 2 and abs(z - 1.12) < .04 + size / 2 or z - size / 2 < (1.075 if y < 7.7 else .96) or y > 8.52 - size / 2: continue      # not over the socket, nor behind ledge and bottles
            k += 1; deep = min(1 + max((d for a, b, c, d in lain if math.hypot(y - a, z - b) < (size + c) * .6), default=-1), 5); lain.append((y, z, size, deep)); sticker(g, on_wall(y, z, 0, rng.gauss(0, 16)), k, size, .0006 + deep * .0004)
    sticker(g, on_wall(7.985, 1.930, 0, 9), 4, .058, .0006); sticker(g, on_wall(7.480, 1.290, 0, -12), 23, .070, .0006)              # two on their own
    for y, z, t, i, r in ((8.325, 1.805, 7, 9, .040), (8.395, 1.785, -9, 4, .034)): flat(g, at(WALL + .0755, y, z, math.pi / 2, ry=math.radians(t)), r, r, f'g_sticker_{i}', .0004)      # on the transformer
    for j, (i, y, z, t) in enumerate(STUBS): flat(g, on_wall(y, z, 0, t), .078, .034, f'g_stub_{i}', .0030 + j * .00005, .003, 2)
    for j, (i, y, z, t, curl) in enumerate(SHOTS):
        w, h = (.108, .083) if ATLAS['shots'][str(i)] == 'p' else (.088, .107); m = on_wall(y, z, 0, t); lift = .0042 + j * .0004; flat(g, m, w, h, f'g_shot_{i}', lift, curl, 3)
        if j % 3 == 1: revolve(g, [(.0045, 0), (.0045, .0025), (.0020, .0045), (0, .005)], m @ at(0, -lift, h / 2 - .008, rx=math.pi / 2), 'g_brass', 7)
        else: flat(g, m @ at(rng.uniform(-.012, .012), 0, h / 2 - .002, ry=rng.uniform(-.25, .25)), .034, .015, 'g_tape', lift + .0006)

def framed(g):
    """One picture somebody did frame, over the chalkboard."""
    m = on_wall(6.74, 2.235, .012, 1.8); flat(g, m, .270, .2077, 'g_shot_4', .002)
    for a, b, sx, sz in ((0, .115, .306, .018), (0, -.115, .306, .018), (-.144, 0, .018, .212), (.144, 0, .018, .212)): block(g, (sx, .022, sz), m @ at(a, -.002, b), 'g_dark', .002)

def lamp(g, p):
    """A small lamp on an arm for board and cues: without it this corner is black. Its light is only baked."""
    y, z = 6.52, 2.47; revolve(p, [(.030, 0), (.030, .006), (.022, .012), (0, .013)], at(WALL, y, z, ry=math.pi / 2), 'brass', 14)
    pipe(p, [(WALL + .010, y, z), (WALL + .10, y, z + .055), (WALL + .20, y, z + .060), (WALL + .27, y, z + .030)], .0065, 'brass', 7); m = at(WALL + .285, y, z - .035, ry=math.radians(24))
    revolve(p, [(.055, 0), (.052, .012), (.026, .060), (.012, .072), (0, .074)], m, 'steel_dark', 18); revolve(p, [(0, .060), (.022, .058), (.050, .010), (.055, 0)], m, 'lamp_inner', 18); revolve(p, [(0, .006), (.014, .012), (.018, .026), (.010, .046)], m, 'bulb', 10)
    q = m @ Vector((0, 0, .012)); light('L_games', 'SPOT', q, 55, .02, WARM, (WALL + .02, y + .03, 1.45), 118, .7)

def build():
    P, B, K = materials(); g = Geo(); p = Geo(); c = Geo(); s = Geo()
    cue_rack(g, p); ledge(g, p, c); chalkboard(g); framed(g); paper(s); neon(g, p); lamp(g, p); g.make('wall_games', [P]); p.make('wall_games_iron', [B]); c.make('wall_games_clear', [K]); s.make('wall_games_paper', [paper_material(P)])

before_export = one_material

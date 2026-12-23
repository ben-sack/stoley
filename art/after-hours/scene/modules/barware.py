"""What stands on and in the bar: bottles of the back bar, beer tap, shaker, ice bucket, glasses, and the wear on the counter. bar.py builds it as
part of itself; as a module of its own it is for previews. The clear glass is one blended mesh, so the zone has to name bar_clear in its `blend` list."""
from . import bar
from .bar import *

GROUP = 'bar'
PREVIEW = dict(angle=(14, 16))
TAP = (-1.95, 7.44)

def materials():
    global CLEAR
    bar.materials(); global PROPS; PROPS = bar.PROPS
    CLEAR = mat('bar_clear', col=C + 'gen/bar/clear.png', rough=.05, emit=(1, 1, 1), emit_tex=C + 'gen/bar/clear_glint.png', emit_strength=.8); nt = CLEAR.node_tree
    nt.links.new(next(x for x in nt.nodes if x.type == 'TEX_IMAGE' and x.image.name.startswith('clear.')).outputs['Alpha'], nt.nodes['Principled BSDF'].inputs['Alpha'])

# ------------------------------------------------------------------ glasses. Each profile runs up the outside, over the rim and down the inside
GLASS = {   # outside, inside, both (radius, z)
    'rocks': ([(0, 0), (.036, 0), (.038, .003), (.0405, .086), (.0398, .088)], [(.0398, .088), (.0385, .086), (.0355, .016), (0, .013)]),
    'high':  ([(0, 0), (.029, 0), (.031, .003), (.034, .138), (.0333, .140)], [(.0333, .140), (.0322, .138), (.0288, .014), (0, .011)]),
    'pint':  ([(0, 0), (.030, 0), (.032, .003), (.033, .040), (.042, .118), (.0425, .150), (.0418, .152)], [(.0418, .152), (.0405, .149), (.0395, .118), (.0308, .040), (.0290, .012), (0, .010)])}
def glass(g, kind, x, y, z, segs=20, flip=False):
    h = GLASS[kind][0][-1][1]; m = at(x, y, z + h, rx=math.pi) if flip else at(x, y, z)
    if not flip: revolve(g, GLASS[kind][1], m, ('clear_inner', 0, h), segs)
    # upturned, the foot is seen flat from above: start a little up the cell, past its thick foot, or it looks like a grey lid
    revolve(g, GLASS[kind][0], m, ('clear_outer', -.1 * h if flip else 0, h), segs)
def coupe(g, x, y, z, segs=24):
    m = at(x, y, z); h = .150
    revolve(g, [(.0462, .150), (.0440, .134), (.032, .116), (0, .1075)], m, ('clear_inner', .10, h), segs); revolve(g, [(.0042, .098), (.012, .1035), (.034, .114), (.0455, .133), (.0475, .1492), (.0462, .150)], m, ('clear_outer', .09, h), segs)
    revolve(g, [(.034, 0), (.035, .0015), (.012, .005), (.0050, .012), (.0036, .040), (.0042, .098)], m, ('clear_stem', 0, .11), segs - 4)
def drink(p, x, y, z, r0, r1, level, foot, name, foam=0):
    """Opaque, so it is drawn before the glass and nothing needs sorting."""
    prof = [(r0 - .001, z0 := foot), (r1, level)]; revolve(p, [(0, z0), *prof], at(x, y, z), name, 20)
    if foam: revolve(p, [(r1, level), (r1 + .0005, level + foam), (0, level + foam)], at(x, y, z), 'foam', 20)
    else: revolve(p, [(r1, level), (0, level)], at(x, y, z), name, 20)

def decal(g, name, x, y, w, d, turn=0, lift=.0006):
    c, s = math.cos(turn), math.sin(turn); q = ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))
    g.face([(x + a * w * c - b * d * s, y + a * w * s + b * d * c, TOP + lift) for a, b in q], [cell('clear_' + name, a + .5, .5 - b) for a, b in q], lambda c: (0, 0, 1))

def tap(p):
    x, y = TAP; m = at(x, y, TOP)
    revolve(p, [(.046, 0), (.046, .006), (.040, .012), (.026, .016), (.0235, .030), (.0235, .262), (.028, .268), (.028, .276), (.0235, .282), (.0235, .318), (.027, .324), (.024, .340), (.013, .350), (0, .353)], m, 'brass', 24)
    f = at(x, y, TOP + .298, rx=-math.pi / 2)                                 # the tap points at whoever is serving
    revolve(p, [(.0135, .018), (.0135, .050), (.017, .053), (.017, .060), (.0120, .063), (.0120, .092), (.015, .096), (.0150, .112), (.009, .117), (0, .118)], f, 'steel', 16)
    pipe(p, [(x, y + .084, TOP + .296), (x, y + .090, TOP + .272), (x, y + .096, TOP + .240), (x, y + .096, TOP + .208)], .0078, 'steel', 10)
    revolve(p, [(.0065, .108), (.0065, .124), (.0105, .127), (.0105, .137)], at(x, y + .100, TOP + .190, rx=.10), 'steel', 12)
    revolve(p, [(.0105, 0), (.0125, .010), (.0150, .070), (.0175, .118), (.0165, .132), (.010, .140), (0, .142)], at(x, y + .0865, TOP + .326, rx=.10), 'black', 16)
    revolve(p, [(.0118, 0), (.0118, .009), (.0105, .010)], at(x, y + .0866, TOP + .322, rx=.10), 'brass', 16)
    block(p, (.20, .115, .016), at(x, 7.575, TOP + .008), 'steel', .003, skip=('-z',))
    w, d, z = .092, .050, TOP + .0163; p.face([(x - w, 7.575 - d, z), (x + w, 7.575 - d, z), (x + w, 7.575 + d, z), (x - w, 7.575 + d, z)], [cell('tray', *q) for q in ((0, 0), (1, 0), (1, 1), (0, 1))], lambda c: (0, 0, 1))

def shaker(p, x, y):
    m = at(x, y, TOP + .004); revolve(p, [(.026, 0), (.029, .003), (.043, .118), (.0445, .134), (.0445, .140), (.0405, .143), (.0385, .156), (.0290, .176), (.0215, .182), (.0215, .188), (.0235, .190), (.0225, .214), (.014, .226), (0, .229)], m, 'steel', 24)
    j = at(x + .105, y + .012, TOP + .004); revolve(p, [(.0185, 0), (.0205, .001), (.0060, .040), (.0060, .044), (.0225, .092), (.0210, .092), (.0050, .050), (0, .049)], j, 'steel', 18)
def bucket(p, x, y, z):
    m = at(x, y, z); s = 24; revolve(p, [(.060, 0), (.064, .003), (.066, .010), (.084, .150), (.088, .154), (.088, .159), (.0815, .160), (.0790, .150), (.0700, .060), (0, .058)], m, 'steel', s)
    revolve(p, [(.0745, .066), (.0765, .068), (.0775, .080), (.0760, .080)], m, 'brass', s)
    for sx in (-1, 1): pipe(p, [m @ Vector((sx * (.088 + .014 * math.sin(a)), .024 * math.cos(a), .118 - .010 * math.sin(a))) for a in (math.pi * q / 6 for q in range(7))], .0035, 'brass', 6)
    for i in range(9):
        a, r = i * 2.4, .055 * math.sqrt((i + .5) / 9); block(p, (.030, .028, .028), m @ at(r * math.cos(a), r * math.sin(a), .137 + .012 * (i % 3), rng.uniform(0, 3), rng.uniform(-.6, .6), rng.uniform(-.6, .6)), 'ice', .003)
def towels(p, x, y, z, n=3):
    for i in range(n): block(p, (.24, .19, .024), at(x + rng.uniform(-.004, .004), y, z + .0125 + i * .0245, rng.uniform(-.03, .03)), 'towel', .009, full=True, skip=('-z',))

BACK_ROW = ('bourbon_cork', 'whisky_amber', 'gin_teal', 'vermouth_green', 'whisky_full', 'flask_rye', 'slim_red', 'burgundy_red', 'gin_clear', 'bourbon_cork', 'slim_gold', 'whisky_amber', 'burgundy_dark')
TOP_ROW = (('burgundy_red', 'burgundy_dark', 'bubbly_foil', 'vermouth_green'), ('whisky_full', 'bitters_dark', 'bitters_dark', 'gin_clear', 'slim_gold'), ('decanter', 'flask_rye'))
def build():
    materials(); p = Geo(); g = Geo()                                         # p is solid, g is clear
    with stream('back bar bottles'):
        row(p, -2.93, -.97, 8.785, SHELF, BACK_ROW, 14)
        for (x0, x1), kinds in zip(((-3.10, -2.62), (-2.36, -1.86), (-1.18, -.92)), TOP_ROW): row(p, x0, x1, 8.80, BB_TOP, kinds, 14, .014, 3)
    tap(p); block(p, (.36, .11, .006), at(-2.42, 7.545, TOP + .003), 'mat', .001, full=True, skip=('-z',)); shaker(p, -2.50, 7.545); bucket(p, -1.62, 8.74, BB_TOP)
    # on the counter
    glass(g, 'pint', TAP[0] + .20, 7.40, TOP, 24); drink(p, TAP[0] + .20, 7.40, TOP, .0290, .0395, .118, .012, 'beer', .018)
    glass(g, 'rocks', -2.86, 7.33, TOP, 28); drink(p, -2.86, 7.33, TOP, .0350, .0368, .036, .0145, 'whisky'); coupe(g, -2.30, 7.36, TOP); glass(g, 'rocks', -2.68, 7.52, TOP, 24)
    # on the back bar and in the open shelves
    for i in range(4): coupe(g, -1.70 + .11 * (i % 2) + .24, 8.70 + .11 * (i // 2), BB_TOP, 16)
    for k, (kind, x0, n, gap) in enumerate((('high', BAYS[1] + .075, 6, .090), ('rocks', BAYS[2] + .075, 6, .092))):
        for r in range(2):
            for i in range(n): glass(g, kind, x0 + i * gap, 7.57 - r * .095, WORK_SHELF, 10, True)
    for i in range(5): bottle(p, BAYS[1] + .08 + i * .108, 7.53, .122, ('bitters_dark', 'gin_teal', 'slim_red', 'vermouth_green', 'gin_clear')[i], i * 3 % LABELS, math.pi + rng.uniform(-.3, .3), 10)
    towels(p, BAYS[2] + .19, 7.50, .122); block(p, (.20, .16, .10), at(BAYS[2] + .45, 7.50, .172), 'cork', .004, skip=('-z',))
    p.make('barware_solid', [PROPS])
    # wear: a paler front edge, rings where glasses stood, scratches at the tap
    decal(g, 'wear', (X0 + X1) / 2, FRONT + .068, X1 - X0 - .05, .11)
    for x, y, d, t in ((-2.90, 7.24, .082, .4), (-2.12, 7.27, .078, 2.2), (-2.05, 7.31, .078, 4.0), (-1.46, 7.29, .086, 1.1)): decal(g, 'ring', x, y, d, d, t, .0009)
    for x, y, w, t in ((-1.62, 7.45, .50, .1), (-2.62, 7.38, .46, 3.0)): decal(g, 'scratch', x, y, w, w / 2, t, .0012)
    g.make('barware_clear', [CLEAR])

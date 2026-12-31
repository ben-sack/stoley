"""Three chassis designs in clay, same camera: options.jpg.
  python ~/Projects/stoley-tools/ah-blender.py art/studio/stoley01/options.py -- .review/stoley01"""
from stage import *

OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
CLAY, DARK, PAD, KNOB, RED, AMBER = (plain(n, c, r) for n, c, r in (('clay', (.50, .48, .45), .55), ('dark', (.035, .034, .033), .4), ('pad', (.74, .70, .62), .6), ('knob', (.06, .058, .055), .45), ('red', (.55, .045, .02), .5), ('amber', (.9, .38, .06), .5)))
X = [-102.7 + 18.6 * i + 5 * (i // 4) for i in range(16)]; BEAT = {0: (0, 4, 8, 12), 1: (2, 6, 10, 14), 2: (4, 12), 3: (0, 3, 7, 10, 14)}

def at(y, z, tilt, x=0): return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(tilt), 4, 'X')
def solid(g, poly, m, half=220, bev=.6):
    o = fillet(poly)[::-1]; i = fillet(grow(poly[::-1], -bev)[::-1])[::-1]; g.rings([(i, -half), (o, -half + bev), (o, half - bev), (i, half)], m, SIDEWAYS)
def row(g, F, y, k):
    for i, x in enumerate(X): g.slab(15.6, 21, -1, 3.2, AMBER if i in BEAT[k] else PAD, F, 2.2, .8, 3, x, y)
    knob(g, F, -160, y, 7, 11); g.slab(10, 10, 0, 2, PAD, F, 5, .5, 5, -136, y); g.slab(26, 4, 0, .1, DARK, F, .5, .05, 1, -190, y)
def knob(g, F, x, y, r, h):
    M = F @ Matrix.Translation((x, y, 0)); g.turned([(r + 1, 0), (r + 1, 1), (r, 1.4), (r, h - 1), (r - 1, h)], KNOB, M, 48); g.slab(1.2, r * .8, h, h + .1, PAD, M @ Matrix.Rotation(-.5, 4, 'Z'), .3, .05, 1, 0, r * .5)
def transport(g, F, y): g.slab(54, 28, 0, 4.5, RED, F, 3, .9, 4, -179, y); g.slab(34, 28, 0, 4.5, KNOB, F, 3, .9, 4, -129, y); knob(g, F, 4, y, 19, 19); knob(g, F, 86, y, 12, 16); knob(g, F, 165, y, 12, 16)

def fold(g):
    """One sheet of metal: lip, playing surface, then back over itself as a visor above the display."""
    t = math.tan(math.radians(7)); F = at(-143, 24, 7); z = lambda y: 24 + (y + 143) * t; T = 3.2
    solid(g, [(-143, 8, 1), (-143, 24, 5), (112, z(112), 12), (100, 74, 6), (52, 68, 1.4), (52, 68 - T, 1.4), (98, 74 - T, 4), (107, z(107) - T + 3, 9), (-139, 24 - T, 3), (-139, 8, 1)], CLAY)
    solid(g, [(-128, 5, 2), (-128, 20, 1), (100, 47, 1), (100, 5, 2)], DARK, 208)
    transport(g, F, 30)
    for k, y in enumerate((164, 134, 104, 74)): row(g, F, y, k)
    D = at(76, 55, 58, 145); g.slab(82, 20, -4, 0, DARK, D, 1.5, .4)
def steps(g):
    """Four tracks, four steps. The end plates draw the staircase."""
    t = math.tan(math.radians(5)); P = [(-144, 9, 2), (-144, 18, 3)]; y, z = -83, 18 + 61 * t; F = []
    P.append((y, z, 1))
    for i in range(4): P.append((y + .8, z + 5, 1.6)); F.append(at(y + .8, z + 5, 5)); y += 32.5; z += 5 + 31.7 * t; P.append((y, z, 1))
    a = math.degrees(math.atan2(74 - z, 48)); D = at(y, z, a); P += [(y + 48, 74, 3), (144, 74, 2), (144, 68, 1.5), (133, 65, 1), (133, 9, 1), (128, 5, 1), (-139, 5, 1)]
    solid(g, P, CLAY, 215.6)
    for s in (-1, 1): h = Geo(); solid(h, grow(P[::-1], 1)[::-1], DARK, 2); g.v += [Vector(v) + Vector((s * 218, 0, 0)) for v in h.v]; k = len(g.v) - len(h.v); g.f += [[k + i for i in f] for f in h.f]; g.m += [g.slot(DARK)] * len(h.f)
    transport(g, at(-144, 18, 5), 34)
    for k in range(4): row(g, F[3 - k], 15.5, k)
    g.slab(72, 27, -1, .3, DARK, D, 1.5, .3, 3, 169, 29)
def roll(g):
    """A thin blade leaning on a tube. The tube holds the electronics, the display looks out of it."""
    F = at(-143, 11, 8.4); t = math.tan(math.radians(8.4)); g.slab(440, 250, -6, 0, CLAY, F, 8, .8, 6, 0, 125)
    M = Matrix.Translation((0, 110, 40)) @ SIDEWAYS; g.rings([(circle(33.2, 72), -220), (circle(34, 72), -219.2), (circle(34, 72), 219.2), (circle(33.2, 72), 220)], CLAY, M); g.turned([(30, 220), (30, 220.3)], DARK, M, 64); g.turned([(8, 220), (8, 220.6)], CLAY, M, 32)
    g.slab(400, 14, -11, -5.9, DARK, F, 3, .5, 3, 0, 14); transport(g, F, 32)
    for k, y in enumerate((160, 132, 104, 76)): row(g, F, y, k)
    D = Matrix.Translation((0, 110, 40)) @ Matrix.Rotation(math.radians(48), 4, 'X'); g.slab(76, 20, 32, 34.4, DARK, D, 1.5, .4, 3, 165, 0)

world((.75, .85, 1), .35); sweep((.36, .35, .335)); area('window', (-1.1, .9, 1.0), (0, 0, 0), (1.1, 1.3), 26, (1, .97, .93)); area('fill', (1.4, -1.2, .9), (0, 0, 0), (1.2, 1.2), 5)
scene.render.resolution_x, scene.render.resolution_y = 1000, 800
cam = camera((-.52, -.70, .46), (0, -.005, .012), 62); files = []; which = sys.argv[sys.argv.index('--') + 2:]
for n, f, a, b in (('fold', fold, 'A  FOLD', 'One bent sheet. Its back curls over the display as a visor.'), ('steps', steps, 'B  STEPS', 'Four tracks, four steps. End plates draw the staircase.'), ('roll', roll, 'C  ROLL', 'A thin blade leaning on a tube that holds the works.')):
    files.append(f'{OUT}/option-{n}.png')
    if which and n not in which: continue
    g = Geo(); f(g); o = node(n, g.mesh(n, 30, True, 0), Matrix(), None); caption(cam, [(a, 1.5, 'expanded'), (b, .85, 'text')])
    render(files[-1], 1000, 800, 48); bpy.data.objects.remove(o)
    for c in [c for c in bpy.data.objects if c.name.startswith('caption')]: bpy.data.objects.remove(c)
sheet(files, f'{OUT}/options.jpg', 3)

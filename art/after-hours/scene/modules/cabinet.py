"""Record console with its stored records, and the amplifier that stands on it."""
from ..kit import *
from ..materials import *

GROUP = 'hifi'
PIVOTS = ('vu_needle_0', 'vu_needle_1')
KEEP = {'lp_': lambda n: n.y < -.4 or n.z > .5}       # stored records: spines and top edges only

def cabinet():
    r = empty('cabinet', (CX, CY, 0)); W, D = 1.70, .46; b, t = .16, .024
    box('cab_top', (W, D, .028), (0, 0, CT - .014), WALNUT, .003, parent=r)
    box('cab_bottom', (W - .004, D - .01, t), (0, 0, b + t / 2), WALNUT, .002, parent=r)
    box('cab_back', (W - .02, .01, CT - b - .02), (0, D / 2 - .012, (CT + b) / 2), WALNUT_D, 0, parent=r)
    for i, x in enumerate((-W / 2 + t / 2, -.285, .285, W / 2 - t / 2)):
        box(f'cab_side_{i}', (t, D - .012, CT - b - .052), (x, 0, (CT - .028 + b + t) / 2), WALNUT, .002, grain='z', parent=r)
    box('cab_rail', (1.5, .035, .045), (0, -.14, b - .022), WALNUT_D, .003, parent=r)
    for x in (-.74, .74):
        for y in (-.15, .15): lathe('cab_leg', [(0, 0), (.011, 0), (.017, b), (0, b)], (x, y, 0), WALNUT_D, 20, parent=r)
        for y in (-.15, .15): lathe('cab_foot', [(.0115, 0), (.0125, .025), (.0115, .026)], (x, y, 0), BRASS, 20, parent=r)
    # slatted door on the right bay
    for k in range(21): box(f'cab_slat_{k}', (.0165, .014, .478), (.311 + .012 + k * .0236, -D / 2 + .012, b + t + .243), WALNUT, .003, 1, parent=r, grain='z')
    box('cab_door', (.514, .008, .478), (.557, -D / 2 + .024, b + t + .243), WALNUT_D, 0, parent=r, grain='z')
    lathe('cab_pull', [(0, 0), (.007, .001), (.006, .014), (.012, .02), (.011, .025), (0, .026)], (.345, -D / 2 + .004, .47), BRASS, 20, parent=r, rot=(math.pi / 2, 0, 0))
    # stored records: plain spines, individually sized and leaning. No invented artwork.
    tones = [(.30, .25, .19), (.05, .045, .04), (.17, .06, .045), (.09, .095, .065), (.23, .15, .08), (.40, .36, .29), (.05, .06, .075), (.12, .08, .055)]
    for bay, (x0, x1) in enumerate(((-.822, -.30), (-.268, .268))):
        x = x0 + .004; k = 0
        while x < x1 - .012 - (.07 if bay else 0):
            w = rng.choice((.0032, .0036, .004, .0046, .007)); ti = rng.randrange(8)
            lean = math.radians(1.2 + rng.uniform(-.3, .3))
            box(f'lp_{bay}_{k}', (w, .315, .314), (x + w / 2 + .003, -.045 + rng.uniform(-.007, .006), b + t + .1575), mat(f'spine_{ti}', color=tones[ti], rough=.72), .0006, 1, parent=r, rot=(0, lean, 0), scale=None)
            x += w + rng.uniform(.0004, .0014); k += 1

def amp():
    r = empty('amplifier', (.045, 1.72, CT)); W, D, H_ = .43, .30, .145
    box('amp_case', (W, D, H_), (0, .008, H_ / 2 + .012), WALNUT, .004, 3, parent=r)
    box('amp_face', (W - .026, .010, H_ - .024), (0, -D / 2 + .002, H_ / 2 + .012), FACE, .0015, parent=r, scale=None)
    for x in (-.17, .17):
        for y in (-.1, .11): lathe('amp_foot', [(0, 0), (.014, 0), (.015, .012), (0, .012)], (x, y, 0), RUBBER, 20, parent=r)
    f = -D / 2 - .003
    for i, x in enumerate((-.118, -.022)):
        box(f'vu_bezel_{i}', (.090, .006, .052), (x, f, .110), BLACK, .002, parent=r, scale=None)
        o = bpy.data.objects.new(f'vu_{i}', quad('vu', .040, .022, VU)); o.location = (x, f - .0034, .110); link(o, r)
        n = empty(f'vu_needle_{i}', (x, f - .0040, .0885), 0, r)
        box('needle', (.0008, .0004, .036), (0, 0, .018), BLACK, 0, parent=n, scale=None); n.rotation_euler[1] = math.radians(-42)
    def knob(x, z, R, d=.018):
        lathe('knob', [(0, 0), (R * 1.12, 0), (R * 1.12, .002), (R, .003), (R, d - .001), (R * .92, d), (0, d)], (x, f, z), ALU, 40, parent=r, rot=(math.pi / 2, 0, 0))
        box('knob_mark', (.0012, .0006, R * .6), (x, f - d - .0002, z + R * .55), BLACK, 0, parent=r, scale=None)
    knob(.125, .100, .0265, .024)
    for x in (-.165, -.115, -.065, -.015, .035): knob(x, .046, .0095, .015)
    for x in (.085, .110, .135, .160):
        lathe('toggle', [(0, 0), (.0035, 0), (.0022, .013), (.0028, .016), (0, .017)], (x, f, .046), CHROME, 14, parent=r, rot=(math.pi / 2 - .3, 0, 0))
    lathe('amp_pilot', [(0, 0), (.003, 0), (.002, .002), (0, .0025)], (.058, f - .001, .128), LED, 14, parent=r, rot=(math.pi / 2, 0, 0))

def build():
    with stream(150): cabinet()
    with stream(2017): amp()

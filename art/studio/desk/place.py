"""The realistic desk and television in the room, in the old pieces' places. room.py calls this when room.REAL is set (stills.py ... real); the export still makes the old ones.

Left bay of the shelf 1176LN, right bay LA-2A, on the desk between keyboard and STOLEY-01 the Apollo. The mug moved 17 cm to the right for it. Distances in the desk's own frame: x along it, y 0 at its back edge, negative towards the seat."""
from .parts import *
from . import genelec, pvm, launchkey, display, rack, anglepoise, soft, hd25
from .. import gear as G

APOLLO = (.036, -.450, .0, math.radians(-7))                              # far enough back to stay out of the STOLEY-01's close view
PIANO = (-.330, -.842)                                                  # the middle of its front edge
BOUNCE, STRIP_LIGHT = 1.1, .9                                             # watts of the two small lights that reach only the loudspeakers and only the monitor's controls
STRIP_PARTS = ('tv_drawer', 'tv_drawer_end', 'tv_key', 'tv_key_gap', 'tv_print', 'tv_tick', 'tv_rule', 'tv_knob_grip', 'tv_knob_grip_line', 'tv_knob_well', 'tv_grille', 'tv_grille_rim')
TAU = 2 * math.pi
LEAD = [(-.115, -.085, .002), (-.150, -.050, .002)] + [(-.185 + (.044 + .004 * math.sin(2.3 * t)) * math.cos(t), .020 + (.040 + .004 * math.cos(1.7 * t)) * math.sin(t), .0018 + .0006 * t) for t in (.1 + TAU * 2.6 * i / 34 for i in range(35))] + [(-.250, -.030, .003), (-.235, -.062, .002)]      # laid down in loops beside the headphones, plug free
CASE_H, CASE_W, CASE_X = .479, .66, -.06                                 # the monitor reaches 81 mm lower and its middle lies further left than the old set's

def hinge(D):
    """The line the piano's keys turn about, in the room: its origin in the middle, x along it. Turned about x by a positive angle a key goes down."""
    return D @ at(0, 0, G.DESK[2]) @ at(*PIANO) @ Matrix.Translation(launchkey.HINGE)

def desk(D, at_, night):
    d = D @ at(0, 0, G.DESK[2]); b = D @ at(0, 0, G.BRIDGE[0])
    for k in ('monitor_l', 'monitor_r'):
        o = genelec.genelec(at_[k])
        if night: only(panel('L_' + k, (.50, .34), (at_[k] @ Vector((.34 if k[-1] == 'l' else -.34, -.62, .52))), BOUNCE, (1, .80, .62), at_[k] @ Vector((0, 0, .17)), True), o, 'only_' + k)      # what the lit desk and the screen throw back; on the loudspeakers alone, so the room stays as dark as it is
    display.display(b @ at(0, -.150)); launchkey.launchkey(d @ at(*PIANO)); display.keyboard(d @ at(-.315, -.478, 0, math.radians(1.2))); display.mouse(d @ at(-.095, -.480, 0, math.radians(-7)))
    rack.u1176(d @ at(-.557, -.285, .001)); rack.la2a(d @ at(.557, -.285, .001)); rack.apollo(d @ at(*APOLLO)); placed(G.mug, d @ at(.285, -.425, 0, 1.1)); anglepoise.anglepoise(d @ at(-.80, -.40), night)
    placed(lambda: hd25.hd25(lead=LEAD), d @ at(.690, -.440, 0, math.radians(-28))); placed(soft.notebook, d @ at(.725, -.695, 0, math.radians(-6)))

def television(at_, case, still, power):
    placed(lambda: G.flight_case(w=CASE_W, h=CASE_H), case @ at(CASE_X, 0)); o = pvm.pvm(at_['crt'], G.tube_picture(still), power); M = bpy.data.objects['tv'].matrix_world; low = [q for q in o if q.name.split('.')[0] in STRIP_PARTS]
    if power > 2.5: only(panel('L_strip', (.42, .10), M @ Vector((-.10, -.42, .34)), STRIP_LIGHT, (1, .82, .64), M @ Vector((-.08, 0, .042)), True), low, 'only_strip')

def cables(D, at_):
    """Leads with weight: they hang, touch down, bend no tighter than their thickness allows, and every one ends in a socket or below the shelf."""
    p = lambda M, *v: tuple(M @ Vector(v)); z, B = G.DESK[2], G.BRIDGE[0]; d = lambda x, y, h: p(D, x, y, h); k = lambda n, q, r=.0031, m=None: cable('cable_' + n, q, r, m, 10)
    for s, n in ((-1, 'monitor_l'), (1, 'monitor_r')):
        M = at_[n]
        for q, r, e in ((-.034, .0033, 0), (.030, .0036, .03)): k('speaker', [p(M, q, .112, .067), p(M, q, .150, .064), p(M, q * .8, .172, .020), d(s * (.60 + e), .050, B - .10), d(s * (.58 + e), .045, z - .02), d(s * .50, .010, .62), d(s * .40, -.12, .585)], r)
    k('display', [d(0, -.075, B + .27), d(.004, -.030, B + .20), d(.02, .030, B + .02), d(.02, .040, z), d(.06, -.02, .62), d(.12, -.13, .585)], .0028); k('mains', [d(-.45, -.14, .585), d(-.62, -.02, .52), d(-.66, .06, .30), d(-.70, .105, .24)], .0040)
    # the keyboard's lead leaves at the left, lies in a slack bow and drops over the desk's end
    k('keys', [d(-.640, -.586, z + .030), d(-.640, -.556, z + .029), d(-.646, -.520, z + .005), d(-.690, -.478, z + .0032), d(-.750, -.490, z + .0032), d(-.815, -.505, z + .0032), d(-.862, -.470, z + .0032), d(-.888, -.430, z - .004), d(-.892, -.400, z - .06), d(-.870, -.330, .60), d(-.80, -.16, .54), d(-.60, -.15, .572)], .0022)
    A = D @ at(0, 0, z) @ at(*APOLLO)                                     # from the back of the interface into the middle bay, over the desk's back edge
    for i, (x, r) in enumerate(((-.052, .0024), (-.018, .0031), (.004, .0031), (.050, .0022))): e = (-.03, -.012, .006, .03)[i]; k('interface', [p(A, x, .148, .026), p(A, x, .176, .025), p(A, x * .9, .205, .006), d(.035 + e * 1.6, -.215, z + r), d(-.015 + e * 1.4, -.120, z + r), d(.010 + e, -.030, z + r), d(.012 + e, .006, z + .001), d(.012 + e, .012, z - .06), d(.02 + e, -.06, .62), d(.05 + e, -.14, .575)], r)

def tv_cable(M, right):
    """Mains and picture lead from the back of the monitor down behind the case and along the floor."""
    p = lambda *v: tuple(M @ Vector(v)); a = p(-.12, .20, .10); f = lambda x, y, z: (x, y, z)
    for i, r in enumerate((.0038, .0032)): o = .03 * i; cable('cable_crt', [(a[0] + o, a[1], a[2]), (a[0] + o, 1.950, a[2] - .02), (a[0] + .02 + o, 1.965, .34), (a[0] + .10 + o, 1.955 - o * .4, .04), (a[0] + .30, 1.94 - o, .008), (2.0, 1.86 - o, .008), (right - .10, 1.55 - o, .008), (right - .06 - o, 1.20, .012)], r, None, 10)

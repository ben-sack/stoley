"""The DJ console: one built-in piece under the record shelf, everything let into it flush, the mixer in the middle, a turntable and a player to each side of it.

  build(kind)         kind: 'oak' or 'walnut'. After room.build(): takes the old bench away and stands this in its place, shelf and framed photo centred over it.
C moves it all: the middle of mixer, shelf, photo and console. The live deck, left of the mixer, keeps its platter, spindle, pivot and record and goes along by GROUP; arms, record and eyes go with it.
The shelf goes by HUNG: the site's record change takes a sleeve's place as a number, so its grips stay as they are (sweep.mjs measures it).
Metres, room axes."""
from .tools import *
from . import deck, extras
from .player import player
from .mixer import mixer

C = -.360                                                                  # the middle of everything
SIDE, NEAR, FAR, SL, CDJ, MIX = .040, .050, .075, .453, .320, .333          # wood outside the players; between mixer and turntables; between turntables and players, where a hand passes; the machines' widths
D1 = (C - MIX / 2 - NEAR - SL, C - MIX / 2 - NEAR); D2 = (C + MIX / 2 + NEAR, C + MIX / 2 + NEAR + SL); MX = (C - MIX / 2, C + MIX / 2); P1 = (D1[0] - FAR - CDJ, D1[0] - FAR); P2 = (D2[1] + FAR, D2[1] + FAR + CDJ)
X0, X1, YF, YB, T = P1[0] - SIDE, P2[1] + SIDE, 1.495, 1.997, .8145         # the ends, front of the rail, back, top of the wood
GROUP, HUNG = D1[0] + .1791 + .655, C + .500                               # how far the live deck and the shelf stand from their old places
CRATE, POT = (-.800, 1.262), (-1.720, 1.890)                               # the crate on the bare floor between the console and the rug; the plant in the left corner
FLUSH = .8175                                                              # the machines' faces: 3 mm proud, as the live deck's plate has to be
FRONT = 1.5235; G = .0022                                                  # front edge of the cut-outs; the dark gap round each machine
DEEP = {P1: 1.9205, D2: 1.8765, MX: 1.9205, D1: 1.8765, P2: 1.9205}
COLS, DIV, BOT, MID, TOPB = 6, .030, .022, .024, .704

def move():
    """The live deck; the shelf with its sleeves, the photo and its lamp; the crate."""
    for o in bpy.data.objects:
        if o.parent is not None: continue
        if o.name == 'turntable': o.location.x += GROUP
        elif o.name.startswith(('ledge_', 'sleeve_', 'pinnacle', 'pl_', 'L_picture')): o.location.x += HUNG
        elif o.name.startswith('cr_'): o.location.x += CRATE[0] - .552; o.location.y += CRATE[1] - 1.600
    bpy.context.view_layer.update()
    for o in bpy.data.objects:                                             # the records in the sleeves hang on the deck's empties, but stay with the shelf
        if o.name.startswith('record_') and o.matrix_world.translation.z > 1.1: o.matrix_world = Matrix.Translation((HUNG - GROUP, 0, 0)) @ o.matrix_world
    bpy.context.view_layer.update()

def view(name, shape):
    """The page's camera. cams.py has `records` before the console's middle and `deck` before the live deck."""
    from studio import cams
    return cams.VIEWS[name][shape]

def clear():
    """The old bench, its preamplifier and its cables."""
    for o in list(bpy.data.objects):
        if o.name.startswith(('rs_', 'pre_', 'cable_deck', 'cable_line')): bpy.data.objects.remove(o)

def wood(kind):
    """The top is one panel of long boards, the machines let into it: every piece between two machines goes on with the board beside it. The rail is one length, and all grain runs along the console."""
    w = lambda n, lo, hi, g='x', **k: plank('dj_' + n, lo, hi, kind, g, **k); t = .046; row = [P1, D1, MX, D2, P2]; lanes = [FRONT - G + .0004, 1.632, 1.758, DEEP[D1] + G, DEEP[MX] + G, 1.9966]; whole = 3   # from the third joint on the pieces are one board, cut only where a machine ends
    w('rail', (X0, YF, .700), (X1, FRONT - G, T), ease=.0022, seg=4)
    for n in range(len(lanes) - 1):
        y0, y1 = lanes[n], lanes[n + 1] - (.0001 if n < whole else 0); e = X0; q = 0; k = dict(board=f'top_{min(n, whole)}', ease=.0003 if n < whole else .00004)
        for d in row + [None]:
            if d and DEEP[d] + G <= y0 + 1e-6: continue                           # this board passes behind the machine
            end = d[0] - G if d else X1
            if end - e > .004: w(f'top_{n}_{q}', (e, y0, T - t), (end, y1, T), **k); q += 1
            if d: e = d[1] + G
    for n, a in (('left', X0), ('right', X1 - .0336)): w('end_' + n, (a, FRONT - G + .0004, 0), (a + .0336, YB, T - t - .0003), 'z', ease=.0022, seg=4, board='end_' + n); w('end_front_' + n, (a, YF, 0), (a + .0336, FRONT - G, .6997), 'z', ease=.0022, seg=4, board='end_' + n)
    dark = real('carcass', (.006, .005, .005), .9, smudge=0); box('dj_well', (X1 - X0 - .05, .44, .01), ((X0 + X1) / 2, 1.745, .738), dark, 0, 1, scale=None); box('dj_backboard', (X1 - X0 - .05, .008, TOPB), ((X0 + X1) / 2, 1.988, TOPB / 2), oak('z') if kind == 'oak' else timber(kind)[0], 0, 1, scale=1.5, grain='z')
    # below: a carcass of thick boards, uprights through, shelves let in between them
    F = YF + .004; w('floor', (X0 + .034, F, 0), (X1 - .034, 1.984, BOT + .010)); w('head', (X0 + .034, FRONT, TOPB), (X1 - .034, 1.984, TOPB + .022)); IN0, IN1 = X0 + .034 - DIV, X1 - .034; cw = (IN1 - IN0 - DIV * COLS) / COLS; cells = []
    for i in range(COLS):
        a = IN0 + i * (cw + DIV); i and w(f'upright_{i}', (a, F, BOT + .0104), (a + DIV, 1.984, TOPB - .0004), 'z', ease=.0016, seg=3); z = (BOT + .010 + TOPB) / 2 - MID / 2; w(f'shelf_{i}', (a + DIV + .0002, F + .003, z), (a + DIV + cw - .0002, 1.984, z + MID), ease=.0014, seg=3); cells.append(((a + DIV, a + DIV + cw), (BOT + .010, z + MID)))
    return cells

def cables():
    from studio.room import desk_frame; RACK = tuple(desk_frame() @ Vector((-.50, -.02, .60)))
    """The one lead that leaves the console, behind the flight case to the rack under the desk. The mains socket is behind the console."""
    tube('cable_line', [(X1 - .01, 1.988, .22), (X1 + .02, 1.975, .10), (X1 + .08, 1.965, .018), (1.5, 1.960, .012), (2.42, 1.93, .012), (2.48, 1.70, .012), (2.49, 1.10, .015), (2.47, .75, .30), RACK], .0030, SOFT_, None, 6)
SOFT_ = real('cord', (.016, .016, .017), .55, smudge=.03)

def build(kind='oak', records=True):
    with stream('console'): return _build(kind, records)
def _build(kind, records):
    clear(); move(); cells = wood(kind); mid = lambda d: (d[0] + d[1]) / 2; at = lambda x, y, z=FLUSH: Matrix.Translation((x, y, z)); c = FRONT + .198
    deck.fixed(light=False); deck.second('tt2', at(D2[0] + .1791, 1.700), True)
    player('cdj1', at(mid(P1), c), 'Seeking Pleasure', 1, '04:18.2', 3, 75); player('cdj2', at(mid(P2), c), 'Kilimanjaro', 2, '02:51.7', 8, 20); mixer('djm', at(mid(MX), c))
    extras.label('annie'); extras.plant(POT); cables(); total = 0
    if records:
        plan = {(0, 0): dict(), (0, 1): dict(out=((.4, 22),)), (1, 0): dict(fill=.80, lean=2), (1, 1): dict(out=((.62, 34),)), (2, 0): dict(out=((.3, 16), (.71, 26))), (2, 1): dict(fill=.74, lean=3, cover='let-it-whip'), (3, 0): dict(fill=.78, lean=2), (3, 1): dict(out=((.24, 40), (.55, 14))), (4, 0): dict(out=((.66, 30),)), (4, 1): dict(out=((.5, 12),)), (5, 0): dict(out=((.2, 18),)), (5, 1): dict(fill=.72, lean=3, cover='annie')}
        for (i, j), k in plan.items(): (a, b), zs = cells[i]; total += extras.shelf(f'lp_{i}_{j}', a, b, zs[j], 100 + i * 7 + j, **k)
    if kind == 'oak':                                                      # the ledge above takes the console's wood; its shape and place stay
        for o in bpy.data.objects:
            if o.name.startswith('ledge_') and o.type == 'MESH' and any(m and 'walnut' in m.name.lower() for m in o.data.materials): o.data.materials.clear(); o.data.materials.append(oak('x')); o.color = (.31, .57, 0, 1)
    bpy.context.view_layer.update(); print('RECORDS', total); return cells

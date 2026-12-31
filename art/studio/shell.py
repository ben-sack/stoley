"""The loft itself: walls, floor, painted joists, the steel window with what is outside it, and the door behind the camera."""
from .common import *

WIN = dict(x0=.74, x1=2.34, z0=1.00, z1=2.72)                            # opening in the back wall, between the records and the desk
THICK, DEEP = .26, .15                                                   # wall, and how far the steel lies back in it
COLS, ROWS = 4, 4
DOOR = (1.55, .92, 2.10)                                                 # middle x, width, height, in the front wall

def wall(name, m, holes=()):
    """One wall in pieces round its openings, the finish running on from piece to piece. holes: (from, to, bottom, top)."""
    along_x = name in ('back', 'front'); a0, a1 = (LEFT - THICK, RIGHT + THICK) if along_x else (FRONT - THICK, BACK + THICK); face = dict(back=BACK, front=FRONT, left=LEFT, right=RIGHT)[name]
    mid = face + THICK / 2 * (1 if name in ('back', 'right') else -1); cuts = []; here = a0
    for h0, h1, z0, z1 in sorted(holes): cuts += [(here, h0, 0, TOP), (h0, h1, 0, z0), (h0, h1, z1, TOP)]; here = h1
    cuts.append((here, a1, 0, TOP))
    for i, (p, q, z0, z1) in enumerate(cuts):
        if q - p < 1e-4 or z1 - z0 < 1e-4: continue
        c, z = (p + q) / 2, (z0 + z1) / 2; s = 2.6; size = (q - p, THICK, z1 - z0) if along_x else (THICK, q - p, z1 - z0)
        box(f'wall_{name}_{i}', size, (c, mid, z) if along_x else (mid, c, z), m, 0, scale=s, grain='z', offs=(c / s, z / s))

def glass(name):
    """Seen through, with a mirror of its own at the edges."""
    if name in MATS: return MATS[name]
    m = mat(name, color=(1, 1, 1), rough=0, two_sided=True); t = m.node_tree; n = t.nodes; g, f, x = n.new('ShaderNodeBsdfGlossy'), n.new('ShaderNodeFresnel'), n.new('ShaderNodeMixShader'); g.inputs['Roughness'].default_value = .02; f.inputs[0].default_value = 1.45; a = n.new('ShaderNodeBsdfTransparent'); a.inputs[0].default_value = (.93, .96, .95, 1)
    t.links.new(f.outputs[0], x.inputs[0]); t.links.new(a.outputs[0], x.inputs[1]); t.links.new(g.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], n['Material Output'].inputs[0]); return m

PLATE = (-1.0, -3.0, 13.0, 10.0, 9.0)                                   # the picture outside: left end, bottom, width, height, distance from the wall
MORE = 7.0
def outside(night):
    """The street, as street.py photographed it from here: see there."""
    X0, Z0, W, H, far = PLATE; m = mat('outside', color=(0, 0, 0), rough=1, emit=(1, 1, 1), emit_tex=f'{os.path.dirname(os.path.abspath(__file__))}/plates/street-{"night" if night else "day"}.jpg', emit_strength=1.0 if night else 1.75); m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0
    o = picture('outside', W, H, m, at(X0 + W / 2, BACK + far, Z0 + H / 2, 0)); o.visible_shadow = o.visible_diffuse = False
    s = picture('outside_sky', W + MORE, 9, m, at(X0 + (W + MORE) / 2, BACK + far - .02, Z0 + H + 4.4, 0)); s.visible_shadow = s.visible_diffuse = False      # above it the colour of its top row, for whoever sits under the window and looks up. A little lower and nearer, or the picture's last row shows as a line
    for l in s.data.uv_layers.active.data: l.uv = (.5, .99)
    m_ = picture('outside_more', MORE, H, m, at(X0 + W + MORE / 2 - .02, BACK + far - .01, Z0 + H / 2, 0)); m_.visible_shadow = m_.visible_diffuse = False      # to the right the street once more, mirrored, for whoever stands at the machines: from there the window looks past its end
    for l in m_.data.uv_layers.active.data: l.uv = (1 - l.uv[0] * MORE / W, l.uv[1])

def window():
    """Steel, four by four. The four middle panes are one sash, hung at its top and pushed open at the bottom."""
    x0, x1, z0, z1 = (WIN[k] for k in ('x0', 'x1', 'z0', 'z1')); w, h = x1 - x0, z1 - z0; X, Y = (x0 + x1) / 2, BACK + DEEP; t = .030; cw, rh = w / COLS, h / ROWS; sash = lambda i, j: i in (1, 2) and j in (1, 2)
    bars = [((t * 1.5, .055, h), (x + s * t * .75, Y, z0 + h / 2)) for x, s in ((x0, 1), (x1, -1))] + [((w, .055, t * 1.5), (X, Y, z)) for z in (z0 + t * .75, z1 - t * .75)]
    bars += [((.028, .046, h), (x0 + i * cw, Y, z0 + h / 2)) for i in (1, 3)] + [((w, .046, .028), (X, Y, z0 + j * rh)) for j in (1, 3)] + [((cw, .042, .024), (x0 + (i + .5) * cw, Y, z0 + 2 * rh)) for i in (0, 3)] + [((.024, .042, rh), (X, Y, z0 + (j + .5) * rh)) for j in (0, 3)]
    boxes('window_steel', bars, WINDOW_STEEL, .003); boxes('window_putty', [((cw - .030, .008, .010), (x0 + (i + .5) * cw, Y - .016, z0 + j * rh + .017)) for i in range(COLS) for j in range(ROWS) if not sash(i, j)], WINDOW_STEEL, .002)
    for i in range(COLS):
        for j in range(ROWS):
            if not sash(i, j): picture('window_pane', cw - .02, rh - .02, glass('st_glass'), at(x0 + (i + .5) * cw, Y + .004, z0 + (j + .5) * rh))
    def opening():                                                        # origin: middle of its hinge; it hangs down from there
        sw, sh = 2 * cw - .034, 2 * rh - .034; b = .036; boxes('window_sash', [((b, .040, sh), (s * (sw - b) / 2, 0, -sh / 2)) for s in (-1, 1)] + [((sw, .040, b), (0, 0, z)) for z in (-b / 2, b / 2 - sh)] + [((.022, .036, sh), (0, 0, -sh / 2)), ((sw, .036, .022), (0, 0, -sh / 2))], WINDOW_STEEL, .003)
        for i in (-1, 1):
            for j in (-.25, -.75): picture('window_pane', sw / 2 - .01, sh / 2 - .01, glass('st_glass'), at(i * sw / 4, .004, sh * j))
        boxes('window_catch', [((.060, .020, .014), (0, -.028, .020 - sh)), ((.014, .050, .014), (0, -.045, .020 - sh))], SILVER, .003)
    a = math.radians(15); placed(opening, at(X, Y + .004, z0 + 3 * rh - .017) @ Matrix.Rotation(a, 4, 'X')); q = 2 * rh - .05; tube('window_stay', [(X, Y - .030, z0 + rh + .016), (X + .004, Y + q * math.sin(a) * .5, z0 + rh + .022), (X, Y + q * math.sin(a) - .02, z0 + 3 * rh - q * math.cos(a))], .005, SILVER, None, 8)
    box('window_sill', (w + .10, DEEP + .085, .045), (X, BACK + DEEP / 2 - .030, z0 - .0205), WHITE, .005, 2, scale=None)

def ceiling():
    box('ceiling', (RIGHT - LEFT + 2 * THICK, BACK - FRONT + 2 * THICK, .05), ((LEFT + RIGHT) / 2, (FRONT + BACK) / 2, TOP + .025), WHITE, 0, scale=None)
    boxes('ceiling_joists', [((.055, BACK - FRONT, .15), (LEFT + .32 + i * .56, (FRONT + BACK) / 2, TOP - .075)) for i in range(8)], WHITE, .004)
    tube('ceiling_conduit', [(RIGHT - .012, 1.84, .28), (RIGHT - .012, 1.84, 1.2), (RIGHT - .012, 1.84, 2.00)], .010, SILVER, None, 8)

def door():
    x, w, h = DOOR; f = .05; boxes('door_frame', [((f, .10, h), (x + s * (w / 2 + f / 2), FRONT - .03, h / 2)) for s in (-1, 1)] + [((w + 2 * f, .10, f), (x, FRONT - .03, h + f / 2))], CHAR, .003); box('door_leaf', (w, .045, h), (x, FRONT - .05, h / 2), CHAR, .002, scale=None)
    tube('door_pull', [(x - w * .40, FRONT - .02, .95), (x - w * .40, FRONT + .03, .97), (x - w * .40, FRONT + .03, 1.23), (x - w * .40, FRONT - .02, 1.25)], .008, SILVER, None, 8)

def build(night, wall_m, floor='wood'):
    wall('back', wall_m, [(WIN['x0'], WIN['x1'], WIN['z0'], WIN['z1'])]); wall('left', wall_m); wall('right', wall_m); wall('front', wall_m, [(DOOR[0] - DOOR[1] / 2, DOOR[0] + DOOR[1] / 2, 0, DOOR[2])])
    if floor == 'wood': boards(LEFT, RIGHT, FRONT, BACK); box('floor_under', (RIGHT - LEFT + 2 * THICK, BACK - FRONT + 2 * THICK, .05), ((LEFT + RIGHT) / 2, (FRONT + BACK) / 2, -.0290), SOFT, 0, scale=None)
    else: box('floor', (RIGHT - LEFT + 2 * THICK, BACK - FRONT + 2 * THICK, .05), ((LEFT + RIGHT) / 2, (FRONT + BACK) / 2, -.025), SLAB, 0, scale=2.6, grain='y', offs=(.13, .42))
    boxes('skirting', [((RIGHT - LEFT, .012, .075), ((LEFT + RIGHT) / 2, BACK - .006, .0375)), ((.012, BACK - FRONT, .075), (RIGHT - .006, (FRONT + BACK) / 2, .0375)), ((.012, BACK - FRONT, .075), (LEFT + .006, (FRONT + BACK) / 2, .0375))], CHAR, .002)
    ceiling(); door(); window(); outside(night)

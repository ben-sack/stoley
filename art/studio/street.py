"""The street outside the window: a real model, photographed once by day and once at dusk. shell.py hangs the pictures nine metres off the wall. No place in particular.

  Blender -b --factory-startup --python street.py -- <day|night> <out.jpg> [width] [samples]

The camera stands where the room's own camera stands and its frame is exactly the hanging picture (PLATE), so everything keeps its size and perspective. The sun is the
room's sun, so the fronts that face us are in open shade and the light comes over the roofs and through the leaves. Haze grows with distance."""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio.common import *
from studio import room, shell

kind, out, *rest = sys.argv[sys.argv.index('--') + 1:]; night = kind == 'night'; WIDE = int(rest[0]) if rest else 1600; SPP = int(rest[1]) if len(rest) > 1 else 192
X0, Z0, W, H, FAR = shell.PLATE; EYE = Vector(room.CAMS['main'][0]); GROUND = -6.6; R = np.random.default_rng(8)

# ------------------------------------------------------------------ materials, all with haze
HAZE = (.066, .050, .066) if night else (.80, .86, .93)
def hazy(name, color, rough=.85, image=None, light=None, thin=0.0, bump=0.0, spread=.10, size=1.6):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; n = t.nodes; L = t.links.new; b = n['Principled BSDF']; b.inputs['Roughness'].default_value = rough; o = n['Material Output']
    q = n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = size; q.inputs['Detail'].default_value = 6; g = n.new('ShaderNodeNewGeometry'); L(g.outputs['Position'], q.inputs['Vector']); r = n.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .3; r.inputs['From Max'].default_value = .7; r.inputs['To Min'].default_value = 1 - spread; r.inputs['To Max'].default_value = 1 + spread; L(q.outputs[0], r.inputs[0])
    v = n.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs[0].default_value = color; L(r.outputs[0], v.inputs['Scale']); L(v.outputs[0], b.inputs['Base Color']); s = b.outputs[0]
    if bump: k = n.new('ShaderNodeBump'); k.inputs['Strength'].default_value = bump; k.inputs['Distance'].default_value = .02; L(q.outputs[0], k.inputs['Height']); L(k.outputs[0], b.inputs['Normal'])
    if thin: tl, mx = n.new('ShaderNodeBsdfTranslucent'), n.new('ShaderNodeMixShader'); tl.inputs[0].default_value = (color[0] * 1.9, color[1] * 1.7, color[2] * .8, 1); mx.inputs[0].default_value = thin; L(s, mx.inputs[1]); L(tl.outputs[0], mx.inputs[2]); s = mx.outputs[0]
    if light: e = n.new('ShaderNodeEmission'); e.inputs[0].default_value = (*light[0], 1); e.inputs[1].default_value = light[1]; s = e.outputs[0]
    c = n.new('ShaderNodeCameraData'); f = n.new('ShaderNodeMath'); f.operation = 'MULTIPLY'; f.inputs[1].default_value = -1 / (300 if night else 330); L(c.outputs['View Distance'], f.inputs[0]); x = n.new('ShaderNodeMath'); x.operation = 'EXPONENT'; L(f.outputs[0], x.inputs[0]); h = n.new('ShaderNodeEmission'); h.inputs[0].default_value = (*HAZE, 1); mx = n.new('ShaderNodeMixShader'); L(x.outputs[0], mx.inputs[0]); L(h.outputs[0], mx.inputs[1]); L(s, mx.inputs[2])
    p = n.new('ShaderNodeLightPath'); z = n.new('ShaderNodeMixShader'); L(p.outputs['Is Camera Ray'], z.inputs[0]); L(s, z.inputs[1]); L(mx.outputs[0], z.inputs[2]); L(z.outputs[0], o.inputs[0]); return m

FRAME = hazy('frame', (.62, .60, .55), .5); TRIM = hazy('trim', (.66, .62, .54)); DARK = hazy('dark', (.05, .052, .055), .5); ROOF = hazy('roof', (.30, .29, .28)); STEEL = hazy('steel', (.42, .43, .44), .45); ROAD = hazy('road', (.10, .10, .105), spread=.2); WALK = hazy('walk', (.38, .37, .35)); GLASS = hazy('glass', (.022, .028, .032), .06, spread=0); CURTAIN = hazy('curtain', (.55, .52, .46)); BLIND = hazy('blind', (.60, .57, .50))
BARK = hazy('bark', (.23, .185, .14), bump=.8, spread=.35, size=5); LEAF = [hazy(f'leaf{i}', c, .55, thin=.42, spread=.25) for i, c in enumerate(((.055, .085, .026), (.075, .100, .030), (.040, .066, .026)))]; DRY = hazy('dry', (.26, .19, .105), .8, thin=.25)
LIT = [hazy(f'lit{i}', (0, 0, 0), light=(c, s)) for i, (c, s) in enumerate((((1, .47, .17), 1.35), ((1, .56, .26), 1.0), ((1, .42, .14), .80), ((.62, .74, 1), .50)))]

def quads(name, F, m):
    """F: many (4 points). One mesh."""
    F = np.asarray(F, float).reshape(-1, 4, 3); me = bpy.data.meshes.new(name); me.from_pydata(F.reshape(-1, 3).tolist(), [], np.arange(len(F) * 4).reshape(-1, 4).tolist()); me.materials.append(m); return link(bpy.data.objects.new(name, me))

# ------------------------------------------------------------------ houses. A front looks to -y
def house(name, x0, x1, y, top, color, floors, first, step, wide, high, lit=(), deep=11.0, turn=0.0, kind='sash'):
    """floors: heights of the window sills. A window is a real hole: reveal, frame, glass, and a curtain or a blind behind it."""
    M = at(x0, y, 0, turn); w = x1 - x0; wall = hazy(name + '_wall', color, bump=.35, spread=.07); xs = [first + i * step for i in range(int((w - first - wide - .3) / step) + 1)]; parts = []; t = .28; before = set(bpy.data.objects); at_ = 0; k = 0
    cuts = [0] + [v for x in xs for v in (x, x + wide)] + [w]; rows = [GROUND] + [v for s in floors for v in (s, s + high)] + [top]
    for j, (a, b) in enumerate(zip(rows, rows[1:])):
        if j % 2 == 0: parts.append(((w, t, b - a), (w / 2, t / 2, (a + b) / 2)))
        else: parts += [((q - p, t, b - a), ((p + q) / 2, t / 2, (a + b) / 2)) for p, q in list(zip(cuts, cuts[1:]))[::2]]
    parts += [((t, deep, top - GROUND), (x, deep / 2 + t, (top + GROUND) / 2)) for x in (t / 2, w - t / 2)]; boxes(name + '_walls', parts, wall, 0); box(name + '_roof', (w - .1, deep, .1), (w / 2, deep / 2 + .1, top - .45), ROOF, 0, scale=None)
    boxes(name + '_cap', [((w + .24, .42, .12), (w / 2, .10, top + .03)), ((w + .10, .10, .09), (w / 2, -.03, top - .42)), ((w + .16, .16, .10), (w / 2, -.05, top - .52))] + [((.16, deep, .10), (x, deep / 2, top + .03)) for x in (.05, w - .05)], TRIM, .01)
    fr, gl, cu, bl, si = [], [], [], [], []; glow = {}
    for s in floors:
        for x in xs:
            c = x + wide / 2; fr += [((.07, .07, high), (x + .035, .20, s + high / 2)), ((.07, .07, high), (x + wide - .035, .20, s + high / 2)), ((wide, .07, .07), (c, .20, s + .035)), ((wide, .07, .07), (c, .20, s + high - .035))] + ([((wide, .08, .055), (c, .19, s + high * .52))] if kind == 'sash' else [((.05, .07, high), (x + wide * i / 3, .20, s + high / 2)) for i in (1, 2)])
            si.append(((wide + .22, .20, .08), (c, -.02, s - .04))); gl.append(((wide - .1, .01, high - .1), (c, .215, s + high / 2))); r = R.random()
            if night and k in lit: glow.setdefault(lit.index(k) % len(LIT), []).append(((wide - .06, .02, high - .06), (c, .50, s + high / 2))); cu += [((wide * .20, .02, high), (x + wide * .12, .34, s + high / 2)), ((wide * .16, .02, high), (x + wide * .90, .34, s + high / 2))]
            elif r < .40: h = high * R.uniform(.25, .7); bl.append(((wide - .08, .02, h), (c, .26, s + high - h / 2)))
            elif r < .75: q = R.uniform(.18, .34); cu += [((wide * q, .03, high), (x + wide * q / 2, .30, s + high / 2)), ((wide * q, .03, high), (x + wide * (1 - q / 2), .30, s + high / 2))]
            k += 1
    boxes(name + '_frames', fr, FRAME, .006); boxes(name + '_sills', si, TRIM, .012); g = boxes(name + '_glass', gl, GLASS, 0)
    if glow or cu or bl: g.data.materials[0] = CLEAR
    for i, p in glow.items(): boxes(name + f'_lit{i}', p, LIT[i], 0)
    if cu: boxes(name + '_curtains', cu, CURTAIN, 0)
    if bl: boxes(name + '_blinds', bl, BLIND, 0)
    box(name + '_room', (w - .7, .05, top - GROUND - 1), (w / 2, 1.6, (top + GROUND) / 2 - .5), DARK, 0, scale=None)
    bpy.context.view_layer.update()
    for o in set(bpy.data.objects) - before: o.matrix_world = M @ o.matrix_world
    return M

CLEAR = hazy('clear', (.02, .025, .03), .05, spread=0); _t = CLEAR.node_tree; _b = _t.nodes['Principled BSDF']; _b.inputs['Alpha'].default_value = .42       # a pane: half mirror, half the room behind it

# ------------------------------------------------------------------ plants
def frond(P, D, L, droop, m, pairs=46, leaf=.42):
    """One feather leaf: a rib bent by its own weight, leaflets that hang from it."""
    D = Vector(D).normalized(); side = D.cross(Vector((0, 0, 1))).normalized(); F = []; at_ = lambda s: Vector(P) + D * L * s * (1 - .12 * s) + Vector((0, 0, -droop * L * s ** 2.2)); w = .018
    for i in range(12): a, b = at_(i / 12), at_((i + 1) / 12); q = side * w * (1 - i / 14); F.append([a - q, a + q, b + q, b - q])
    for i in range(pairs):
        s = .13 + .87 * i / pairs; o = at_(s); T = (at_(min(1, s + .02)) - at_(s - .02)).normalized(); l = leaf * math.sin(math.pi * min(1, .12 + s * .93)) ** .7 * L / 2.4
        for k in (-1, 1): d = (T * R.uniform(.55, .8) + side * k * R.uniform(.7, 1) + Vector((0, 0, R.uniform(-.75, -.15)))).normalized(); q = T * .016 * L / 2.4; mid = o + d * l * .55; end = o + d * l + Vector((0, 0, -.22 * l)); F += [[o - q, o + q, mid + q, mid - q], [mid - q, mid + q, end + q * .15, end - q * .15]]
    return F
def feather_palm(x, y, top, size=1.0, bend=.4):
    n = 26; p = [Vector((x + bend * (i / n) ** 2, y + .2 * bend * (i / n) ** 2, GROUND + (top - GROUND) * i / n)) for i in range(n + 1)]; tube('palm_trunk', [tuple(v) for v in p], .135 * size, BARK, None, 10); c = p[-1]; lathe('palm_shaft', [(.13 * size, -.75), (.155 * size, -.55), (.10 * size, .15), (0, .3)], tuple(c), LEAF[1], 20); G = {0: [], 1: [], 2: [], 3: []}
    for i in range(30):
        a = i * 2.39996 + R.uniform(-.2, .2); e = 1.25 - 1.95 * (i / 30) ** .9 + R.uniform(-.1, .1); d = (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)); G[3 if i > 27 else int(R.integers(3))] += frond(c + Vector((0, 0, .1)), d, R.uniform(2.1, 2.8) * size, R.uniform(.38, .62) + .15 * (i / 30), None)
    for k, F in G.items():
        if F: quads('palm_leaves', F, DRY if k == 3 else LEAF[k])
def fan_palm(x, y, top, size=1.0, bend=.3):
    """Tall and thin, a ball of fans, and under it the skirt of old ones."""
    n = 20; p = [(x + bend * math.sin(i / n * 1.6), y, GROUND + (top - GROUND) * i / n) for i in range(n + 1)]; tube('fan_trunk', p, .15 * size, BARK, None, 8); c = Vector(p[-1]); G = {0: [], 1: [], 2: [], 3: []}
    for i in range(64):
        old = i >= 44; a = i * 2.39996; e = R.uniform(-1.45, -.95) if old else 1.35 - 2.1 * (i / 44) + R.uniform(-.12, .12); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); o = c + Vector((0, 0, -R.uniform(0, 1.5) * size if old else 0)); L = R.uniform(.55, 1.0) * size * (.45 if old else 1); hub = o + d * L; side = d.cross(Vector((0, 0, 1))).normalized(); up = side.cross(d).normalized(); F = [[o - side * .012, o + side * .012, hub + side * .008, hub - side * .008]]; r = R.uniform(.55, .78) * size; roll = R.uniform(-.5, .5)
        for j in range(26): t = (j / 25 - .5) * math.pi * 1.35; v = (d * math.cos(t) + (side * math.cos(roll) + up * math.sin(roll)) * math.sin(t)).normalized(); q = v.cross(up).normalized() * .021 * size; m = hub + v * r * .62; end = hub + v * r + Vector((0, 0, -r * R.uniform(.12, .38))); F += [[hub, hub, m + q, m - q], [m - q, m + q, end + q * .1, end - q * .1]]
        G[3 if old else int(R.integers(3))] += F
    for k, F in G.items():
        if F: quads('fan_leaves', F, DRY if k == 3 else LEAF[k])
def tree(x, y, top, wide, n=26000):
    c = Vector((x, y, top - wide * .55)); tube('tree_trunk', [(x, y, GROUND), (x + .1, y, GROUND + 2.5), tuple(c)], .16, BARK, None, 8); blobs = [(c + Vector((R.normal(0, .26), R.normal(0, .26), R.normal(0, .15))) * wide, R.uniform(.10, .23) * wide) for _ in range(60)]
    for k in range(3):
        F = []
        for _ in range(n // 3):
            b, r = blobs[int(R.integers(len(blobs)))]; v = Vector(R.normal(0, 1, 3)).normalized(); p = b + v * r * R.uniform(.55, 1.12); u = Vector(R.normal(0, 1, 3)).normalized(); q = u.cross(v + Vector((0, 0, .4))).normalized(); s = R.uniform(.030, .052); F.append([p - u * s, p + q * s * .5, p + u * s, p - q * s * .5])
        quads('tree_leaves', F, LEAF[k])

# ------------------------------------------------------------------ the place. Through the window one sees, from here, x from .22 to .63 of the distance and heights from -.19 to +.25 of it
box('road', (300, 9.5, .2), (0, 13, GROUND - .1), ROAD, 0, scale=None); box('walk_far', (300, 3.2, .3), (0, 19.4, GROUND), WALK, 0, scale=None); box('ground', (900, 700, .1), (0, 370, GROUND - .25), ROOF, 0, scale=None)
house('a', -9, 9.1, 21.0, 2.95, (.60, .46, .33), (-5.6, -2.55, .15), .75, 2.35, 1.10, 1.55, (8, 20))
house('b', 9.25, 24, 21.6, 1.15, (.63, .55, .43), (-5.4, -1.75), .85, 2.6, 1.75, 1.35, (6, 8), kind='casement')
house('c', 13.5, 27, 47, 6.4, (.42, .30, .235), (-6, -3, -.2, 2.6), .9, 2.5, 1.15, 1.6, (13, 16, 17, 20)); house('d', 14, 26.5, 63, 4.6, (.62, .60, .55), (-5, -2, 1.2), .9, 2.4, 1.2, 1.5, (6, 9, 11, 12)); house('e', 34, 62, 92, 13.5, (.50, .47, .43), (-3, .5, 4, 7.4, 10.2), 1.2, 3.1, 1.7, 1.8, (18, 22, 25, 29, 31, 34, 36, 39, 40, 43), kind='casement'); house('f', 58, 84, 128, 11, (.60, .55, .48), (-3, 1, 4.6, 7.8), 1.2, 3.2, 1.8, 1.9, (12, 15, 17, 21, 24, 27, 29, 30))
boxes('roof_things', [((1.5, 1.1, .95), (6.3, 24.0, 3.0)), ((.5, .5, 1.4), (4.3, 23.4, 3.2)), ((1.9, 1.4, .8), (11.6, 25.0, 1.1)), ((1.6, 1.3, .9), (20.5, 28, 1.2))], STEEL, .02); [tube('vent', [(x, y, z), (x, y, z + 1.0)], .06, STEEL, None, 6) for x, y, z in ((7.6, 23, 2.5), (10.4, 23.2, .7), (12.9, 23.6, .7), (5.4, 22.6, 2.5))]
boxes('downpipe', [((.09, .09, 9), (9.0, 20.94, -1.8)), ((.09, .09, 7), (15.6, 21.5, -2.5))], TRIM, .02); tube('line_a', [(-6, 17.4, 2.0), (4, 17.4, 1.35), (12, 17.4, 1.55), (24, 17.4, 2.3)], .012, DARK, None, 6); tube('line_b', [(-6, 17.6, 1.6), (4, 17.6, .90), (12, 17.6, 1.10), (24, 17.6, 1.9)], .012, DARK, None, 6)
hill = []; hx = np.linspace(-150, 700, 90); hz = 12 + 15 * np.sin(hx / 95) + 7 * np.sin(hx / 31 + 1) + 3 * np.sin(hx / 11); hill = [[(a, 560, -20), (b, 560, -20), (b, 560, q), (a, 560, p)] for a, b, p, q in zip(hx, hx[1:], hz, hz[1:])]; quads('hills', hill, hazy('hill', (.16, .17, .12)))
feather_palm(4.45, 17.6, 3.55, 1.0, .45); feather_palm(9.75, 18.0, 2.75, .92, -.35); fan_palm(12.9, 34, 7.7, 1.25, .5); fan_palm(20.3, 41, 9.3, 1.25, -.4); fan_palm(31.5, 58, 10.5, 1.3, .4); fan_palm(37.5, 74, 14.5, 1.35, .6); fan_palm(25.0, 70, 12.6, 1.3, .3)
tree(7.1, 17.2, -.35, 3.6); tree(3.0, 17.0, -1.0, 3.4); tree(12.3, 17.6, -.9, 3.2); tree(24, 40, 1.8, 6, 16000); tree(30, 52, 2.6, 7, 16000)

# ------------------------------------------------------------------ light
w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; n = w.node_tree.nodes; L = w.node_tree.links.new; bg = n['Background']; g = n.new('ShaderNodeTexCoord'); s = n.new('ShaderNodeSeparateXYZ'); L(g.outputs['Generated'], s.inputs[0]); r = n.new('ShaderNodeValToRGB'); L(s.outputs[2], r.inputs[0]); L(r.outputs[0], bg.inputs[0]); E = r.color_ramp.elements; E[0].position, E[1].position = 0, .55
if night: stops = ((0, (.30, .135, .085)), (.07, (.215, .125, .135)), (.18, (.080, .080, .145)), (.55, (.018, .028, .075)))
else: stops = ((0, (.90, .93, .97)), (.10, (.74, .84, .97)), (.28, (.47, .66, .93)), (.55, (.22, .42, .80)))
E[0].color, E[1].color = (*stops[0][1], 1), (*stops[-1][1], 1)
for p, c in stops[1:-1]: E.new(p).color = (*c, 1)
lp = n.new('ShaderNodeLightPath'); mr = n.new('ShaderNodeMapRange'); L(lp.outputs['Is Camera Ray'], mr.inputs[0]); mr.inputs[3].default_value, mr.inputs[4].default_value = (.62, .62) if night else (2.7, 1.02); L(mr.outputs[0], bg.inputs[1])      # the eye is set for the room and the shade: the sky is nearly blown
if not night:                                                            # thin high cloud, and the sun of the room
    q = n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = 3.2; q.inputs['Detail'].default_value = 8; mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 5); L(g.outputs['Generated'], mp.inputs[0]); L(mp.outputs[0], q.inputs[0]); k = n.new('ShaderNodeMapRange'); k.inputs[1].default_value, k.inputs[2].default_value, k.inputs[4].default_value = .50, .78, .75; L(q.outputs[0], k.inputs[0]); mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(k.outputs[0], mx.inputs[0]); L(r.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (.96, .97, 1, 1); L(mx.outputs[2], bg.inputs[0]); room.sun(7.5)
else:
    for x, y in ((1.5, 17.8), (13.6, 17.9), (24, 36), (33, 50)): light('street_lamp', 'POINT', (x, y - 2.5, GROUND + 4.2), 75 if y < 20 else 260, .15, (1, .62, .30)).visible_camera = False

# ------------------------------------------------------------------ camera: its frame is the picture
c = bpy.data.cameras.new('cam'); o = link(bpy.data.objects.new('cam', c)); o.location = EYE; o.rotation_euler = (math.pi / 2, 0, 0); scene.camera = o; d = BACK + FAR - EYE.y; c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36; c.lens = 36 * d / W; c.shift_x = (X0 + W / 2 - EYE.x) / W; c.shift_y = (Z0 + H / 2 - EYE.z) / W; c.clip_end = 2000; c.dof.use_dof = True; c.dof.focus_distance = 3.4; c.dof.aperture_fstop = c.lens / 1000 / .0060        # the room is in focus, the street is not
gpu('street ' + kind); k = scene.cycles; k.samples = SPP; k.use_adaptive_sampling = True; k.max_bounces = 6; k.transparent_max_bounces = 24; scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'; scene.view_settings.exposure = 0
scene.render.resolution_x, scene.render.resolution_y = WIDE, round(WIDE * H / W); i = scene.render.image_settings; i.file_format = 'JPEG'; i.quality = 92; scene.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)

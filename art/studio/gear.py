"""What stands and hangs in the studio. No maker, no logo, no readable word on anything new; his own name only where it is his own sign or sleeve.
Everything is built round its own origin with its front to -Y, standing on z 0, unless it says otherwise. room.py places it."""
import json
from .common import *
from scene import games_kit
from scene.modules import tv, wall_games

F = (math.pi / 2, 0, 0)                                                  # turns a lathe's axis to the front
SITE = PUBLIC + 'site/'

# ------------------------------------------------------------------ the desk
DESK = (1.76, .86, .74)                                                  # width, depth, height
BRIDGE = (.945, .30)                                                     # top of the shelf the loudspeakers stand on, and its depth
def desk(wood):
    """Back edge at y 0. A 38 mm top on a welded frame; behind, a raised shelf with room for rack gear under it."""
    w, d, h = DESK; t = .038; box('desk_top', (w, d, t), (0, -d / 2, h - t / 2), wood, .004, 3, scale=1.8, grain='x')
    s = .040; zt = h - t; X = w / 2 - .10
    boxes('desk_frame', [((s, s, zt), (sx * X, y, zt / 2)) for sx in (-1, 1) for y in (-.09, -d + .09)] + [((s, d - .22, s), (sx * X, -d / 2, z)) for sx in (-1, 1) for z in (zt - s / 2, .10)] + [((2 * X, s, s), (0, y, zt - s / 2)) for y in (-.09, -d + .09)] + [((2 * X, .025, .10), (0, -.09, .36))], CHAR, .003)
    boxes('desk_feet', [((.05, .05, .008), (sx * X, y, .004)) for sx in (-1, 1) for y in (-.09, -d + .09)], SOFT, .001)
    boxes('desk_tray', [((1.20, .12, .004), (0, -.16, .565)), ((1.20, .004, .06), (0, -.10, .595)), ((1.20, .004, .06), (0, -.22, .595))], CHAR, .001)
    z, bd = BRIDGE; box('bridge_top', (w - .06, bd, .024), (0, -bd / 2 - .01, z - .012), wood, .003, 2, scale=1.8, grain='x')
    boxes('bridge_legs', [((.006, bd - .03, z - .024 - h), (x, -bd / 2 - .01, (z - .024 + h) / 2)) for x in (-(w - .10) / 2, -.285, .285, (w - .10) / 2)], CHAR, .001)

def rack(name, w, units, parts, lamps):
    """A unit under the shelf: brushed or black face, knobs, a row of lamps. Origin on the desk, face at y 0."""
    h = .044 * units; box(name + '_case', (w - .03, .22, h - .004), (0, .115, h / 2 + .004), CASE, .002, 1, scale=None); box(name + '_face', (w, .005, h - .002), (0, 0, h / 2 + .004), parts['face'], .0012, 1, scale=None)
    for x, r in parts['knobs']: lathe(name + '_knob', [(0, 0), (r, 0), (r, .003), (r * .84, .004), (r * .78, .016), (r * .68, .018), (0, .018)], (x, -.0025, h / 2 + .004), parts['knob'], 28, rot=F); box(name + '_mark', (.0012, .0006, r * .55), (x, -.0212, h / 2 + .004 + r * .42), WHITE if parts['knob'] is SOFT else SOFT, 0, scale=None)
    boxes(name + '_lamps_a', [((.0045, .002, .0045), (x, -.0030, z * h + .004)) for x, z in lamps[0]], AMBER, .0004); boxes(name + '_lamps_g', [((.0045, .002, .0045), (x, -.0030, z * h + .004)) for x, z in lamps[1]], mat('st_green_led', color=(.02, .06, .03), rough=.4, emit=(.18, .9, .35), emit_strength=2.2), .0004)
    boxes(name + '_screws', [((.006, .002, .006), (sx * (w / 2 - .012), -.003, z)) for sx in (-1, 1) for z in (.016, h - .008)], SILVER, .0015)

def racks():
    sil = dict(face=SILVER, knob=SOFT, knobs=[(-.15, .010), (-.115, .010), (-.08, .010), (.06, .010), (.155, .016)]); blk = dict(face=CASE, knob=SILVER, knobs=[(-.19 + i * .042, .009) for i in range(6)] + [(.175, .015)])
    placed(lambda: rack('rack_a', .44, 1, sil, ([(-.02 + i * .008, .5) for i in range(2)], [(-.044 + i * .008, .5) for i in range(3)])), at(-.525, -.285, DESK[2] + .002)); placed(lambda: rack('rack_b', .44, 1, blk, ([(.10 + i * .008, .65) for i in range(3)], [(.076 + i * .008, .35) for i in range(5)])), at(-.525, -.285, DESK[2] + .049))
    placed(lambda: rack('rack_c', .44, 2, dict(face=CASE, knob=SOFT, knobs=[(-.18 + i * .05, .013) for i in range(5)] + [(.165, .024)]), ([(.075 + i * .008, .62) for i in range(4)], [(.075 + i * .008, .38) for i in range(3)])), at(.525, -.285, DESK[2] + .002))

def opening(o, holes, depth):
    """Sinks round openings, (x, z, radius) in the room of the piece, into the front of a panel that looks to -y."""
    bm = bmesh.new()
    for x, z, r in holes: bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=r, radius2=r, depth=depth * 2, matrix=Matrix.Translation((x, min(v.co.y for v in o.data.vertices) + o.location.y, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    me = bpy.data.meshes.new('cutter'); bm.to_mesh(me); bm.free(); c = bpy.data.objects.new('cutter', me); scene.collection.objects.link(c); m = o.modifiers.new('openings', 'BOOLEAN'); m.object = c; m.solver = 'EXACT'; bpy.context.view_layer.update()
    new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.remove(m); own = o.data.materials[0]; o.data = new; new.materials.clear(); new.materials.append(own); new.polygons.foreach_set('material_index', [0] * len(new.polygons)); new.shade_smooth(); new.set_sharp_from_angle(angle=math.radians(35)); bpy.data.objects.remove(c)

def nearfield(M):
    """A two-way studio monitor, 21 x 26 x 34 cm, on a foam wedge: shallow horn round the tweeter, paper cone, a slot port along the bottom."""
    W, D, H = .212, .262, .338; z0 = .032; f = -D / 2
    def make():
        box('nf_pad', (W - .012, D - .02, z0), (0, 0, z0 / 2), RUBBER, .003, 1, scale=None); box('nf_case', (W, D - .018, H), (0, .009, z0 + H / 2), CASE, .007, 3, scale=None); panel_ = box('nf_baffle', (W - .002, .024, H - .002), (0, f + .012, z0 + H / 2), CHAR, .009, 4, scale=None)
        wz, tz = z0 + .130, z0 + .262; opening(panel_, [(0, wz, .080), (0, tz, .050)], .0225)
        lathe('nf_ring', [(.0865, -.002), (.0865, .003), (.0840, .0045), (.0800, .0045), (.0785, .002)], (0, f, wz), SOFT, 64, rot=F)
        lathe('nf_surround', [(.0785, .0020), (.0760, .0062), (.0710, .0072), (.0665, .0050), (.0650, .0010)], (0, f, wz), RUBBER, 64, rot=F); lathe('nf_cone', [(.0650, .0010), (.0450, -.0090), (.0260, -.0170)], (0, f, wz), CONE_G, 64, rot=F, smooth=60); lathe('nf_dust', [(.0265, -.0170), (.0200, -.0105), (.0110, -.0070), (0, -.0058)], (0, f, wz), CONE_G, 48, rot=F, smooth=60)
        lathe('nf_horn', [(.0560, .0012), (.0540, .0030), (.0500, .0022), (.0360, -.0030), (.0200, -.0085), (.0165, -.0100)], (0, f, tz), SOFT, 64, rot=F, smooth=50); lathe('nf_dome', [(.0168, -.0098), (.0130, -.0040), (.0070, -.0008), (0, 0)], (0, f, tz), mat('st_dome', color=(.10, .10, .105), rough=.32, metal=.6), 40, rot=F, smooth=60)
        for x, z in [(a * .0825, wz + b * .0825) for a, b in ((.72, .72), (-.72, .72), (.72, -.72), (-.72, -.72))]: lathe('nf_screw', [(0, .0050), (.0032, .0050), (.0036, .0030)], (x, f, z), SILVER, 12, rot=F)
        box('nf_port', (W * .62, .004, .016), (0, f - .0005, z0 + .024), mat('st_hole', color=(.003, .003, .003), rough=1), .006, 3, scale=None); lathe('nf_led', [(0, 0), (.0022, 0), (0, .0015)], (.084, f - .0008, z0 + .024), AMBER, 10, rot=F)
    placed(make, M)
CONE_G = mat('st_cone', color=(.050, .050, .052), rough=.75)

def arrangement():
    """The picture on the display: an arrangement in lanes, as any such program draws it. No product's screen, and nothing to read on it."""
    w, h = 1920, 1080; r = np.random.default_rng(21); a = np.full((h, w, 3), (.013, .0135, .0145)); R = lambda x0, y0, x1, y1, c, k=1.0: a.__setitem__((slice(int(h - y1), int(h - y0)), slice(int(x0), int(x1))), a[int(h - y1):int(h - y0), int(x0):int(x1)] * (1 - k) + np.array(c) * k)
    R(0, 0, w, 64, (.030, .031, .033)); R(0, 64, 250, 840, (.024, .025, .027)); R(0, 840, w, h, (.019, .020, .021)); [R(700 + i * 58, 18, 740 + i * 58, 46, c) for i, c in enumerate(((.10, .10, .10), (.55, .19, .035), (.42, .03, .02)))]; R(930, 14, 1130, 50, (.006, .006, .007)); [R(950 + i * 26, 24, 966 + i * 26, 40, (.62, .30, .07)) for i in range(6)]
    for i in range(33): x = 250 + i * 52; R(x, 64, x + (2 if i % 4 == 0 else 1), 840, (.055, .056, .058), .8 if i % 4 == 0 else .4)
    tone = [(.60, .20, .045), (.62, .33, .08), (.48, .43, .33), (.10, .24, .23), (.42, .055, .035), (.27, .29, .28), (.13, .17, .24), (.52, .28, .14)]
    plan = [[(0, 32)], [(4, 12), (14, 32)], [(8, 16), (18, 30)], [(0, 6), (8, 24), (26, 32)], [(12, 16), (20, 32)], [(2, 10), (16, 26)], [(8, 9), (12, 13), (15, 16), (20, 21), (24, 25), (28, 32)], [(16, 32)]]
    for k, spans in enumerate(plan):
        y = 84 + k * 94; R(0, y + 88, w, y + 90, (.008, .008, .009)); c = np.array(tone[k]); R(14, y + 12, 26, y + 72, c * .8); R(40, y + 16, 150, y + 24, (.16, .16, .16)); R(40, y + 44, 205, y + 50, (.06, .06, .06)); R(40, y + 44, 40 + r.integers(70, 150), y + 50, (.24, .24, .23))
        for s, e in spans:
            for q in range(s, e, 4 if k < 6 else 8):
                x0, x1 = 252 + q * 52, 250 + min(q + (4 if k < 6 else 8), e) * 52 - 2; R(x0, y, x1, y + 84, c * .34); R(x0, y, x1, y + 14, c * .85); n = int((x1 - x0) // 4); p = np.arange(n)
                beat = np.exp(-((p * 4 / 52) % (1 if k in (0, 4) else .5 if k == 1 else 2)) * (5 if k < 2 else 1.6)); amp = np.clip(beat * r.uniform(.6, 1, n) * (1 if k != 5 else .6), .05, 1)
                if k in (3, 7): [R(x0 + 6 + j * 24, y + 24 + ((j * 7 + k * 3) % 5) * 11, x0 + 24 + j * 24, y + 31 + ((j * 7 + k * 3) % 5) * 11, np.minimum(1, c * 1.5)) for j in range(int((x1 - x0 - 10) // 24))]
                else: [R(x0 + 4 * i, y + 49 - 30 * v, x0 + 4 * i + 3, y + 49 + 30 * v, np.minimum(1, c * 1.35)) for i, v in enumerate(amp)]
    R(986, 64, 989, 840, (.85, .80, .70))
    for i in range(14):
        x = 30 + i * 132; R(x, 860, x + 118, h - 14, (.030, .031, .033)); R(x + 52, 884, x + 56, h - 30, (.008, .008, .008)); y = 905 + r.integers(0, 80); R(x + 40, y, x + 68, y + 16, (.34, .34, .33)); t = r.integers(910, 990); R(x + 86, t, x + 96, h - 30, (.12, .32, .15)); R(x + 86, t, x + 96, t + 14, (.62, .34, .06))
    return paint('arrangement', a)

def display():
    """32 inches, thin, on one plate foot. Origin on the shelf, under its middle."""
    w, h = .708, .398; cz = .062 + h / 2; box('dis_case', (w + .012, .014, h + .012), (0, .007, cz), CASE, .004, 2, scale=None); box('dis_back', (.36, .030, .22), (0, .028, cz), CASE, .010, 3, scale=None)
    m = mat('st_display', color=(.006, .006, .007), rough=.28, emit=(1, 1, 1), emit_tex=arrangement(), emit_strength=2.0); picture('display_picture', w, h, m, at(0, -.0006, cz)); box('dis_neck', (.060, .012, .20), (0, .050, .10), CASE, .003, 2, scale=None); box('dis_foot', (.24, .17, .007), (0, .035, .0035), CASE, .003, 2, scale=None)

# ------------------------------------------------------------------ on the desk
def keyboard():
    """A low computer keyboard and a mouse. Origin: middle of the keyboard."""
    box('kb_body', (.285, .108, .010), (0, 0, .007), SILVER, .003, 2, scale=None, rot=(math.radians(2), 0, 0)); keys = []
    for r, n in enumerate((14, 14, 13, 12, 7)):
        u = .272 / n; keys += [((u - .0032, .0155, .004), (-.136 + u * (i + .5), .040 - r * .0190, .0135 - r * .0006)) for i in range(n)]
    boxes('kb_keys', keys, CASE, .001); m = lathe('mouse', [(0, 0), (.95, 0), (1, .12), (.98, .36), (.88, .66), (.68, .87), (.38, .97), (0, 1)], (0, 0, 0), CASE, 48, smooth=60); m.data.transform(Matrix.Diagonal((.030, .054, .030, 1))); m.matrix_world = at(.215, -.010, .001, .12)

def headphones():
    """Closed studio headphones put down on their side, cups folded in, the band towards +y."""
    n = 24; arc = [(.088 * math.cos(math.pi * i / n), .030 + .128 * math.sin(math.pi * i / n), .046) for i in range(n + 1)]
    tube('hp_band', arc, .0050, SILVER, None, 8); pad = tube('hp_pad', arc[4:-4], .0135, SOFT, None, 10)
    for s in (-1, 1):
        def cup():
            for nm, prof, m in (('hp_cup', [(0, .027), (.026, .026), (.036, .020), (.041, .008), (.041, 0), (.038, -.003)], CASE), ('hp_disc', [(0, .0290), (.021, .0285), (.023, .0262)], SILVER), ('hp_cushion', [(.036, -.002), (.045, -.006), (.046, -.016), (.040, -.024), (.028, -.024), (.023, -.016), (.022, -.008), (0, -.008)], SOFT)): o = lathe(nm, prof, (0, 0, 0), m, 48, smooth=50); o.data.transform(Matrix.Diagonal((1.12, .92, 1, 1)))
            tube('hp_yoke', [(-.047, 0, .006), (-.050, 0, .026), (-.030, 0, .037), (0, 0, .038), (.030, 0, .037), (.050, 0, .026), (.047, 0, .006)], .0032, SILVER, None, 8)
        placed(cup, at(s * .070, .018, .048, 0) @ Matrix.Rotation(s * math.radians(78), 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'Z'))

def notebook():
    """Open, half written in: ruled lines and a pattern in small squares, nothing to read. A pencil across it."""
    n = 700; y, x = np.mgrid[0:n, 0:n]; a = np.tile(np.array((.66, .62, .53)), (n, n, 1)); r = np.random.default_rng(4); a[(y % 50 < 2)] = (.42, .44, .46)
    for k in range(4):
        for i in range(16):
            x0, y0 = 60 + i * 36, 420 + k * 50; on = (i % 4 == 0, i % 4 == 2, i % 8 == 4, i in (0, 3, 7, 10, 14))[k]; q = (abs(x - x0 - 12) < 13) & (abs(y - y0 - 14) < 13); e = q & ~((abs(x - x0 - 12) < 11) & (abs(y - y0 - 14) < 11)); a[q if on else e] = (.05, .05, .06)
    for k in range(5):                                                    # a line or two by hand
        t = np.linspace(0, 1, 500); X = 60 + t * r.uniform(260, 520); Y = 330 - k * 50 + 7 * np.sin(t * 90 + k) * np.sin(t * 23) + 3 * np.sin(t * 9); a[Y.astype(int), X.astype(int)] = a[Y.astype(int) + 1, X.astype(int)] = (.07, .07, .09)
    pg = mat('st_page', col=paint('page', a), rough=.9); plain = mat('st_page_plain', color=(.62, .58, .50), rough=.9); w, d = .148, .210
    box('nb_cover', (2 * w + .008, d + .006, .004), (0, 0, .002), mat('st_nb_cover', color=(.16, .022, .016), rough=.7), .001, 1, scale=None)
    for s in (-1, 1):
        bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); N = 14; g = [[bm.verts.new((s * w * i / N, d * (j - .5), .0045 + .0085 * math.sin(math.pi * min(1, i / N * 1.25)) ** .7 * (1 - .55 * i / N))) for i in range(N + 1)] for j in (0, 1)]
        for i in range(N):
            f = bm.faces.new((g[0][i], g[0][i + 1], g[1][i + 1], g[1][i])[::s])
            for l in f.loops: l[uv].uv = ((l.vert.co.x / w) if s > 0 else 1 + l.vert.co.x / w, l.vert.co.y / d + .5)
        finish(bm, 'nb_pages', pg if s > 0 else plain, (0, 0, 0), None, None, 'z', 60)
    tube('nb_pencil', [(-.03, -.085, .0165), (.10, .045, .0150)], .0036, AMBER_PAINT, None, 6)
AMBER_PAINT = mat('st_pencil', color=(.60, .27, .05), rough=.45)

def desk_lamp(on):
    """An arm lamp clamped to the desk's back corner. Origin: on the desk at the clamp. The head reaches to +x, -y."""
    A, B, H = Vector((0, 0, .030)), Vector((-.05, -.02, .455)), Vector((.33, -.29, .640)); lathe('dl_clamp', [(0, 0), (.026, 0), (.026, .012), (.012, .016), (.012, .034), (0, .034)], (0, 0, 0), CHAR, 32); box('dl_jaw', (.045, .05, .06), (0, .01, -.030), CHAR, .004, 2, scale=None)
    for d in (-.011, .011): e = Vector((d, d * .6, 0)); tube('dl_arm', [A + e, B + e], .0042, CHAR, None, 8); tube('dl_arm', [B + e, H + e * .6], .0042, CHAR, None, 8)
    for p in (A, B, H): lathe('dl_joint', [(0, -.017), (.012, -.017), (.012, .017), (0, .017)], p, SILVER, 24, rot=(math.pi / 2, 0, .5))
    aim = Vector((.62, -.52, 0)); q = (H - aim).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    def head():
        m = mat('st_shade', color=(.020, .021, .022), rough=.40, two_sided=True); lathe('dl_shade', [(.019, .078), (.023, .070), (.026, .035), (.046, .012), (.068, -.030), (.0665, -.030), (.045, .010), (.024, .033)], (0, 0, 0), m, 56); lathe('dl_cap', [(0, .086), (.014, .085), (.019, .078)], (0, 0, 0), m, 40)
        lathe('dl_inside', [(.0655, -.0295), (.0445, .008), (.022, .030), (0, .032)], (0, 0, 0), WHITE, 56); lathe('dl_bulb', [(0, -.022), (.014, -.018), (.021, -.004), (.017, .012), (.010, .024)], (0, 0, 0), BULB if on else mat('st_bulb_off', color=(.8, .78, .72), rough=.35), 28, smooth=60)
        if on: l = light('L_desk', 'SPOT', (0, 0, -.026), 48, .022, (1, .70, .42), (0, 0, -1), 125, .55)
    placed(head, Matrix.Translation(H) @ q)

# ------------------------------------------------------------------ the chair
def chair(whole=False):
    """A swivel chair without arms: a seat in thick bottle-green wool, a low curved back in the same cloth held by one bent aluminium blade, five aluminium arms on castors. Its back is at +y."""
    alu = mat('st_chair_alu', color=(.62, .62, .615), rough=.22, metal=1.0)
    for k in range(5):
        a = math.radians(18 + 72 * k); r = empty('ch_arm', (0, 0, 0), a); b = box('ch_spoke', (.275, .050, .024), (.160, 0, .098), alu, .009, 4, parent=r, scale=None)
        for v in b.data.vertices: t = (v.co.x + .1375) / .275; v.co.y *= 1 - .48 * t; v.co.z = v.co.z * (1 - .30 * t) - .030 * t * t
        x = .288; lathe('ch_pin', [(0, 0), (.006, 0), (.006, .030), (0, .030)], (x, 0, .046), alu, 12, parent=r); t = .5 + k * 1.3
        for q in (-1, 1): lathe('ch_wheel', [(0, -.009), (.021, -.009), (.0270, -.006), (.0275, 0), (.0270, .006), (.021, .009), (0, .009)], (x + .020 * math.cos(t) + q * .014 * math.sin(t), .020 * math.sin(t) - q * .014 * math.cos(t), .0275), RUBBER, 28, parent=r, rot=(math.pi / 2, 0, t))
        box('ch_fork', (.034, .012, .030), (x + .012 * math.cos(t), .012 * math.sin(t), .040), SOFT, .005, 2, parent=r, rot=(0, 0, t), scale=None)
    lathe('ch_hub', [(0, .070), (.034, .070), (.038, .080), (.034, .116), (.028, .124), (.028, .270), (.025, .273), (0, .273)], (0, 0, 0), alu, 48); lathe('ch_piston', [(.0150, .270), (.0150, .405)], (0, 0, 0), CHROME, 32); lathe('ch_plate', [(0, .392), (.030, .392), (.085, .408), (.090, .416), (0, .416)], (0, 0, 0), alu, 48)
    tube('ch_lever', [(.05, -.01, .404), (.16, -.02, .402), (.235, -.02, .396)], .0045, alu, None, 8)
    dish = lambda x, y, z: (x * (1 - .08 * (y + .24)), y, z + .018 * (x / .25) ** 2 - .022 * max(0, -y - .13) / .10 + (.006 * math.cos(x * 9) * math.cos(y * 9) if z > .02 else 0)); cushion('ch_seat', (.500, .485, .092), WOOL_G, .34, .34, dish, 96, 36, .42); cushion('ch_shell', (.470, .455, .022), SOFT, .3, .34, lambda x, y, z: (lambda q: (q[0], q[1], q[2] - .046))(dish(x, y, z))); s_ = [o for o in bpy.data.objects if o.name.startswith(('ch_seat', 'ch_shell'))]
    for o in s_: o.location.z += .470
    seam = lambda t: (math.copysign(abs(math.cos(t)) ** .34, math.cos(t)) * .2515, math.copysign(abs(math.sin(t)) ** .34, math.sin(t)) * .2440); loop_ = [(lambda x, y: tuple(Vector(dish(x, y, 0)) + Vector((0, 0, .478))))(*seam(2 * math.pi * i / 72)) for i in range(73)]; tube('ch_piping', loop_, .0032, WOOL_G, None, 6)
    U, V = 112, 28; A = math.radians(66); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); rows = []                      # the back: a block bent round the sitter
    def place(u, th, h): a = u * A; f = 1 - .34 * abs(u) ** 2.4; z = h * f + .012 * abs(u); lean = .20 * (z + .12); rx, ry = .262 + th, .240 + th; return (rx * math.sin(a), ry * math.cos(a) + lean - .010, .688 + z)
    for i in range(U + 1):
        u = 2 * i / U - 1; e = max(0, 1 - max(0, (abs(u) - .82) / .18) ** 2) ** .5; e = max(e, .05); rows.append([bm.verts.new(place(u, .033 * e * (1 - .10 * abs(math.cos(1.5 * math.pi * u)) ** 40) * math.copysign(abs(math.cos(t)) ** .55, math.cos(t)), .122 * (.45 + .55 * e) * math.copysign(abs(math.sin(t)) ** .42, math.sin(t)))) for t in (2 * math.pi * j / V for j in range(V))])
    for i in range(U):
        for j in range(V):
            f = bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][(j + 1) % V], rows[i][(j + 1) % V]))
            for l, (q, w) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (1.55 * q / U, 1.35 * w / V)
    bm.faces.new(rows[0]); bm.faces.new(rows[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); finish(bm, 'ch_back', WOOL_G, (0, 0, 0), None, None, 'y', 60)
    if whole:                                                             # the piping runs right round the back
        edge = lambda u, q: place(u, 0, .1225 * q * (.45 + .55 * max(.05, max(0, 1 - max(0, (abs(u) - .82) / .18) ** 2) ** .5))); us = [i / 40 for i in range(-40, 41)]; loop_ = [edge(u, 1) for u in us] + [edge(u, -1) for u in us[::-1]]; tube('ch_back_piping', loop_ + loop_[:1], .0032, WOOL_G, None, 6)
    else:
      for q in (-1, 1): tube('ch_back_piping', [place((i / 15 - 1) * .93, .0, .1225 * q) for i in range(31)], .0032, WOOL_G, None, 6)
    blade('ch_blade', [(.02, .404), (.12, .404), (.205, .408), (.252, .424), (.282, .456), (.297, .505), (.304, .560), (.308, .620), (.312, .680), (.316, .720)], .060, .007, mat('st_chair_satin', color=(.60, .60, .595), rough=.55, metal=.55)); [lathe('ch_bolt', [(0, .0105), (.007, .0105), (.009, .008), (.009, 0)], (x, .309, z), alu, 16, rot=(-math.pi / 2, 0, 0)) for x in (-.018, .018) for z in (.655, .700)]

# ------------------------------------------------------------------ beside the desk
def tube_picture(still):
    """The photograph as a tube shows it. still: a file and the part to show (left, top, right, bottom, 0 to 1), 4:3."""
    a = to_linear(pixels(still[0])); h, w = a.shape[:2]; x0, y0, x1, y1 = still[1]; a = a[int(h * (1 - y1)):int(h * (1 - y0)), int(w * x0):int(w * x1)]; h, w = a.shape[:2]; H, W = 720, 960; yy, xx = np.linspace(0, h - 1, H), np.linspace(0, w - 1, W); a = np.stack([np.stack([np.interp(xx, range(w), a[j, :, c]) for j in range(h)]) for c in range(3)], 2); b = yy.astype(int); f = (yy - b)[:, None, None]; a = a[b] * (1 - f) + a[np.minimum(b + 1, h - 1)] * f
    g = a.mean(2, keepdims=True); a = np.clip((g + (a - g) * .85) * 1.9, 0, None) ** 1.25; a = a / (1 + .20 * a); a *= (1 - .14 * (np.arange(H) % 3 == 0))[:, None, None]; y, x = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]; a *= (1 - .22 * (x ** 4 + y ** 4))[..., None]; return paint('crt_still', a[::-1])      # its V runs down

def crt(M, still, power):
    """The live room's television as a performance monitor: tube, glass, dials and picture surface are tv.py's own, the walnut and the printed channel plate are not.
    Origin under its feet. still: a picture file and the part to show (left, top, right, bottom, 0 to 1), 4:3."""
    old = tv.WALNUT, tv.FACE; dull = mat('st_crt_case', color=(.034, .034, .035), rough=.75); dull.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .2; tv.WALNUT, tv.FACE = dull, CHAR; mat('tv_plate', color=(.060, .061, .063), rough=.5); mat('tv_moulding', color=(.018, .018, .019), rough=.5)
    pic = tube_picture(still)
    def make():
        tv.television(); s = bpy.data.objects['tv_screen']; s.hide_render = False; m = mat('st_crt', color=(.01, .011, .012), rough=.10, emit=(1, 1, 1), emit_tex=pic, emit_strength=power); s.data.materials.clear(); s.data.materials.append(m)
        if power > 1.6: panel('L_crt', (.38, .28), (tv.TX, tv.FRONT - .02, tv.BASE + tv.H_ / 2), 2.4, (.62, .60, 1), (tv.TX, -2, .5))
    placed(make, M @ at(0, -tv.FRONT - tv.D / 2, tv.FOOT - tv.BASE)); tv.WALNUT, tv.FACE = old

def flight_case(w=.78, d=.50, h=.56):
    """A tour case: black laminate in aluminium edging, ball corners, two butterfly catches, a sprung handle, four castors. It carries the monitor."""
    z0 = .105; b = h - z0; lid = h - .15; box('fc_body', (w - .006, d - .006, b - .004), (0, 0, z0 + b / 2), mat('st_laminate', color=(.022, .022, .024), rough=.62, nortex=C + 'gen/cloth_nor.png', nor=.25), .001, 1, scale=.12); e = .030; t = .0025; bars = []
    for sx in (-1, 1):
        for sy in (-1, 1): bars += [((e, t, b), (sx * (w / 2 - e / 2), sy * d / 2, z0 + b / 2)), ((t, e, b), (sx * w / 2, sy * (d / 2 - e / 2), z0 + b / 2))]
    for z in (z0 + e / 2, h - e / 2): bars += [((w, t, e), (0, s * d / 2, z)) for s in (-1, 1)] + [((t, d, e), (s * w / 2, 0, z)) for s in (-1, 1)]
    bars += [((w, e, t), (0, s * (d / 2 - e / 2), h)) for s in (-1, 1)] + [((e, d, t), (s * (w / 2 - e / 2), 0, h)) for s in (-1, 1)]
    for z, k in ((lid, .013), (lid - .015, .009)): bars += [((w + .002, .006, k), (0, s * d / 2, z)) for s in (-1, 1)] + [((.006, d + .002, k), (s * w / 2, 0, z)) for s in (-1, 1)]
    boxes('fc_edges', bars, mat('st_case_alu', color=(.56, .56, .555), rough=.42, metal=.9), .0008); boxes('fc_corners', [((.056, .056, .056), (sx * (w / 2 - .022), sy * (d / 2 - .022), z)) for sx in (-1, 1) for sy in (-1, 1) for z in (z0 + .022, h - .022)], SILVER, .016, 3)
    boxes('fc_dish', [((.108, .003, .118), (s * .225, -d / 2 - .001, lid - .006)) for s in (-1, 1)] + [((.150, .003, .100), (0, -d / 2 - .001, z0 + .16))], SILVER, .001); boxes('fc_dish_in', [((.088, .003, .098), (s * .225, -d / 2 - .0022, lid - .006)) for s in (-1, 1)] + [((.130, .003, .080), (0, -d / 2 - .0022, z0 + .16))], CHAR, .001)
    boxes('fc_catch', [((.040, .010, .052), (s * .225, -d / 2 - .007, lid - .020)) for s in (-1, 1)] + [((.052, .006, .014), (s * .225, -d / 2 - .012, lid - .020)) for s in (-1, 1)], SILVER, .003, 2); tube('fc_handle', [(-.052, -d / 2 - .005, z0 + .172), (-.050, -d / 2 - .012, z0 + .140), (.050, -d / 2 - .012, z0 + .140), (.052, -d / 2 - .005, z0 + .172)], .0065, SOFT, None, 8)
    for sx in (-1, 1):
        for sy in (-1, 1): x, y = sx * (w / 2 - .085), sy * (d / 2 - .08); box('fc_plate', (.09, .075, .005), (x, y, z0 - .001), SILVER, .001, 1, scale=None); box('fc_fork', (.045, .042, .045), (x + .008, y, z0 - .026), SILVER, .004, 2, scale=None); lathe('fc_wheel', [(0, -.016), (.034, -.016), (.040, -.012), (.040, .012), (.034, .016), (0, .016)], (x + .018, y, .040), RUBBER, 32, rot=(math.pi / 2, 0, 0))

# ------------------------------------------------------------------ the records. Built where they stand
def station(wood):
    """The turntable's bench, inside the space of the live cabinet: the desk's top and frame again, one long shelf of records, a small preamplifier."""
    X0, Y0, _, X1, Y1, T = OLD_CABINET; w, xm, d, ym = X1 - X0, (X0 + X1) / 2, Y1 - Y0, (Y0 + Y1) / 2; t = .036; s = .034; low = .270
    box('rs_top', (w, d, t), (xm, ym, T - t / 2), wood, .004, 3, scale=1.8); X = [X0 + .05, X1 - .05]; Y = [Y0 + .04, Y1 - .04]
    boxes('rs_frame', [((s, s, T - t), (x, y, (T - t) / 2)) for x in X for y in Y] + [((s, Y[1] - Y[0], s), (x, ym, z)) for x in X for z in (T - t - s / 2, low - .030)] + [((X[1] - X[0], s, s), (xm, y, z)) for y in Y for z in (T - t - s / 2, low - .030)], CHAR, .003)
    box('rs_shelf', (w - .07, d - .05, .018), (xm, ym, low), wood, .002, 1, scale=1.8); boxes('rs_ends', [((.004, .28, .30), (x, ym, low + .159)) for x in (X0 + .115, -.735, -.165, X1 - .115)], CHAR, .001)
    tones = [mat(f'st_spine_{i}', color=c, rough=.72) for i, c in enumerate(((.60, .57, .50), (.045, .045, .048), (.30, .055, .035), (.10, .14, .16), (.36, .34, .30), (.70, .68, .62), (.45, .24, .07), (.018, .018, .020)))]
    for a, b in ((X0 + .122, -.742), (-.730, -.172), (-.158, X1 - .19)):      # sleeves on edge, spines to the room
        P = {}; x = a
        while x < b - .008: q = rng.choice((.0034, .004, .0046, .006)); P.setdefault(rng.randrange(8), []).append(((q, .315, .314), (x + q / 2, ym - .006 + rng.uniform(-.006, .006), low + .167))); x += q + rng.uniform(.0003, .0010)
        for i, c in P.items(): boxes('rs_lp', c, tones[i], .0005)
    a = Vector((.080, 1.735, T)); box('pre_case', (.26, .22, .064), a + Vector((0, 0, .041)), CASE, .004, 2, scale=None); box('pre_face', (.262, .006, .066), a + Vector((0, -.111, .041)), SILVER, .0015, 1, scale=None); f = a.y - .114
    for x, r in ((.085, .018), (-.085, .010), (-.045, .010), (-.005, .010)): lathe('pre_knob', [(0, 0), (r, 0), (r, .003), (r * .86, .004), (r * .80, .016), (0, .017)], (a.x + x, f, T + .041), SOFT, 32, rot=F)
    lathe('pre_led', [(0, 0), (.0025, 0), (0, .0015)], (a.x + .040, f - .0002, T + .052), AMBER, 10, rot=F); boxes('pre_feet', [((.02, .02, .010), (a.x + sx * .10, a.y + sy * .08, T + .005)) for sx in (-1, 1) for sy in (-1, 1)], RUBBER, .002)
    for o in bpy.data.objects:                                             # nothing may leave the old cabinet's space, but for the preamplifier, which stands where the live amplifier does and is smaller
        if o.name.startswith('rs_') and o.type == 'MESH':
            for v in o.data.vertices: q = o.matrix_basis @ v.co; assert X0 - .001 < q.x < X1 + .001 and Y0 - .001 < q.y < Y1 + .001 and q.z < T + .001, (o.name, tuple(q))

def crate(wood, front, behind):
    """A box of records on the floor, open to the top, its front board low; what stands in it are his own releases. front: the first sleeve, seen nearly whole."""
    w, d, h, t = .360, .400, .200, .012; lo = .075; boxes('cr_box', [((w, t, q), (0, s * (d / 2 - t / 2), q / 2)) for s, q in ((-1, lo), (1, h))] + [((t, d - 2 * t, h), (s * (w / 2 - t / 2), 0, h / 2)) for s in (-1, 1)] + [((w - .01, d - .01, t), (0, 0, .020))], wood, .002, 1, 1.8); a = .022
    boxes('cr_angles', [((a, .0025, q + .002), (sx * (w / 2 - a / 2 + .001), sy * (d / 2 + .0005), q / 2)) for sx in (-1, 1) for sy, q in ((-1, lo), (1, h))] + [((.0025, a, h + .002), (sx * (w / 2 + .0005), sy * (d / 2 - a / 2 + .001), h / 2)) for sx in (-1, 1) for sy in (-1, 1)], SILVER, .0006)
    names = [front, *behind]; n = 26
    for i in range(n):
        y = -d / 2 + .055 + i * .0118; lean = math.radians(-13 + .30 * i); M = at(rng.uniform(-.004, .004), y, .040 + (.030 if i == 0 else 0), 0, lean); o = box('cr_lp', (.314, .0040, .314), (0, 0, .157), mat(f'st_spine_{(i * 5 + 2) % 8}', color=(.6, .57, .5), rough=.72), .0005, 1, scale=None); o.data.transform(Matrix.Translation((0, 0, .157))); o.matrix_world = M
        if i < len(names): picture('cr_cover', .312, .312, mat('st_cover_' + names[i], col=f'{SITE}covers/{names[i]}.webp', rough=.45), M @ at(0, -.0024, .157))

# ------------------------------------------------------------------ on the walls
def acoustic(w=.60, h=1.20, t=.055, m=None):
    """A panel of real cloth over a frame, 25 mm off the wall. Origin: middle of its back."""
    box('ac_panel', (w, t, h), (0, -.025 - t / 2, 0), m or WOOL, .010, 4, scale=.27, grain='z'); boxes('ac_battens', [((w - .12, .025, .04), (0, -.0125, s * (h / 2 - .10))) for s in (-1, 1)], SOFT, 0)

def framed(name, path, w, h, focus=(.5, .5), mount=0, crop=None):
    """A photograph behind glass in a narrow black frame. crop: width over height, cut around focus."""
    a = pixels(path); H, W = a.shape[:2]
    if crop:
        cw, ch = (W, int(W / crop)) if W / H < crop else (int(H * crop), H); x0, y0 = int((W - cw) * focus[0]), int((H - ch) * (1 - focus[1])); a = a[y0:y0 + ch, x0:x0 + cw]
    iw, ih = w - 2 * mount, h - 2 * mount; picture(name, iw, ih, mat('st_photo_' + name, col=paint('photo_' + name, a, False), rough=.32, coat=.25), at(0, -.0145)); f = .018
    if mount: picture(name + '_mount', w, h, mat('st_mount', color=(.70, .68, .63), rough=.9), at(0, -.0135))
    boxes(name + '_frame', [((f, .030, h + 2 * f), (s * (w / 2 + f / 2), -.015, 0)) for s in (-1, 1)] + [((w, .030, f), (0, -.015, s * (h / 2 + f / 2))) for s in (-1, 1)], CHAR, .0015)

def picture_light(on, w=.46, out=.21):
    """A slim black bar over the big photograph; it also lights the sleeves and the turntable below. Origin on the wall."""
    boxes('pl_plate', [((.11, .012, .040), (0, -.006, 0))], CHAR, .003); [tube('pl_arm', [(x, -.010, 0), (x, -.10, .035), (x, -out + .01, .030), (x, -out, .004)], .0042, CHAR, None, 8) for x in (-.03, .03)]
    lathe('pl_bar', [(0, -w / 2), (.017, -w / 2), (.017, w / 2), (0, w / 2)], (0, -out, 0), CHAR, 32, rot=(0, math.pi / 2, 0)); glow = mat('st_bar_on', color=(.9, .8, .6), rough=.5, emit=(1, .70, .42), emit_strength=9) if on else mat('st_bar_off', color=(.72, .70, .66), rough=.5)
    box('pl_strip', (w - .03, .013, .004), (0, -out + .004, -.0165), glow, .001, 1, scale=None)
    if on: l = panel('L_picture', (w - .04, .020), (0, -out + .004, -.022), 26, (1, .70, .42), (0, -out + .075, -1))

def neon(w, strength, power, day=False):
    """Stoley's name: the strokes traced from his logo (neon_stoley.json) and the tube of wall_games.py, a third thicker. Origin: its lowest left point, on the wall; x to the right."""
    glow = mat('st_neon', color=(.42, .006, .004) if day else (.05, .004, .003), rough=.3, emit=(1, .004, .002) if day else (1, .035, .018), emit_strength=strength); old, wall_games.TUBE = wall_games.TUBE, wall_games.TUBE * 1.3
    def make():
        P = games_kit.materials()[0]; g = wall_games.Geo(); t = wall_games.Geo(); L = wall_games.LOGO
        for k, s in L['strokes'].items():
            s = [Vector((.045 + (.013 if k in ('T2', 'E3', 'Y1') else 0), x * w, q * w)) for x, q in s]; wall_games.tube(t, s, 10); long = sum((a - b).length for a, b in zip(s, s[1:])); n = max(1, round(long / .07))
            for a in (s[0], s[-1]): games_kit.pipe(g, [a, Vector((.004, a.y, a.z))], .0068, 'g_blackout', 7)
            for i in range(max(1, round(long / .30))): c = s[round((i + .5) / max(1, round(long / .30)) * (len(s) - 1))]; games_kit.pipe(g, [(0, c.y, c.z), (c.x - .006, c.y, c.z)], .0035, 'g_glassgrey', 5)
            for i in range(n): wall_games.lamp_patch(s[round((i + .5) / n * (len(s) - 1))] - Vector((.009, 0, 0)), (.065, .065), 2.0 * power * .30 * long / n, math.pi / 2)
        wall_games.lamp_patch(Vector((.075, w / 2, w * L['height'] / 2)), (w * L['height'] * .7, w * .8), 2.0 * power * .40 * 3.3, -math.pi / 2); t.make('neon_tubes', [glow]); g.make('neon_ends', [P])
        for o in bpy.data.objects:
            if o.name.startswith('L_neon'): o.visible_glossy = False                      # patches, not tubes: no pane may mirror them
    placed(make, Matrix.Rotation(-math.pi / 2, 4, 'Z')); wall_games.TUBE = old

def rug(w, l):
    """Flat-woven wool: a rust field with the dyer's uneven stripes, one side of it wine, oat ends with ink and ochre bands. The weave is drawn thread by thread. Lies on the floor, its length along y."""
    W, H = 1536, 2240; r = np.random.default_rng(15); y, x = np.mgrid[0:H, 0:W].astype(np.float32); x /= W; y /= H; c = lambda *q: np.array(q, np.float32); rust, wine, oat, ink, ochre = c(.265, .072, .036), c(.125, .030, .028), c(.440, .372, .275), c(.030, .032, .040), c(.420, .215, .060)
    wob = np.interp(np.arange(W), np.arange(0, W + 64, 64), r.normal(0, .0011, len(range(0, W + 64, 64))))[None]; q = y + wob; a = np.tile(rust, (H, W, 1)); a[x > .645 + .0012 * np.sin(y * 90)] = wine; a[(abs(x - .645) < .0045)] = ochre
    for lo, hi, k in ((0, .150, oat), (.052, .066, ink), (.078, .083, ink), (.150, .163, ink), (.163, .176, ochre)):
        for m_ in ((q >= lo) & (q < hi), (1 - q >= lo) & (1 - q < hi)): a[m_] = k
    tooth = (np.floor(x * 44) % 2 == 0); [a.__setitem__(m_ & tooth, ink) for m_ in ((q >= .100) & (q < .122), (1 - q >= .100) & (1 - q < .122))]
    dye = np.interp(np.arange(H), np.arange(0, H + 14, 14), r.normal(0, 1, len(range(0, H + 14, 14)))); dye = np.convolve(dye, np.ones(9) / 9, 'same')[:, None, None]; a *= 1 + .16 * dye + .07 * field(2240, 16, -.7)[:H, :W][..., None]
    py, px = np.arange(H)[:, None] / 7.0, np.arange(W)[None] / 9.0; h = abs(np.sin(math.pi * (py + .5 * (np.floor(px) % 2)))) ** .7 * (.55 + .45 * abs(np.sin(math.pi * px)) ** .6); h = h.astype(np.float32); a *= (.50 + .62 * h)[..., None]; gy, gx = (np.roll(h, -1, d) - np.roll(h, 1, d) for d in (0, 1)); n = np.dstack([-gx, -gy, np.full_like(h, 1.3)]); n /= np.linalg.norm(n, axis=2)[..., None]
    m = mat('st_rug', col=paint('rug_weave', a), rough=.97, nortex=paint('rug_nor', n * .5 + .5, False), nor=1.0); nx, ny = 28, 40; bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    P = lambda i, j: ((i / nx - .5) * w + .005 * math.sin(j * .7), (j / ny - .5) * l, .011 + .0022 * math.sin(i * .8 + j * .35) * math.sin(j * .6)); g = [[bm.verts.new(P(i, j)) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
            for lp, (u, v) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): lp[uv].uv = (u / nx, v / ny)
    o = finish(bm, 'rug', m, (0, 0, 0), None, None, 'z', 180); q = o.modifiers.new('s', 'SOLIDIFY'); q.thickness = .011; fr = []
    for i in range(int(w / .010)):
        for s_ in (-1, 1): fr.append(((.0042, rng.uniform(.038, .056), .004), ((i + .5) * .010 - w / 2, s_ * (l / 2 + .022), .004), rng.uniform(-.22, .22)))
    boxes('rug_fringe', fr, mat('st_fringe', color=(.46, .39, .29), rough=.97), 0)

# ------------------------------------------------------------------ a few things a producer uses
def controller():
    """Forty-nine keys, two wheels, eight dials. Origin: middle of its front edge, on the desk."""
    W, D, H = .800, .200, .046; box('kc_body', (W, D, H - .014), (0, D / 2, .006 + (H - .014) / 2), CASE, .004, 3, scale=None); box('kc_panel', (W, .062, H), (0, D - .031, .006 + H / 2), CASE, .005, 3, scale=None); boxes('kc_cheeks', [((.010, D + .004, H + .006), (s * (W / 2 + .004), D / 2, .006 + H / 2)) for s in (-1, 1)], mat('st_kc_cheek', color=(.12, .045, .022), rough=.45), .003, 2)
    n = 29; u = .0232; x0 = W / 2 - .012 - n * u; k = lambda i: x0 + (i + .5) * u; ivory = mat('st_key', color=(.74, .72, .67), rough=.28, coat=.3); boxes('kc_white', [((u - .0011, .138, .018), (k(i), -.004 + .069, H - .005)) for i in range(n)], ivory, .0016, 2); boxes('kc_black', [((.0112, .088, .012), (k(i) + u / 2, .134 - .044, H + .009)) for i in range(n - 1) if i % 7 in (0, 1, 3, 4, 5)], SOFT, .002, 2)
    for x in (-W / 2 + .032, -W / 2 + .066): box('kc_well', (.020, .066, .003), (x, .078, H - .0070), SOFT, .001, 1, scale=None); lathe('kc_wheel', [(0, -.007), (.026, -.007), (.028, -.005), (.028, .005), (.026, .007), (0, .007)], (x, .078, H - .022), RUBBER, 40, rot=(0, math.pi / 2, 0))
    for i in range(8): lathe('kc_dial', [(.0095, 0), (.0095, .002), (.0082, .003), (.0074, .015), (.006, .016), (0, .016)], (x0 + .09 + i * .040, D - .031, H + .006), SOFT, 28); box('kc_mark', (.0012, .006, .0004), (x0 + .09 + i * .040, D - .0275, H + .0222), WHITE, 0, scale=None)
    box('kc_display', (.062, .024, .001), (x0 + .034, D - .031, H + .0062), mat('st_kc_display', color=(.01, .006, .003), rough=.2, emit=(1, .42, .10), emit_strength=.5), 0, scale=None); boxes('kc_pads', [((.021, .021, .004), (x0 + .440 + i * .026, D - .031, H + .007)) for i in range(8)], RUBBER, .002, 2)

def mug():
    """Stoneware, dark glaze over a bare foot, half full."""
    g = mat('st_glaze', color=(.030, .052, .056), rough=.22, coat=.5); lathe('mug', [(0, .004), (.030, .004), (.033, .008), (.0375, .020), (.0395, .050), (.0400, .088), (.0385, .0905), (.0368, .088), (.0362, .040), (.030, .012), (0, .012)], (0, 0, 0), g, 64, smooth=50); lathe('mug_foot', [(0, 0), (.0295, 0), (.0315, .006), (0, .006)], (0, 0, 0), mat('st_clay', color=(.36, .25, .17), rough=.9), 48); lathe('mug_coffee', [(0, .060), (.0365, .060)], (0, 0, 0), mat('st_coffee', color=(.012, .005, .002), rough=.08), 48)
    tube('mug_handle', [(.0390, 0, .076), (.054, 0, .078), (.067, 0, .066), (.069, 0, .048), (.060, 0, .031), (.0385, 0, .026)], .0048, g, None, 10)

def cable_hooks():
    """Patch leads and cables, coiled and hung on a steel rail with five pegs. Origin on the wall, middle of the rail."""
    boxes('hk_rail', [((.400, .006, .034), (0, -.003, 0))], CHAR, .002); kinds = [mat('st_lead_' + n, color=c, rough=.6) for n, c in (('black', (.016, .016, .017)), ('rust', (.30, .060, .025)), ('oat', (.46, .39, .28)), ('green', (.030, .085, .070)))]
    for k, (x, m, n, w, h, q) in enumerate(((-.160, 0, 6, .062, .40, .0032), (-.080, 1, 4, .050, .29, .0026), (0, 2, 5, .055, .35, .0028), (.080, 0, 4, .050, .30, .0026), (.160, 3, 5, .058, .44, .0030))):
        lathe('hk_peg', [(0, 0), (.0050, 0), (.0050, .055), (.0075, .057), (.0075, .061), (0, .061)], (x, -.004, .004), SILVER, 20, rot=F); P = []
        for i in range(n * 14 + 1):
            t = 2 * math.pi * i / 14; j = i / 14; ww, hh = w * (1 + .16 * math.sin(j * 2.3 + k)), h * (1 + .05 * math.sin(j * 1.7 + 2 * k)); s_, c_ = math.sin(t), math.cos(t); P.append((x + ww * .5 * s_ * (1 - .55 * max(0, c_)) + .004 * math.sin(j * 3), -.016 - .032 * (j / n) - .003 * math.sin(t * 2 + k), .010 - hh / 2 + hh / 2 * c_))
        tube('hk_lead', P, q, kinds[m], None, 6); e = Vector(P[-1])                                                                       # the end hangs down beside the coil
        E = [e, e + Vector((.012, -.006, -.05)), e + Vector((.018, -.004, -h * .55)), e + Vector((.014, .004, -h - .05))]; tube('hk_end', [tuple(v) for v in E], q, kinds[m], None, 6); lathe('hk_plug', [(0, 0), (.0032, .002), (.0032, .016), (.0048, .017), (.0052, .040), (.0030, .050), (0, .050)], (E[-1].x, E[-1].y, E[-1].z - .046), SILVER, 16); tube('hk_tie', [(x - w * .30, -.030, -h * .52), (x - w * .30, -.055, -h * .53)], .004, SOFT, None, 6)

def record_bag(covers):
    """A canvas shoulder bag for records, unzipped, two sleeves showing. Leans back against what is behind it. Origin: middle of its foot."""
    can = mat('st_canvas', col=melange('canvas_olive', (.105, .098, .062), (.060, .056, .038), 43), rough=.95, nortex=C + 'tex/studio/hessian_380/nor_gl.jpg', nor=.9); sag = lambda x, y, z: (x * (1 + .03 * math.cos(z * 9)), y * (1 - .22 * max(0, z) / .17) - .012 * math.cos(x * 7) * (z > -.1), z - .010 * (z > .1) * math.cos(x * 9))
    placed(lambda: cushion('bag_body', (.385, .150, .330), can, .16, .22, sag, 72, 40, .20), at(0, 0, .166)); [picture('bag_sleeve', .312, .312, mat('st_cover_' + c, col=f'{SITE}covers/{c}.webp', rough=.45), at(.010 * i - .006, -.012 + .018 * i, .226 + .012 * i, .02 - .03 * i, math.radians(-4))) or box('bag_sleeve_card', (.314, .004, .314), (.010 * i - .006, -.0095 + .018 * i, .226 + .012 * i), SOFT, .0005, 1, scale=None, rot=(math.radians(-4), 0, .02 - .03 * i)) for i, c in enumerate(covers)]
    placed(lambda: cushion('bag_pocket', (.300, .030, .170), can, .22, .22, None, 56, 24, .20), at(0, -.078, .120)); boxes('bag_straps', [((.030, .004, .200), (s * .105, -.0955, .140)) for s in (-1, 1)], LEATHER, .001); boxes('bag_buckles', [((.036, .005, .020), (s * .105, -.0985, .150)) for s in (-1, 1)], SILVER, .002); tube('bag_strap', [(-.190, 0, .27), (-.215, -.02, .30), (-.225, -.06, .16), (-.205, -.12, .03), (-.10, -.150, .008), (.06, -.145, .008), (.18, -.12, .012), (.215, -.05, .10), (.200, 0, .26)], .0075, LEATHER, None, 8)

"""After Hours v0.2 listening corner: scene authoring (Blender 5.x, metres, Z-up).

  Blender -b --factory-startup --python build_scene.py -- [preview <cam> <out.png> [samples] [width]]
  Blender -b --factory-startup --python build_scene.py -- save

Blender +Y is away from the arrival camera; the glTF export converts to Y-up.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
C = HERE + '/cache/'
COVERS = HERE + '/../../public/covers/'
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
COL = scene.collection

# ------------------------------------------------------------------ materials
MATS = {}
def img(path, data=False):
    i = bpy.data.images.load(path, check_existing=True)
    if data: i.colorspace_settings.name = 'Non-Color'
    return i

def mat(name, tex=None, color=(1, 1, 1), rough=None, metal=0.0, nor=1.0, col=None, nortex=None,
        roughtex=None, emit=None, emit_tex=None, emit_strength=0.0, two_sided=False, coat=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    m.use_backface_culling = not two_sided
    def image(p, data):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(p, data); return n
    cp = C + f'tex/{tex}/diffuse.jpg' if tex else col
    if cp:
        t = image(cp, False)
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs[0].default_value = 1
        nt.links.new(t.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*color, 1)
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (*color, 1)
    np_ = C + f'tex/{tex}/nor_gl.jpg' if tex else nortex
    if np_ and nor > 0:
        t = image(np_, True); n = nt.nodes.new('ShaderNodeNormalMap'); n.inputs[0].default_value = nor
        nt.links.new(t.outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs['Normal'])
    rp = C + f'tex/{tex}/arm.jpg' if tex else roughtex
    if rp and rough is None:
        t = image(rp, True); s = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(t.outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], b.inputs['Roughness'])
    else:
        b.inputs['Roughness'].default_value = 0.5 if rough is None else rough
    b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .15
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    if emit_tex:
        t = image(emit_tex, False); nt.links.new(t.outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit_strength
    MATS[name] = m
    return m

WALNUT = mat('walnut', 'walnut_veneer', (.36, .235, .145), nor=.6)
WALNUT_D = mat('walnut_dark', 'walnut_veneer', (.17, .10, .07), nor=.6)
BRICK = mat('brick', 'red_brick_03', (.62, .47, .40), nor=1.3)
PLASTER = mat('plaster', 'plastered_wall_04', (.62, .47, .33), nor=1.0)
FLOOR = mat('floor', 'plank_flooring_04', (.85, .72, .62), nor=1.0)
TIMBER = mat('timber', 'dark_wooden_planks', (.42, .30, .22), nor=1.0)
RUG = mat('rug', col=C + 'gen/rug.jpg', color=(.72, .64, .58), rough=.95, nortex=C + 'gen/rug_nor.png', nor=.5)
BLACK = mat('black_satin', color=(.012, .011, .010), rough=.42)
RUBBER = mat('rubber', color=(.014, .014, .014), rough=.78)
CONE = mat('cone_paper', color=(.060, .052, .044), rough=.85)
CLOTH = mat('grille_cloth', color=(.055, .042, .030), rough=.95, nortex=C + 'gen/cloth_nor.png', nor=.8)
ALU = mat('aluminium', color=(.78, .77, .75), rough=.28, metal=1)
FACE = mat('faceplate', color=(.66, .62, .55), rough=.38, metal=1)
CHROME = mat('chrome', color=(.86, .85, .83), rough=.12, metal=1)
BRASS = mat('brass_aged', color=(.55, .37, .17), rough=.34, metal=1)
STEEL_D = mat('steel_dark', color=(.05, .046, .042), rough=.42, metal=1)
PAPER = mat('paper', color=(.50, .43, .33), rough=.9)
SHADE = mat('lamp_shade', color=(.62, .47, .30), rough=.9, emit=(1, .47, .17), emit_strength=.62, two_sided=True)
BULB = mat('bulb', color=(1, .8, .5), rough=.5, emit=(1, .62, .28), emit_strength=22)
VU = mat('vu_face', color=(.1, .08, .05), rough=.5, emit_tex=C + 'gen/vu.png', emit_strength=.55)
LED = mat('pilot', color=(.1, .02, .01), rough=.4, emit=(1, .22, .06), emit_strength=4)
VINYL = mat('vinyl', col=C + 'gen/vinyl_col.png', roughtex=C + 'gen/vinyl_rough.png')
LABEL = mat('record_label', color=(.45, .25, .14), rough=.7)
CARD = mat('sleeve_card', color=(.33, .29, .24), rough=.8)

# ------------------------------------------------------------------ mesh helpers
def link(ob, parent=None):
    COL.objects.link(ob)
    if parent: ob.parent = parent
    return ob

def empty(name, loc=(0, 0, 0), rz=0, parent=None):
    e = bpy.data.objects.new(name, None); e.empty_display_size = .05
    e.location = loc; e.rotation_euler = (0, 0, rz); return link(e, parent)

def uv_box(me, scale, grain='z', offs=(0, 0)):
    """Real-scale box projection. The texture V axis (grain) follows `grain` where it lies in the face."""
    g = 'xyz'.index(grain); uv = (me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')).data
    for p in me.polygons:
        ax = max(range(3), key=lambda i: abs(p.normal[i]))
        o = [i for i in range(3) if i != ax]
        if g in o: v = g; u = [i for i in o if i != g][0]
        else: u, v = o
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co[u] / scale + offs[0], co[v] / scale + offs[1])

def finish(bm, name, m, loc, parent, scale, grain, smooth=None, offs=None, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    me.materials.append(m)
    if scale: uv_box(me, scale, grain, offs or (random.random(), random.random()))
    if smooth is not None:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(smooth))
    ob = bpy.data.objects.new(name, me); ob.location = loc; ob.rotation_euler = rot
    return link(ob, parent)

def box(name, size, loc, m, bevel=.003, seg=2, parent=None, scale=1.8, grain='x', rot=(0, 0, 0), offs=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, affect='EDGES', profile=.5)
    return finish(bm, name, m, loc, parent, scale, grain, 35 if bevel else None, offs, rot)

def lathe(name, prof, loc, m, segs=48, parent=None, rot=(0, 0, 0), smooth=32):
    """Revolve (radius, z) points around local Z."""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        if r < 1e-6: rings.append([bm.verts.new((0, 0, z))])
        else: rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            q = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            q = list(dict.fromkeys(q))
            if len(q) > 2: bm.faces.new(q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = finish(bm, name, m, loc, parent, None, 'z', smooth, rot=rot)
    uv = ob.data.uv_layers.new(name='UVMap').data
    R = max(p[0] for p in prof)
    for l in ob.data.loops:
        co = ob.data.vertices[l.vertex_index].co; uv[l.index].uv = (co.x / (2 * R) + .5, co.y / (2 * R) + .5)
    return ob

def tube(name, pts, radius, m, parent=None, res=6):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = res // 2; cu.resolution_u = 8
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 4 if len(pts) > 3 else len(pts)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    cu.use_fill_caps = True
    t = bpy.data.objects.new(name, cu); COL.objects.link(t)
    me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(t); me.materials.clear(); me.materials.append(m); me.name = name
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    me.uv_layers[0].name = 'UVMap'; me.shade_smooth()
    return link(bpy.data.objects.new(name, me), parent)

def gltf(name, loc, rz=0, s=1, parent=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{C}models/{name}/{name}.gltf')
    new = [o for o in bpy.data.objects if o not in before]
    root = empty('src_' + name, loc, rz, parent); root.scale = (s,) * 3
    for o in new:
        if o.parent is None: o.parent = root
    return [o for o in new if o.type == 'MESH']

# ------------------------------------------------------------------ architecture
# Nominal corner 4.8 x 4.0 x 2.8. The back wall stops at x=1.30: beyond it is the future room.
H = 2.8
box('back_wall', (3.70, .22, H), (-.55, 2.11, H / 2), BRICK, 0, scale=1.15, grain='z', offs=(.13, 0))
box('pier_return', (.02, .24, H), (1.31, 2.11, H / 2), BRICK, 0, scale=1.15, grain='z')
box('left_wall', (.2, 6.4, H), (-2.5, -.9, H / 2), PLASTER, 0, scale=3.2, grain='z')
box('header', (1.5, .22, .42), (2.05, 2.11, H - .21), TIMBER, .006, scale=2.0, grain='z', rot=(0, 0, 0))
box('floor', (7.4, 4.3, .05), (1.1, .15, -.025), FLOOR, 0, scale=2.0, grain='x', offs=(0, 0))
box('floor_far', (7.4, 3.8, .05), (1.1, 4.2, -.025), FLOOR, 0, scale=2.0, grain='x', offs=(0, 4.05 / 2))
box('floor_front', (7.4, 1.9, .05), (1.1, -2.95, -.025), FLOOR, 0, scale=2.0, grain='x')
box('ceiling', (7.4, 10.2, .05), (1.1, 1.0, H + .025), TIMBER, 0, scale=2.0, grain='y')
for i, y in enumerate((-1.75, -.55, .65, 1.72)):
    box(f'beam_{i}', (7.2, .14, .17), (1.1, y, H - .085), TIMBER, .008, scale=2.0, grain='y')
box('right_wall', (.2, 9.6, H), (4.6, 1.0, H / 2), PLASTER, 0, scale=3.2, grain='z')
box('front_wall', (7.4, .2, H), (1.1, -4.1, H / 2), PLASTER, 0, scale=3.2, grain='z')
box('far_wall', (7.4, .2, H), (1.1, 6.0, H / 2), BRICK, 0, scale=1.15, grain='z')
box('far_left', (.2, 3.8, H), (.0, 4.1, H / 2), PLASTER, 0, scale=3.2, grain='z')
box('skirt_back', (3.68, .022, .12), (-.55, 1.99, .06), WALNUT_D, .004)
box('skirt_left', (.022, 6.0, .12), (-2.39, -.9, .06), WALNUT_D, .004, grain='y')
# a hint of the room to come: a low bench line and one pendant
box('far_counter', (2.6, .55, 1.02), (2.55, 5.2, .51), WALNUT_D, .01, grain='z')
box('far_counter_top', (2.72, .64, .05), (2.55, 5.18, 1.045), WALNUT, .008)
box('far_shelf', (2.4, .22, .035), (2.55, 5.78, 1.62), WALNUT, .004)
for i in range(13):
    h = random.uniform(.2, .31); r = random.uniform(.03, .042)
    lathe(f'far_bottle_{i}', [(0, 0), (r, 0), (r, h * .62), (r * .35, h * .78), (r * .35, h), (0, h)], (1.5 + i * .17 + random.uniform(-.03, .03), 5.78, 1.638),
          mat(f'glass_{i % 3}', color=[(.10, .035, .010), (.02, .035, .014), (.13, .075, .025)][i % 3], rough=.12), 16)

def pendant(name, x, y, z):
    lathe(name + '_shade', [(.022, .15), (.045, .145), (.06, .10), (.17, .02), (.175, 0), (.168, .004), (.055, .092), (.02, .13)], (x, y, z), STEEL_D, 40)
    lathe(name + '_bulb', [(0, -.005), (.02, .0), (.028, .025), (.02, .05), (0, .07)], (x, y, z), BULB, 16)
    lathe(name + '_cord', [(.003, .14), (.003, H - z)], (x, y, z), RUBBER, 6)
pendant('pendant_far', 2.25, 4.35, 1.92)

# ------------------------------------------------------------------ rug (true pattern on a thin, slightly uneven mesh)
def rug():
    w, l, t = 2.68, 1.94, .011; nx, ny = 67, 48
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); v = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = (i / nx - .5) * w, (j / ny - .5) * l
            e = min(i, nx - i, j, ny - j)
            z = t + .0022 * math.sin(x * 3.1 + 1) * math.sin(y * 4.3) + (.004 * math.sin(x * 9) if j in (0, 1) else 0)
            wob = .006 * math.sin(j * .5) if i in (0, nx) else 0
            v[i, j] = bm.verts.new((x + wob, y + (.005 * math.sin(i * .35) if j in (0, ny) else 0), .001 if e == 0 else z))
    for i in range(nx):
        for j in range(ny):
            f = bm.faces.new((v[i, j], v[i + 1, j], v[i + 1, j + 1], v[i, j + 1]))
            for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): lp[uvl].uv = (b / ny, 1 - a / nx)
    me = bpy.data.meshes.new('rug'); bm.to_mesh(me); bm.free(); me.materials.append(RUG); me.shade_smooth()
    o = bpy.data.objects.new('rug', me); o.location = (.05, .12, 0); o.rotation_euler[2] = math.radians(-3); return link(o)
rug()

# ------------------------------------------------------------------ record console, 1.70 x .46 x .72
CX, CY, CT = -.50, 1.72, .72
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
            w = random.choice((.0032, .0036, .004, .0046, .007)); ti = random.randrange(8)
            lean = math.radians(1.2 + random.uniform(-.3, .3))
            box(f'lp_{bay}_{k}', (w, .315, .314), (x + w / 2 + .003, -.045 + random.uniform(-.007, .006), b + t + .1575), mat(f'spine_{ti}', color=tones[ti], rough=.72), .0006, 1, parent=r, rot=(0, lean, 0), scale=None)
            x += w + random.uniform(.0004, .0014); k += 1
cabinet()

# ------------------------------------------------------------------ turntable: platter / record / tonearm have independent pivots
TX, TY = -.60, 1.70
TT = empty('turntable', (TX, TY, CT))
def turntable():
    r = TT; S = (-.055, .0)
    box('tt_plinth', (.47, .37, .072), (0, 0, .056), WALNUT, .005, 3, parent=r)
    box('tt_plinth_band', (.462, .362, .010), (0, 0, .017), BLACK, .002, parent=r)
    box('tt_deck', (.446, .346, .006), (0, 0, .0945), STEEL_D, .0022, parent=r)
    for x in (-.19, .19):
        for y in (-.145, .145): lathe('tt_foot', [(0, 0), (.021, 0), (.023, .004), (.021, .013), (0, .013)], (x, y, 0), RUBBER, 28, parent=r)
    lathe('tt_well', [(.158, .0977), (.1615, .0985), (.163, .0977)], (*S, 0), CHROME, 96, parent=r)
    pl = empty('tt_platter', (*S, .1), 0, r)
    lathe('platter_disc', [(0, 0), (.150, 0), (.153, .003), (.153, .006), (.1515, .0072), (.1515, .0085), (.153, .0097), (.153, .0125), (.1515, .0137), (.1515, .015), (.153, .0162), (.1535, .020), (.1525, .0225), (.147, .0232), (0, .0232)], (0, 0, 0), ALU, 128, parent=pl)
    for i in range(120):   # strobe dots, so rotation reads on camera
        a = 2 * math.pi * i / 120
        box('platter_dot', (.0008, .0042, .0026), (.1531 * math.cos(a), .1531 * math.sin(a), .0189), BLACK, 0, parent=pl, rot=(0, 0, a), scale=None)
    lathe('platter_mat', [(.0, .0232), (.1465, .0232), (.1465, .0258), (.143, .0262), (0, .0262)], (0, 0, 0), RUBBER, 96, parent=pl)
    lathe('platter_spindle', [(.0036, .023), (.0036, .0345), (.0026, .0368), (0, .0374)], (0, 0, 0), CHROME, 20, parent=pl)
    rec = empty('tt_record', (0, 0, .0263), 0, pl)
    lathe('record_vinyl', [(.0036, 0), (.1495, 0), (.1508, .0008), (.1508, .0013), (.1495, .0020), (.1455, .0017), (.0525, .0017), (.0505, .0021), (.0036, .0021)], (0, 0, 0), VINYL, 128, parent=rec)
    lathe('record_label', [(.0037, .00225), (.0500, .00225), (.0502, .0020)], (0, 0, 0), LABEL, 64, parent=rec)
    # tonearm base (static)
    P = (.160, .085)
    lathe('arm_base', [(.0, .0975), (.036, .0975), (.0365, .101), (.034, .1035), (.021, .104), (.0205, .127), (.017, .129), (0, .129)], (*P, 0), ALU, 64, parent=r)
    lathe('arm_ring', [(.0365, .0976), (.040, .0976), (.040, .0995), (.0365, .0998)], (*P, 0), BLACK, 64, parent=r)
    lathe('arm_rest', [(0, .097), (.0055, .097), (.0045, .1), (.0032, .101), (.0032, .137), (0, .138)], (P[0] + .0, P[1] - .158, 0), CHROME, 20, parent=r)
    box('arm_rest_clip', (.018, .007, .004), (P[0], P[1] - .158, .139), BLACK, .0012, parent=r)
    arm = empty('tt_tonearm', (*P, .1475), 0, r)     # yaw about the vertical bearing. rest = 0
    lathe('arm_yoke', [(0, -.019), (.013, -.018), (.0135, -.012), (.0085, -.0105), (.0085, .010), (.0065, .012), (0, .0125)], (0, 0, 0), CHROME, 32, parent=arm)
    lathe('arm_axis', [(0, -.017), (.005, -.017), (.005, .017), (0, .017)], (0, 0, 0), STEEL_D, 20, parent=arm, rot=(0, math.pi / 2, 0))
    tube('arm_tube', [(0, .055, .001), (0, .02, .001), (0, -.03, .0), (0, -.075, -.001), (.017, -.11, -.003), (.019, -.15, -.004), (.006, -.180, -.006), (.002, -.198, -.007)], .0043, CHROME, arm)
    lathe('arm_weight', [(0, 0), (.0155, 0), (.0170, .0015), (.0170, .022), (.0155, .0235), (.0155, .0245), (.0125, .025), (.0125, .034), (0, .034)], (0, .034, .001), STEEL_D, 48, parent=arm, rot=(-math.pi / 2, 0, 0))
    lathe('arm_dial', [(.0125, 0), (.0165, 0), (.0165, .006), (.0125, .006)], (0, .027, .001), ALU, 40, parent=arm, rot=(-math.pi / 2, 0, 0))
    hs = empty('arm_headshell', (.002, -.198, -.007), math.radians(-6), arm)
    lathe('hs_collar', [(0, 0), (.0056, 0), (.0056, .009), (0, .009)], (0, .003, 0), ALU, 24, parent=hs, rot=(math.pi / 2, 0, 0))
    box('hs_shell', (.0185, .042, .0026), (0, -.027, .001), BLACK, .001, parent=hs, scale=None)
    tube('hs_lift', [(.009, -.042, .001), (.016, -.044, .0015), (.022, -.046, .005)], .0009, CHROME, hs)
    box('hs_cart', (.0150, .023, .0085), (0, -.031, -.0048), mat('cartridge', color=(.30, .035, .02), rough=.35), .001, parent=hs, scale=None)
    box('hs_stylus', (.0010, .008, .0010), (0, -.0435, -.0098), CHROME, 0, parent=hs, rot=(math.radians(22), 0, 0), scale=None)
    # controls
    lathe('tt_start', [(0, .0975), (.0165, .0975), (.0165, .1005), (.015, .1022), (0, .1022)], (-.195, -.145, 0), ALU, 40, parent=r)
    for i, x in enumerate((-.150, -.126)): box(f'tt_speed_{i}', (.017, .011, .004), (x, -.148, .0990), ALU, .001, parent=r, scale=None)
    box('tt_slot', (.007, .098, .0012), (.205, -.095, .0979), BLACK, .0004, parent=r, scale=None)
    box('tt_fader', (.019, .010, .008), (.205, -.088, .1025), ALU, .0015, parent=r, scale=None)
    lathe('tt_pilot', [(0, .0975), (.0032, .0975), (.0028, .100), (0, .1005)], (-.170, -.118, 0), LED, 16, parent=r)
turntable()

# ------------------------------------------------------------------ amplifier
def amp():
    r = empty('amplifier', (.045, 1.72, CT)); W, D, H_ = .43, .30, .145
    box('amp_case', (W, D, H_), (0, .008, H_ / 2 + .012), WALNUT, .004, 3, parent=r)
    box('amp_face', (W - .026, .010, H_ - .024), (0, -D / 2 + .002, H_ / 2 + .012), FACE, .0015, parent=r, scale=None)
    for x in (-.17, .17):
        for y in (-.1, .11): lathe('amp_foot', [(0, 0), (.014, 0), (.015, .012), (0, .012)], (x, y, 0), RUBBER, 20, parent=r)
    f = -D / 2 - .003
    for i, x in enumerate((-.118, -.022)):
        box(f'vu_bezel_{i}', (.090, .006, .052), (x, f, .110), BLACK, .002, parent=r, scale=None)
        bm = bmesh.new(); u = bm.loops.layers.uv.new('UVMap'); w, h = .040, .022
        fc = bm.faces.new([bm.verts.new(p) for p in ((-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h))])
        for lp, c in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[u].uv = c
        me = bpy.data.meshes.new('vu'); bm.to_mesh(me); bm.free(); me.materials.append(VU)
        o = bpy.data.objects.new(f'vu_{i}', me); o.location = (x, f - .0034, .110); link(o, r)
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
amp()

# ------------------------------------------------------------------ loudspeakers, grilles off, on low stands
def speaker(name, x, y, rz):
    r = empty(name, (x, y, 0), rz); W, D, H_, z0, t = .40, .33, .74, .20, .022
    for sx in (-1, 1): box('spk_side', (t, D, H_), (sx * (W / 2 - t / 2), 0, z0 + H_ / 2), WALNUT, .003, parent=r, grain='z')
    for z in (z0 + t / 2, z0 + H_ - t / 2): box('spk_cap', (W - 2 * t + .001, D, t), (0, 0, z), WALNUT, .002, parent=r)
    box('spk_back', (W - .03, .02, H_ - .03), (0, D / 2 - .02, z0 + H_ / 2), BLACK, 0, parent=r, scale=None)
    fy = -D / 2 + .022
    box('spk_baffle', (W - 2 * t, .018, H_ - 2 * t), (0, fy + .009, z0 + H_ / 2), BLACK, 0, parent=r, scale=None)
    F = (math.pi / 2, 0, 0)
    def driver(cx, cz, R, dust, m=CONE):
        lathe('spk_frame', [(R * 1.13, 0), (R * 1.13, .004), (R * 1.10, .0055), (R * .99, .0055), (R * .97, .001)], (cx, fy, z0 + cz), STEEL_D, 64, parent=r, rot=F)
        lathe('spk_surround', [(R * .985, .001), (R * .96, .006), (R * .92, .0085), (R * .88, .006), (R * .855, 0)], (cx, fy, z0 + cz), RUBBER, 64, parent=r, rot=F)
        lathe('spk_cone', [(R * .86, .001), (R * .62, -.006), (R * dust, -.0165)], (cx, fy, z0 + cz), m, 64, parent=r, rot=F)
        lathe('spk_dust', [(R * dust * 1.02, -.0165), (R * dust * .8, -.009), (R * dust * .4, -.005), (0, -.004)], (cx, fy, z0 + cz), m, 40, parent=r, rot=F)
        for k in range(8):
            a = math.pi / 8 + k * math.pi / 4
            lathe('spk_bolt', [(0, .0075), (.0035, .007), (.004, .004)], (cx + R * 1.06 * math.cos(a), fy, z0 + cz + R * 1.06 * math.sin(a)), CHROME, 10, parent=r, rot=F)
    # cones recess into the baffle, so cut the baffle visually with a dark backing ring behind each driver
    bpy.data.objects.remove(bpy.data.objects['spk_baffle' if name == 'speaker_l' else [o.name for o in r.children if o.name.startswith('spk_baffle')][0]])
    drivers = [(0, .205, .142, .30), (.0, .455, .058, .34), (-.105, .60, .030, .45)]
    bm = bmesh.new(); w, h = W / 2 - t, H_ / 2 - t; N = 56
    outer = [bm.verts.new((sx * w, 0, H_ / 2 + sz * h)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    edges = [bm.edges.new((outer[i], outer[(i + 1) % 4])) for i in range(4)]
    for cx, cz, R, _ in drivers:
        ring = [bm.verts.new((cx + R * math.cos(2 * math.pi * i / N), 0, cz + R * math.sin(2 * math.pi * i / N))) for i in range(N)]
        edges += [bm.edges.new((ring[i], ring[(i + 1) % N])) for i in range(N)]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    for f in bm.faces:
        f.normal_update()
        if f.normal.y > 0: f.normal_flip()
    finish(bm, 'spk_baffle_cut', mat('baffle', color=(.020, .018, .016), rough=.6), (0, fy, z0), r, None, 'z').data.uv_layers.new(name='UVMap')
    for d in drivers: driver(*d)
    # horn / attenuator plate
    box('spk_plate', (.098, .004, .060), (.080, fy - .001, z0 + .60), FACE, .0015, parent=r, scale=None)
    for x_ in (.058, .102): lathe('spk_knob', [(0, 0), (.012, 0), (.011, .012), (0, .013)], (x_, fy - .003, z0 + .60), BLACK, 28, parent=r, rot=F)
    for sx in (-1, 1): box('stand_side', (.03, D - .04, .03), (sx * .15, 0, z0 - .016), STEEL_D, .003, parent=r, scale=None)
    for sx in (-1, 1):
        for sy in (-1, 1): box('stand_leg', (.022, .022, z0 - .03), (sx * .15, sy * .12, (z0 - .03) / 2), STEEL_D, .002, parent=r, scale=None)
speaker('speaker_l', -1.70, 1.70, math.radians(9))
speaker('speaker_r', .72, 1.70, math.radians(-9))

# ------------------------------------------------------------------ record ledge with the real covers. IDs match lib/after-hours/content.ts
SLEEVES = ['kilimanjaro', 'annie', 'seeking-pleasure', 'push-that', 'yesu']
LEDGE_Z = 1.20
def ledge():
    W = 1.78
    box('ledge_shelf', (W, .085, .022), (CX, 1.957, LEDGE_Z), WALNUT, .003)
    box('ledge_lip', (W, .010, .024), (CX, 1.919, LEDGE_Z + .004), WALNUT, .002)
    for i, s in enumerate(SLEEVES):
        e = empty('sleeve_' + s, (CX + (i - 2) * .345, 1.937, LEDGE_Z + .0115)); e.rotation_euler = (math.radians(-8), 0, 0)
        box('card_' + s, (.315, .0032, .315), (0, 0, .1575), CARD, .0008, 1, parent=e, scale=None)
        bm = bmesh.new(); u = bm.loops.layers.uv.new('UVMap'); h = .1570
        fc = bm.faces.new([bm.verts.new(p) for p in ((-h, 0, -h), (h, 0, -h), (h, 0, h), (-h, 0, h))])
        for lp, c in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[u].uv = c
        me = bpy.data.meshes.new('cover_' + s); bm.to_mesh(me); bm.free()
        me.materials.append(mat('cover_' + s, col=COVERS + s + '.jpg', rough=.42))
        o = bpy.data.objects.new('cover_' + s, me); o.location = (0, -.0019, .1575); link(o, e)
ledge()

# ------------------------------------------------------------------ lamps
WARM = (1, .64, .345)
def light(name, kind, loc, power, size=.05, color=WARM, target=None, angle=60, blend=.6):
    l = bpy.data.lights.new(name, kind); l.energy = power; l.color = color; l.shadow_soft_size = size
    if kind == 'SPOT': l.spot_size = math.radians(angle); l.spot_blend = blend
    o = bpy.data.objects.new(name, l); o.location = loc
    if target: o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return link(o)

def table_lamp(x, y, z):
    r = empty('table_lamp', (x, y, z))
    lathe('lamp_base', [(0, 0), (.062, 0), (.064, .004), (.060, .010), (.026, .017), (.014, .030), (.012, .05), (.022, .075), (.034, .105), (.036, .13), (.026, .158), (.012, .178), (.009, .20), (.009, .30), (0, .30)], (0, 0, 0), BRASS, 56, parent=r)
    lathe('lamp_shade', [(.128, .235), (.082, .405)], (0, 0, 0), SHADE, 64, parent=r)
    for R, z_ in ((.1285, .236), (.0825, .404)): lathe('lamp_trim', [(R, -.002), (R + .0012, 0), (R, .002)], (0, 0, z_), BRASS, 64, parent=r)
    lathe('lamp_bulb', [(0, .30), (.012, .302), (.022, .33), (.016, .355), (0, .362)], (0, 0, 0), BULB, 20, parent=r)
    light('L_table', 'POINT', (x, y, z + .325), 34, .028)
table_lamp(-1.14, 1.72, CT)

def floor_lamp(x, y):
    r = empty('floor_lamp', (x, y, 0))
    lathe('fl_base', [(0, 0), (.135, 0), (.137, .006), (.13, .014), (.03, .024), (.013, .04), (.011, .06), (.011, 1.36), (0, 1.36)], (0, 0, 0), BRASS, 56, parent=r)
    lathe('fl_shade', [(.215, 1.27), (.150, 1.55)], (0, 0, 0), SHADE, 72, parent=r)
    for R, z_ in ((.2155, 1.271), (.1505, 1.549)): lathe('fl_trim', [(R, -.003), (R + .0015, 0), (R, .003)], (0, 0, z_), BRASS, 72, parent=r)
    lathe('fl_bulb', [(0, 1.36), (.014, 1.362), (.028, 1.40), (.02, 1.435), (0, 1.445)], (0, 0, 0), BULB, 20, parent=r)
    light('L_floor', 'POINT', (x, y, 1.40), 80, .035)
floor_lamp(1.60, 1.38)

# ceiling spot fixture that motivates the light on deck and sleeves
def track_spot(name, x, target, power, angle):
    p = Vector((x, .62, 2.50)); d = (Vector(target) - p).normalized()
    lathe(name + '_can', [(.0, -.07), (.028, -.07), (.032, -.06), (.034, .06), (.030, .06), (.028, .02), (0, .02)], p, STEEL_D, 32, rot=d.to_track_quat('Z', 'Y').to_euler())
    lathe(name + '_stem', [(.006, 0), (.006, .14)], p, STEEL_D, 10)
    light('L_' + name, 'SPOT', p + d * .075, power, .022, (1, .74, .50), target, angle, .9)
track_spot('spot_deck', -.62, (-.56, 1.68, .82), 210, 44)
track_spot('spot_ledge', .12, (-.42, 1.95, 1.34), 130, 60)
light('L_far', 'SPOT', (2.25, 4.35, 1.94), 300, .03, WARM, (2.25, 4.35, 0), 140, .5)
light('L_bar', 'POINT', (2.9, 5.45, 1.50), 30, .1)
# very soft fill standing in for the lit room behind the camera
fl = bpy.data.lights.new('L_fill', 'AREA'); fl.energy = 85; fl.size = 2.6; fl.color = (1, .74, .52)
fo = link(bpy.data.objects.new('L_fill', fl)); fo.location = (1.3, -2.6, 2.55); fo.rotation_euler = (math.radians(28), 0, 0)

# ------------------------------------------------------------------ furniture and props (CC0, Poly Haven)
CHAIR = gltf('mid_century_lounge_chair', (1.20, .52, .008), math.radians(-38), .92)
gltf('industrial_wall_sconce', (-2.40, 1.30, 1.62), math.radians(90), 1.0)
for _m in {m for o in CHAIR for m in o.data.materials}:   # lift the leather toward the brief's cognac
    _nt = _m.node_tree; _b = next(n for n in _nt.nodes if n.type == 'BSDF_PRINCIPLED'); _l = _b.inputs['Base Color'].links[0]
    _x = _nt.nodes.new('ShaderNodeMix'); _x.data_type = 'RGBA'; _x.blend_type = 'MULTIPLY'; _x.inputs[0].default_value = 1
    _x.inputs[7].default_value = (1, .84, .66, 1); _nt.links.new(_l.from_socket, _x.inputs[6]); _nt.links.new(_x.outputs[2], _b.inputs['Base Color'])
light('L_sconce', 'SPOT', (-2.215, 1.30, 1.585), 46, .03, WARM, (-2.24, 1.30, 0), 130, .7)
SX, SY = .62, .10
gltf('side_table_tall_01', (SX, SY, .010), .3, .72)
gltf('potted_plant_02', (-2.08, .92, 0), math.radians(70), 1.05)
TZ = .010 + .761 * .72
box('book_a', (.15, .215, .022), (SX - .015, SY + .02, TZ + .011), mat('book_ox', color=(.13, .032, .024), rough=.6), .002, rot=(0, 0, .35), scale=None)
box('book_a_pages', (.144, .211, .017), (SX - .0165, SY + .0195, TZ + .011), PAPER, 0, rot=(0, 0, .35), scale=None)
# tumbler
lathe('tumbler', [(0, .001), (.034, 0), (.037, .004), (.040, .088), (.0385, .0885), (.0355, .012), (0, .010)], (SX, SY + .01, TZ + .0225), mat('tumbler_glass', color=(.085, .040, .014), rough=.05), 40)
lathe('whisky', [(0, .0105), (.0352, .0125), (.0370, .036), (0, .036)], (SX, SY + .01, TZ + .0225), mat('whisky', color=(.42, .13, .02), rough=.08), 40)
# wordmark: existing repository PNG in a small frame on the plaster wall
def logo_frame():
    r = empty('logo_frame', (-2.392, .10, 1.52), math.radians(90))
    W, H_ = .62, .42
    for s in (-1, 1):
        box('fr_v', (.020, .024, H_), (s * (W / 2 - .01), -.012, 0), BLACK, .002, parent=r, scale=None)
        box('fr_h', (W, .024, .020), (0, -.012, s * (H_ / 2 - .01)), BLACK, .002, parent=r, scale=None)
    box('fr_mat', (W - .03, .006, H_ - .03), (0, -.004, 0), mat('mat_board', color=(.62, .55, .44), rough=.92), 0, parent=r, scale=None)
    bm = bmesh.new(); u = bm.loops.layers.uv.new('UVMap'); w = .20; h = w * .468
    fc = bm.faces.new([bm.verts.new(p) for p in ((-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h))])
    for lp, c in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[u].uv = c
    me = bpy.data.meshes.new('logo_print'); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new('logo_print'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(HERE + '/../../public/logo.png')
    nt.links.new(t.outputs[0], b.inputs['Base Color']); nt.links.new(t.outputs[1], b.inputs['Alpha']); b.inputs['Roughness'].default_value = .9
    me.materials.append(m); o = bpy.data.objects.new('logo_print', me); o.location = (0, -.0078, 0); link(o, r)
logo_frame()

# ------------------------------------------------------------------ cameras (mirrored in lib/after-hours/scene-manifest.ts)
CAMS = {   # position, target, vertical fov
    'arrival': ((.42, -2.85, 1.50), (-.06, 1.60, .95), 38),
    'cabinet': ((-.50, .40, 1.40), (-.50, 1.86, 1.06), 43),
    'turntable': ((-.36, 1.16, 1.13), (-.585, 1.70, .83), 32),
    'seat': ((1.05, -.10, 1.16), (-.55, 1.80, .98), 46),
}
for n, (p, t, fov) in CAMS.items():
    c = bpy.data.cameras.new('cam_' + n); c.sensor_fit = 'VERTICAL'; c.angle = math.radians(fov); c.clip_start = .02
    o = bpy.data.objects.new('cam_' + n, c); o.location = p
    o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); link(o)

w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)

def gpu():
    scene.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = True
    scene.cycles.device = 'GPU'
    scene.cycles.use_denoising = True; scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = 8; scene.cycles.diffuse_bounces = 6; scene.cycles.sample_clamp_indirect = 6
    scene.view_settings.view_transform = 'AgX'

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if a and a[0] == 'preview':
        gpu(); scene.cycles.samples = int(a[3]) if len(a) > 3 else 48
        W = int(a[4]) if len(a) > 4 else 960
        outs = dict(zip(a[1].split(','), a[2].split(',')))
        for c, o in outs.items():
            scene.camera = bpy.data.objects['cam_' + c]; scene.render.resolution_x = W; scene.render.resolution_y = W * 10 // 16
            scene.render.filepath = os.path.abspath(o); bpy.ops.render.render(write_still=True)
    elif a and a[0] == 'save':
        os.makedirs(HERE + '/build', exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=HERE + '/build/after-hours.blend', compress=True)

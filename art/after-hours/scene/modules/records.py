"""Right-opening jackets and a spindle-relative disc for every release and test pressing."""
from ..kit import *
from ..materials import *

GROUP = 'hifi'
SLEEVES = ['kilimanjaro', 'annie', 'seeking-pleasure', 'push-that', 'yesu']
TESTS = ['test-loop-a', 'test-loop-b']
PIVOTS = ('tt_record', *('sleeve_' + s for s in SLEEVES), *('record_' + s for s in SLEEVES + TESTS))
SEPARATE = ('sleeve_', 'record_')
HIDE_IN_BAKE = PIVOTS
LEDGE_Z = 1.20
PLATTER_TOP = .0263
LEAN = math.radians(-8)

def jacket(s, parent):
    # 0.6 mm board, 3.6 mm clear inside. Join all five folds into one card mesh.
    bm = bmesh.new()
    def panel(size, centre):
        verts = bmesh.ops.create_cube(bm, size=1)['verts']
        bmesh.ops.scale(bm, vec=size, verts=verts)
        bmesh.ops.translate(bm, vec=centre, verts=verts)
    for y in (-.0021, .0021):
        panel((.315, .0006, .315), (0, y, .1575))
    for z in (.0003, .3147):
        panel((.315, .0036, .0006), (0, 0, z))
    panel((.0006, .0036, .3138), (-.1572, 0, .1575))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.00012, segments=1, affect='EDGES')
    finish(bm, 'card_' + s, CARD, (0, 0, 0), parent, None, 'z')
    me = quad('cover_' + s, .1570, .1570, mat('cover_' + s, col=f'{PUBLIC}covers/{s}.jpg', rough=.42))
    o = bpy.data.objects.new('cover_' + s, me); o.location = (0, -.00255, .1575); link(o, parent)

def record(s, parent, centre, angle):
    rec = empty('record_' + s, centre, parent=parent)
    rec.rotation_euler.x = angle
    # The paper annulus finishes flush at 2.1 mm. Keep the spindle hole open.
    lathe('disc_' + s, [(.0036, .002), (.0036, 0), (.1495, 0), (.1508, .0008), (.1508, .0013),
                        (.1495, .0020), (.1455, .0017), (.0525, .0017), (.0505, .002), (.0036, .002)],
          (0, 0, 0), VINYL, 128, parent=rec)
    lathe('label_' + s, [(.0502, .002), (.0500, .0021), (.0036, .0021)], (0, 0, 0), LABEL, 64, parent=rec)

def before_export():
    for m in bpy.data.materials:                      # covers are bound at runtime from /covers
        if m.name.startswith('cover_'):
            nt = m.node_tree; b = nt.nodes['Principled BSDF']
            for n in [n for n in nt.nodes if n.type in ('TEX_IMAGE', 'MIX')]: nt.nodes.remove(n)
            b.inputs['Base Color'].default_value = (1, 1, 1, 1)

def build():
    with stream(2053):
        box('ledge_shelf', (1.78, .085, .022), (CX, 1.957, LEDGE_Z), WALNUT, .003)
        box('ledge_lip', (1.78, .010, .024), (CX, 1.919, LEDGE_Z + .004), WALNUT, .002)
    platter = bpy.data.objects.get('tt_platter')
    spindle = empty('tt_record', (0, 0, PLATTER_TOP) if platter else (-.655, 1.70, .820 + PLATTER_TOP), parent=platter)
    bpy.context.view_layer.update()
    inv = spindle.matrix_world.inverted()
    for i, s in enumerate(SLEEVES):
        e = empty('sleeve_' + s, (CX + (i - 2) * .345, 1.937, LEDGE_Z + .012))
        e.rotation_euler.x = LEAN
        jacket(s, e)
        underside = e.location + e.rotation_euler.to_matrix() @ Vector((0, .00105, .1575))
        record(s, spindle, inv @ underside, math.pi / 2 + LEAN)
    record(TESTS[0], spindle, (0, 0, 0), 0)
    record(TESTS[1], spindle, inv @ Vector((-.10, 1.32, .18)), math.pi / 2)

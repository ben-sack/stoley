"""Walls, floor, ceiling and beams of the listening corner, the rug on its floor, and the soft fill light."""
from ..kit import *
from ..materials import *

GROUP = 'shell'
# Only the side a visitor can see is baked and exported.
KEEP = {'back_wall': (0, -1, 0), 'left_wall': (1, 0, 0), 'floor': (0, 0, 1), 'floor_': (0, 0, 1), 'ceiling': (0, 0, -1), 'right_wall': (-1, 0, 0), 'right_wall_front': (-1, 0, 0),
        'front_wall': lambda n: n.y > .5 or abs(n.x) > .5 or n.z < -.5}       # its face and the sides of the door opening
PREVIEW = dict(hide=('front_wall', 'floor_front', 'ceiling', 'right_wall', 'beam_'), angle=(28, 24))
FRONT = -4.0                                         # inside face of the front wall
DOOR = (.05, 1.05, 2.13)                             # opening for modules/entrance.py: x from, x to, height
CASING = (-.04, 1.14)                                # the skirting leaves room for its architrave
WALL_END = 1.305                                     # the brick wall stops here; behind it the floor belongs to the back room

FAR = 8.9                                           # inside face of the back room's far wall

def through(far):
    """The ceiling and right wall run through both zones. Each zone builds them and keeps its own side of ZONE_Y."""
    with stream(16): u, v = rng.random(), rng.random()
    with stream(36): s, t = rng.random(), rng.random()
    if not far:
        a = box('ceiling', (7.4, 10.2, .05), (1.1, 1.0, H + .025), TIMBER, 0, scale=2.0, grain='y', offs=(u, v))
        b = box('right_wall', (.2, 9.6, H), (4.6, 1.0, H / 2), PLASTER, 0, scale=3.2, grain='z', offs=(s, t))
        for o in (a, b): trim_at(o, ZONE_Y, False)
        box('right_wall_front', (.2, .4, H), (4.6, FRONT, H / 2), PLASTER, 0, scale=3.2, grain='z', offs=(s + (FRONT - 1) / 3.2, t))      # the long piece ends at y -3.8
        return
    # the back room is wider and longer: same boards and plaster, carried on from the near halves' centres. The second piece of ceiling is
    # the strip beside the corner's, behind the brick
    for n, (x0, x1, y0, y1) in enumerate(((-3.3, 4.6, ZONE_Y, FAR + .1), (-3.3, -2.6, 2.12, ZONE_Y))):
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        box(f'far_ceiling_{n}', (x1 - x0, y1 - y0, .05), (x, y, H + .025), TIMBER, 0, scale=2.0, grain='y', offs=(u + (x - 1.1) / 2, v + (y - 1) / 2))
    y = (ZONE_Y + FAR) / 2
    box('far_right_wall', (.2, FAR - ZONE_Y, H), (4.6, y, H / 2), PLASTER, 0, scale=3.2, grain='z', offs=(s + (y - 1) / 3.2, t))

def walls():
    # Nominal corner 4.8 x 4.0 x 2.8. The back wall stops at x=1.30; `beyond` starts behind it.
    box('back_wall', (3.70, .22, H), (-.55, 2.11, H / 2), BRICK, 0, scale=1.15, grain='z', offs=(.13, 0))
    box('pier_return', (.02, .24, H), (1.31, 2.11, H / 2), BRICK, 0, scale=1.15, grain='z')
    left = box('left_wall', (.2, 6.4, H), (-2.5, -.9, H / 2), PLASTER, 0, scale=3.2, grain='z')
    trim_at(left, 2.21, False)                       # or its end would stand 8 cm proud of the brick in the back room
    box('header', (1.5, .22, .42), (2.05, 2.11, H - .21), TIMBER, .006, scale=2.0, grain='z', rot=(0, 0, 0))
    # one floor in three pieces with the boards running through: the room, the way through the opening, and the part towards the entrance
    for n, (x0, x1, y0, y1) in (('floor', (-2.6, 4.8, -2.0, 2.21)), ('floor_way', (WALL_END, 4.8, 2.21, ZONE_Y)), ('floor_front', (-2.6, 4.8, FRONT - .15, -2.0))):
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        box(n, (x1 - x0, y1 - y0, .05), (x, y, -.025), FLOOR, 0, scale=2.0, grain='x', offs=((y - .15) / 2, (x - 1.1) / 2))

def beams():
    for i, y in enumerate((-1.75, -.55, .65, 1.72)):
        box(f'beam_{i}', (7.2, .14, .17), (1.1, y, H - .085), TIMBER, .008, scale=2.0, grain='y')

def front():
    """The wall behind the arrival camera, with the opening for the entrance. One face round the door: pieces would show their joints in the lightmap."""
    x0, x1, top = DOOR; u, v = rng.random(), rng.random(); a, b = -2.6, 4.8; mx, mz = (a + b) / 2, H / 2; bm = bmesh.new()
    rim = [(a, 0), (x0, 0), (x0, top), (x1, top), (x1, 0), (b, 0), (b, H), (a, H)]
    near, far = ([bm.verts.new((x - mx, y, z - mz)) for x, z in rim] for y in (.1, -.1)); bm.faces.new(near); bm.faces.new(far)
    for i in range(len(rim)): j = (i + 1) % len(rim); bm.faces.new((near[i], near[j], far[j], far[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    finish(bm, 'front_wall', PLASTER, (mx, FRONT - .1, mz), None, 3.2, 'z', None, (u + mx / 3.2, v + mz / 3.2), (0, 0, 0))

def skirting():
    box('skirt_back', (3.68, .022, .12), (-.55, 1.99, .06), WALNUT_D, .004)
    box('skirt_left', (.022, 6.0, .12), (-2.39, -.9, .06), WALNUT_D, .004, grain='y')

def more_skirting():
    """What only somebody who turns round can see."""
    box('skirt_left_front', (.022, .12, .12), (-2.39, FRONT + .05, .06), WALNUT_D, .004, grain='y')
    box('skirt_right', (.022, ZONE_Y - FRONT, .12), (4.489, (ZONE_Y + FRONT) / 2, .06), WALNUT_D, .004, grain='y')
    for n, (a, b) in enumerate(((-2.4, CASING[0]), (CASING[1], 4.5))): box(f'skirt_front_{n}', (b - a, .022, .12), ((a + b) / 2, FRONT + .011, .06), WALNUT_D, .004)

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

def fill():
    # very soft fill standing in for the lit room behind the camera
    fl = bpy.data.lights.new('L_fill', 'AREA'); fl.energy = 85; fl.size = 2.6; fl.color = (1, .74, .52)
    fo = link(bpy.data.objects.new('L_fill', fl)); fo.location = (1.3, -2.6, 2.55); fo.rotation_euler = (math.radians(28), 0, 0)
    # The fill stands for the lit room behind the camera, so it must not light that room's own wall: its back edge hangs 25 cm in front of it and drew a
    # hard line at z 1.9. Light leaving towards -y fades out. By direction, everything at y > -1.45 gets what it got before.
    fl.use_nodes = True; nt = fl.node_tree; e = next(n for n in nt.nodes if n.type == 'EMISSION')
    g, v, r = (nt.nodes.new(n) for n in ('ShaderNodeNewGeometry', 'ShaderNodeSeparateXYZ', 'ShaderNodeMapRange')); r.interpolation_type = 'SMOOTHSTEP'
    r.inputs['From Min'].default_value = -.30; r.inputs['From Max'].default_value = 0
    nt.links.new(g.outputs['Incoming'], v.inputs[0]); nt.links.new(v.outputs['Y'], r.inputs['Value']); nt.links.new(r.outputs['Result'], e.inputs['Strength'])

def build():
    with stream(0): walls()
    with stream(20): beams()
    with stream(40): front()
    through(far=False)
    with stream(52): skirting()
    more_skirting()
    rug(); fill()

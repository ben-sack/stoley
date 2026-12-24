"""Website prototype A: objects that stand on the page, on their own and without a room.

  python ~/Projects/stoley-tools/ah-blender.py art/proto-a/objects.py -- deck|crate|tv <out dir>

Turntable and television are the After Hours models. The crate is made here. Each gets its own occlusion map (second UV set) and a
picture of the shadow it leaves on the page. Colours go out as plain factors; the page adds the wood and vinyl pictures by material name."""
import os, sys
HERE_A = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE_A))
sys.path.insert(0, ROOT + '/art/after-hours')
from scene.kit import *
from scene.materials import *
from scene.modules import turntable as tt, tv as tvm
import numpy as np
what, OUT = sys.argv[sys.argv.index('--') + 1:][:2]; OUT = os.path.abspath(OUT); os.makedirs(OUT, exist_ok=True)
LOGO = PUBLIC + 'logo.png'

# ------------------------------------------------------------------ the crate, inside 0.335 x 0.43, for fifteen sleeves
def panel(name, outline, t, m, loc, axis, grain):
    """A board of thickness t from an outline [(u, z)], standing across `axis`."""
    bm = bmesh.new(); p = (lambda u, z, d: (d, u, z)) if axis == 'x' else (lambda u, z, d: (u, d, z))
    a, b = ([bm.verts.new(p(u, z, d)) for u, z in outline] for d in (-t / 2, t / 2)); bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(len(outline)): j = (i + 1) % len(outline); bm.faces.new((a[j], a[i], b[i], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .6], offset=.0016, segments=2, affect='EDGES', profile=.5)
    return finish(bm, name, m, loc, None, 1.1, grain, 35)

def crate():
    W, D, t, back, front = .335, .43, .013, .235, .150; X = W / 2 + t / 2; Y = D / 2
    r = .02; slope = [(-Y - t, .0), (Y + t, .0), (Y + t, back - r)] + [(Y + t - r + r * math.cos(a), back - r + r * math.sin(a)) for a in (.4, .8, 1.2, 1.57)]
    slope += [(.05, back)] + [(-.05 - .06 * k, back - (back - front) * (3 * k * k - 2 * k ** 3)) for k in (.2, .4, .6, .8, 1)] + [(-Y - t + r, front)] + [(-Y - t + r - r * math.sin(a), front - r + r * math.cos(a)) for a in (.4, .8, 1.2, 1.57)]
    for s in (-1, 1): panel('crate_side', slope, t, WALNUT, (s * X, 0, 0), 'x', 'y')
    w = W / 2
    panel('crate_front', [(-w, .004), (w, .004), (w, front - .004), (-w, front - .004)], t, WALNUT, (0, -Y - t / 2 + .002, 0), 'y', 'x')
    panel('crate_back', [(-w, .004), (w, .004), (w, back - .004), (-w, back - .004)], t, WALNUT, (0, Y + t / 2 - .002, 0), 'y', 'x')
    box('crate_floor', (W, D, .009), (0, 0, .0125), WALNUT_D, 0, scale=1.1, grain='y')
    for s in (-1, 1):                                   # brass screws where the boards meet
        for y in (-Y - t / 2, Y + t / 2):
            for z in ((.03, .075, .12) if y < 0 else (.03, .10, .17)): lathe('crate_screw', [(.0042, 0), (.0040, .0008), (.0012, .0009), (0, .0003)], (s * (X + t / 2 - .0002), y, z), BRASS, 16, rot=(0, s * math.pi / 2, 0))
        for y in (-.17, .17): lathe('crate_foot', [(0, 0), (.012, 0), (.012, .005), (0, .005)], (s * .15, y, 0), RUBBER, 20)
    # his lettering, printed on the front board
    m = mat('crate_logo', color=(.86, .78, .64), rough=.8); q = link(bpy.data.objects.new('crate_logo', quad('crate_logo', .118, .118 * 468 / 1000, m))); q.location = (0, -Y - t + .0012, .074)

# ------------------------------------------------------------------ joining, occlusion, export
def join(obs, name, parent=None):
    dg = bpy.context.evaluated_depsgraph_get(); inv = parent.matrix_world.inverted() if parent else Matrix(); out = []
    for o in obs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(inv @ o.matrix_world)
        if o.matrix_world.determinant() < 0: me.flip_normals()
        if not me.uv_layers: me.uv_layers.new(name='UVMap')
        me.uv_layers[0].name = 'UVMap'; n = bpy.data.objects.new(name, me); COL.objects.link(n); out.append(n)
    for o in obs: bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for n in out: n.select_set(True)
    bpy.context.view_layer.objects.active = out[0]
    if len(out) > 1: bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = j.data.name = name
    if parent: j.parent = parent; j.matrix_parent_inverse = Matrix()
    return j
def under(o, names):
    while o:
        if o.name in names: return o.name
        o = o.parent

def bake(o, px, kind, spp, res_name, **k):
    im = bpy.data.images.new(res_name, px, px, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; tmp = []
    for m in o.data.materials:
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n; tmp.append((m, n))
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    scene.cycles.samples = spp; bpy.ops.object.bake(type=kind, margin=8, use_clear=True, **k)
    a = np.empty(px * px * 4, np.float32); im.pixels.foreach_get(a)
    for m, n in tmp: m.node_tree.nodes.remove(n)
    return a.reshape(px, px, 4)[..., :3].mean(2)
def save_grey(a, path):
    """First row at the bottom, straight 0..1 values, 16 bits so that sharp can blur without steps."""
    h, w = a.shape; i = bpy.data.images.new('out', w, h, float_buffer=True); i.colorspace_settings.name = 'Non-Color'
    i.pixels.foreach_set(np.dstack([a, a, a, np.ones_like(a)]).astype(np.float32).ravel()); i.filepath_raw = path; i.file_format = 'PNG'; i.save()

def page_shadow(size, px, path, centre=(0, 0)):
    """How much of the light the object keeps from the page: 0 nothing, 1 all of it."""
    m = bpy.data.materials.new('page'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.5, .5, .5, 1); m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0
    bm = bmesh.new(); u = bm.loops.layers.uv.new('UVMap'); s = size / 2; f = bm.faces.new([bm.verts.new((x * s, y * s, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[u].uv = c
    me = bpy.data.meshes.new('page'); bm.to_mesh(me); bm.free(); me.materials.append(m); p = link(bpy.data.objects.new('page', me)); p.location = (*centre, 0)
    w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
    k = bpy.data.lights.new('key', 'SUN'); k.energy = 1.9; k.angle = math.radians(16); ko = link(bpy.data.objects.new('key', k)); ko.rotation_euler = Vector((.5, .55, -1)).to_track_quat('-Z', 'Y').to_euler()
    a = bake(p, px, 'DIFFUSE', 512, 'shadow', pass_filter={'DIRECT', 'INDIRECT'}); edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]); a = np.clip(1 - a / np.median(edge), 0, 1)
    save_grey(a, path); bpy.data.objects.remove(p); bpy.data.objects.remove(ko)

moving = ()
with stream('proto-a-' + what):
    if what == 'deck': tt.turntable(); bpy.data.objects['turntable'].location = (0, 0, 0); moving = ('tt_platter', 'tt_tonearm')
    elif what == 'crate': crate()
    elif what == 'tv': tvm.television(); bpy.data.objects['tv'].location = (0, -tvm.D / 2, tvm.FOOT); moving = ('tv_knob_power', 'tv_knob_channel', 'tv_knob_volume')
bpy.context.view_layer.update()
gpu('proto-a ' + what)
keep = ('tv_screen', 'crate_logo')
groups = {}
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in keep]: groups.setdefault(under(o, moving) or 'body', []).append(o)
body = None
for g, obs in groups.items():
    j = join(obs, g + '_mesh', bpy.data.objects.get(g) if g != 'body' else None)
    if g == 'body': body = j
for n in ('tv_screen', 'crate_logo'):  # the painted name must not darken the wood behind it
    if n in bpy.data.objects: bpy.data.objects[n].hide_render = True
bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); bpy.context.view_layer.objects.active = body
lm = body.data.uv_layers.new(name='AO'); body.data.uv_layers.active = lm
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002, area_weight=0, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
page = box('floor_tmp', (4, 4, .02), (0, 0, -.0102), BLACK, 0, offs=(0, 0))
w = bpy.data.worlds.new('ao'); scene.world = w; w.light_settings.distance = .35
save_grey(bake(body, 1024, 'AO', 256, 'ao'), f'{OUT}/{what}-ao.png'); bpy.data.objects.remove(page)
if what == 'tv':
    page_shadow(1.7, 512, f'{OUT}/tv-shadow-up.png'); root = [o for o in bpy.data.objects if not o.parent and o.type in ('MESH', 'EMPTY')]
    pv = empty('pivot'); bpy.context.view_layer.update()
    for o in root: o.parent = pv
    # on its right side: the cabinet's side becomes the foot
    pv.rotation_euler.y = math.radians(-90); pv.location = (tvm.H_ / 2 + tvm.FOOT, 0, tvm.W / 2); bpy.context.view_layer.update()
    page_shadow(1.7, 512, f'{OUT}/tv-shadow-side.png'); pv.rotation_euler.y = 0; pv.location = (0, 0, 0); bpy.context.view_layer.update()
    for o in root: o.parent = None
else: page_shadow(1.3, 512, f'{OUT}/{what}-shadow.png')

for m in bpy.data.materials:                            # plain factors: pictures are added on the page by material name
    if not m.node_tree or 'Principled BSDF' not in m.node_tree.nodes: continue
    b = m.node_tree.nodes['Principled BSDF']; c = b.inputs['Base Color']
    if c.is_linked and c.links[0].from_node.type == 'MIX': t = tuple(c.links[0].from_node.inputs[7].default_value); m.node_tree.links.remove(c.links[0]); c.default_value = t
    for i in b.inputs:
        if i.is_linked: m.node_tree.links.remove(i.links[0])
for n in ('tv_screen', 'crate_logo'):
    if n in bpy.data.objects: bpy.data.objects[n].hide_render = False
bpy.ops.export_scene.gltf(filepath=f'{OUT}/{what}.glb', export_format='GLB', export_yup=True, export_apply=True, export_cameras=False, export_lights=False, export_image_format='NONE', export_animations=False)
print('wrote', what, {o.name: len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'})

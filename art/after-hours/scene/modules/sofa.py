"""The lounge sofa: worn brown leather, pale piping, brass nailheads. A Tripo Studio model Ben picked and owns (id
97c27740-37df-4072-a298-5cf03e3619d8), cut down and with its maps rebuilt here by script. The original file is never changed.

make() reads AH_ASSETS/models/sofa-tripo-brown/original and writes the low-polygon mesh and three maps to .../<REV>. build() only reads those,
so a machine without the original can build the room. To make them again, choose a new REV (shared files are never changed) and run from the
worktree root. CPU only, a few minutes:

  $B --python-expr "import sys; sys.path.insert(0, 'art/after-hours'); from scene.modules import sofa as s; s.make()"

AH_SOFA=<folder> reads and writes another folder, for trials.

The low mesh keeps the source's texture coordinates. So the fine shape can go into the normal map texel by texel, without casting rays from one
mesh to the other, which goes wrong in the folds between cushions. One material: one draw call.

Sofa space: metres, origin on the floor in the middle, front to -Y."""
import numpy as np
from ..kit import *
from ..materials import *

GROUP = 'sofa'
PREVIEW = dict(angle=(-28, 18))
REV = 'r1'
SRC = C + 'models/sofa-tripo-brown/'
DATA = os.environ.get('AH_SOFA', SRC + REV) + '/'
PLACE = (-1.95, 5.20)                    # the middle of its place in floor plan A, facing the television
SCALE = 2.0                              # the export is 1 m long. Gives 2.00 x 0.94 x 0.93 m
TRIANGLES = 11000
PX = 2048
SATURATION, BRIGHTNESS = .72, .90        # the room's lamps are orange: as exported, the leather turns the colour of the floor under them
BRASS = np.array([.46, .31, .14])
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

# ------------------------------------------------------------------ images as arrays, rows running up like texture coordinates
def read(i): q = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(q); return q.reshape(i.size[1], i.size[0], 4)[..., :3]
def half(A): h, w = A.shape[:2]; return A.reshape(h // 2, 2, w // 2, 2, -1).mean((1, 3))
def image(name, A=None, px=PX):
    i = bpy.data.images.new(name, px, px, float_buffer=True); i.colorspace_settings.name = 'Non-Color'
    if A is not None: i.pixels.foreach_set(np.dstack([A, np.ones(A.shape[:2])]).astype(np.float32).ravel()); i.update()
    return i
def write(name, A):
    h, w = A.shape[:2]; i = bpy.data.images.new(name, w, h); i.colorspace_settings.name = 'Non-Color'
    i.pixels.foreach_set(np.dstack([np.clip(A, 0, 1), np.ones((h, w))]).astype(np.float32).ravel()); i.filepath_raw = DATA + name + '.png'; i.file_format = 'PNG'; i.save()
def blur(A, n):
    for _ in range(n):
        for ax in (0, 1): p = np.take(A, range(-1, A.shape[ax] + 1), ax, mode='clip'); s = lambda k: np.take(p, range(k, k + A.shape[ax]), ax); A = (s(0) + 2 * s(1) + s(2)) / 4
    return A
def fill(A, on):
    """Smooth colour wherever `on` is False, taken from the nearest used texels: places nothing shows should cost no bytes."""
    w = on.astype(np.float32); levels = [(A * w, w)]
    while levels[-1][0].shape[0] > 4: levels.append(tuple(half(x) for x in levels[-1]))
    low = levels[-1][0] / np.maximum(levels[-1][1], 1e-6)
    for a, k in levels[-2::-1]: up = np.repeat(np.repeat(low, 2, 0), 2, 1); low = np.where(k > 1e-3, a / np.maximum(k, 1e-3), blur(up, 1))
    return np.where(on, A, low)
linear = lambda c: np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)

# ------------------------------------------------------------------ make: the mesh
def source():
    """The export as it comes, at its real size, with its own normals; and its three maps at PX."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=SRC + 'original/sofa.glb')
    new = [o for o in bpy.data.objects if o not in before]; o = next(o for o in new if o.type == 'MESH'); m = Matrix.Scale(SCALE, 4) @ o.matrix_world
    o.parent = None; o.matrix_world = Matrix(); o.data.transform(m); o.data.uv_layers[0].name = 'UVMap'; maps = {}
    for k, word in (('col', 'basecolor'), ('rm', '_rm'), ('nor', 'normal')):
        i = next(i for i in bpy.data.images if word in i.name); i.colorspace_settings.name = 'Non-Color'; A = read(i)
        while A.shape[0] > PX: A = half(A)
        maps[k] = A; bpy.data.images.remove(i)
    return o, maps

def cut_down(o):
    """The same skin without its underside, which nobody can see from 1.6 m or from the sofa opposite, and with fewer triangles."""
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); n0 = len(b.faces); b.normal_update()
    low = [f for f in b.faces if f.normal.z < -.8 and f.calc_center_median().z < .19]; bmesh.ops.delete(b, geom=low, context='FACES'); n1 = len(b.faces)
    uv = b.loops.layers.uv.active; b.verts.ensure_lookup_table(); b.verts.index_update()
    inner = [v.index for v in b.verts if len({(round(l[uv].uv.x, 5), round(l[uv].uv.y, 5)) for l in v.link_loops}) == 1]
    me = bpy.data.meshes.new('low'); b.to_mesh(me); b.free(); t = link(bpy.data.objects.new('low', me)); d = t.modifiers.new('d', 'DECIMATE'); d.ratio = TRIANGLES / n1
    # the texture is cut into about 90 patches. Where points on a cut are merged, neighbours pull in colour from beside their patch: dark nicks
    d.vertex_group = t.vertex_groups.new(name='inner').name; t.vertex_groups[0].add(inner, 1, 'REPLACE')
    r = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t)
    b = bmesh.new(); b.from_mesh(r); bmesh.ops.triangulate(b, faces=b.faces); bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS'); b.to_mesh(r); b.free()
    V = np.array([v.co[:] for v in r.vertices]); F = np.array([p.vertices[:] for p in r.polygons]); U = np.empty(len(F) * 6, np.float32); r.uv_layers['UVMap'].data.foreach_get('uv', U)
    print('[sofa] triangles', n0, 'without the underside', n1, 'cut down to', len(F), 'size', np.ptp(V, 0).round(3), flush=True); return V, F, U.reshape(-1, 2)

def mesh(name, V, F, U, m):
    """The same mesh for the bake and for the room, so that the normal map fits."""
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.uv_layers.new(name='UVMap').data.foreach_set('uv', U.astype(np.float32).ravel())
    me.materials.append(m); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(80)); return bpy.data.objects.new(name, me)

# ------------------------------------------------------------------ make: the maps
def bake(o, kind, normal=None, given='TANGENT', space='OBJECT', spp=1):
    """Bake onto o's own texture coordinates. `normal` is a normal map to wear while it is baked, in `given` space."""
    m = bpy.data.materials.new('bench'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(b.outputs[0], out.inputs[0])
    if normal is not None:
        s = nt.nodes.new('ShaderNodeTexImage'); s.image = image('in', normal); n = nt.nodes.new('ShaderNodeNormalMap'); n.space = given; n.uv_map = 'UVMap' if given == 'TANGENT' else ''; nt.links.new(s.outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs['Normal'])
    if kind == 'EMIT': g = nt.nodes.new('ShaderNodeNewGeometry'); b = nt.nodes.new('ShaderNodeEmission'); nt.links.new(g.outputs['Position'], b.inputs[0]); nt.links.new(b.outputs[0], out.inputs[0])      # where each texel is
    im = image(kind); t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.nodes.active = t; o.data.materials.clear(); o.data.materials.append(m)
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = spp; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type=kind, margin=12, use_clear=True, **(dict(normal_space=space) if kind == 'NORMAL' else {})); A = read(im); print('[sofa] baked', kind, space, flush=True); return A

def make():
    os.makedirs(DATA, exist_ok=True)
    if os.path.exists(DATA + 'sofa.bin') and 'AH_SOFA' not in os.environ: sys.exit(DATA + ' exists: choose a new REV')
    hi, maps = source(); V, F, U = cut_down(hi)
    with open(DATA + 'sofa.bin', 'wb') as f: np.savez_compressed(f, V=V.astype(np.float32), F=F.astype(np.int32), U=U.astype(np.float32))
    w = bpy.data.worlds.new('w'); scene.world = w; w.light_settings.distance = .12; ao = bake(hi, 'AO', spp=24)[..., :1]
    at = bake(hi, 'EMIT'); fine = bake(hi, 'NORMAL', normal=maps['nor']); hi.hide_render = True                            # the source's shape and its own fine map, in object space
    low = link(mesh('bench', V, F, U, bpy.data.materials.new('x'))); n = unit(bake(low, 'NORMAL', normal=fine, given='OBJECT', space='TANGENT') * 2 - 1)
    n[..., 2] = np.maximum(n[..., 2], .25)
    used = np.abs(bake(low, 'EMIT')).sum(-1, keepdims=True) > 1e-6                                 # with a border of 12 texels round every patch
    write('sofa_nor', unit(half(unit(fill(n, used)))) * .5 + .5)
    col, ro = maps['col'], maps['rm'][..., 1:2]; r, g, b = np.moveaxis(col, -1, 0)
    # the nailheads are olive brass on red-brown leather, on the front of the arms, beside pale piping that is less yellow. The export calls them dull plastic
    strip = (np.abs(at[..., 0]) > .84) & (at[..., 1] < -.33) & (at[..., 2] > .12)
    brass = blur((strip * ss(.64, .71, g / np.maximum(r, .02)) * ss(.22, .34, r) * (1 - ss(.46, .55, b / np.maximum(r, .02))))[..., None], 1)
    dark = 1 - ss(.25, .85, blur(ao, 2)); ro = ro + dark * (.85 - ro)                             # no reflections deep in the folds, where they show as white sparks
    ro = ro + brass * (.34 - ro); write('sofa_arm', half(fill(np.concatenate([np.ones_like(ro), ro, brass], -1), used)))
    c = linear(col); lum = c @ np.array([.2126, .7152, .0722], np.float32); lum = lum[..., None]; leather = (lum + (c - lum) * SATURATION) * BRIGHTNESS
    c = leather + brass * (BRASS * np.clip(lum / .075, .35, 1.5) - leather); write('sofa_col', fill(srgb(c), used))
    print('[sofa] brass %.3f%% of the atlas, folds %.1f%%' % (100 * brass.mean(), 100 * dark.mean()), flush=True)

# ------------------------------------------------------------------ the sofa
def build():
    with open(DATA + 'sofa.bin', 'rb') as f: D = dict(np.load(f))
    m = mat('sofa_leather', col=DATA + 'sofa_col.png', roughtex=DATA + 'sofa_arm.png', nortex=DATA + 'sofa_nor.png'); nt = m.node_tree
    s = next(n for n in nt.nodes if n.type == 'SEPARATE_COLOR'); nt.links.new(s.outputs[2], nt.nodes['Principled BSDF'].inputs['Metallic'])      # the nailheads
    link(mesh('sofa_body', D['V'], D['F'], D['U'], m), empty('sofa', (*PLACE, 0)))

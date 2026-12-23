"""Shared Blender helpers: scene, asset paths, random streams, mesh builders, lights, GPU setup.
Metres, Z-up; +Y is away from the arrival camera. Importing this resets Blender to an empty scene."""
import bpy, bmesh, math, os, sys
import random as _random                    # modules must use rng inside a stream(), so the plain module is not exported
from contextlib import contextmanager
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))        # art/after-hours
sys.path.insert(0, HERE)
from paths import ASSETS
C = ASSETS + '/'
PUBLIC = os.path.normpath(HERE + '/../../public') + '/'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
COL = scene.collection

# ------------------------------------------------------------------ anchors that more than one module needs
H = 2.8                              # ceiling height
CX, CY, CT = -.50, 1.72, .72         # record console: centre x, centre y, top z
ZONE_Y = 2.30                        # corner | beyond boundary; the floor boards already have a joint here

# ------------------------------------------------------------------ random streams
class _Rng:
    """Module code calls rng.uniform(...) etc. Results depend only on the open stream, never on build order."""
    r = None
    def __getattr__(self, n):
        if self.r is None: raise RuntimeError('random number used outside a stream()')
        return getattr(self.r, n)
rng = _Rng()

@contextmanager
def stream(key):
    """A str opens a stream of its own: use that for new work. An int resumes v0.2's single stream (seed 11) at that
    many 32-bit words, which is where this code used to start, so the approved v0.2 objects come out identical."""
    if isinstance(key, int):
        r = _random.Random(11); r.getrandbits(32 * key)
    else: r = _random.Random(key)
    old, _Rng.r = _Rng.r, r
    try: yield r
    finally: _Rng.r = old

# ------------------------------------------------------------------ images
def img(path, data=False):
    i = bpy.data.images.load(path, check_existing=True)
    if data: i.colorspace_settings.name = 'Non-Color'
    return i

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
    if scale: uv_box(me, scale, grain, offs or (rng.random(), rng.random()))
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

def quad(name, w, h, m):
    """Upright w x h (half sizes) rectangle facing -Y with 0..1 UVs, not linked yet."""
    bm = bmesh.new(); u = bm.loops.layers.uv.new('UVMap')
    fc = bm.faces.new([bm.verts.new(p) for p in ((-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h))])
    for lp, c in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[u].uv = c
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    return me

def trim_at(ob, y, far):
    """Cut a mesh at world y and keep one side. Texture coordinates carry on across the cut, so two halves line up."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, y - ob.location.y, 0), plane_no=(0, 1, 0),
                           clear_inner=far, clear_outer=not far)
    bm.to_mesh(ob.data); bm.free()

# ------------------------------------------------------------------ lights
WARM = (1, .64, .345)
def light(name, kind, loc, power, size=.05, color=WARM, target=None, angle=60, blend=.6):
    l = bpy.data.lights.new(name, kind); l.energy = power; l.color = color; l.shadow_soft_size = size
    if kind == 'SPOT': l.spot_size = math.radians(angle); l.spot_blend = blend
    o = bpy.data.objects.new(name, l); o.location = loc
    if target: o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return link(o)

def gpu(label):
    """Cycles on the GPU. Waits for this Mac's shared GPU lock, which is held until Blender exits."""
    import gpu_lock; gpu_lock.acquire(label)
    scene.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = True
    scene.cycles.device = 'GPU'
    scene.cycles.use_denoising = True; scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = 8; scene.cycles.diffuse_bounces = 6; scene.cycles.sample_clamp_indirect = 6
    scene.view_settings.view_transform = 'AgX'

"""Studio Sessions: the size of the room, its materials, and small helpers. A test beside the live room; nothing of the live site reads it.

at, on_wall, placed, paint, picture, boxes and panel are copied from the bedroom test (codex/ah-bedroom 9bd01d1, scene/bedroom_kit.py), which is not on this
branch. on_wall has this room's walls. Everything is built round its own origin with its front to -Y, standing on z 0, then placed by a matrix."""
import os, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.normpath(os.path.dirname(os.path.abspath(__file__)) + '/../after-hours'))
from scene.kit import *
from scene.materials import *

LEFT, RIGHT, FRONT, BACK, TOP = -2.05, 2.55, -3.00, 2.00, 3.05          # inside faces: 4.60 x 5.00 x 3.05 m. BACK is the wall with the records and may not move
OLD_CABINET = (-1.35, 1.49, 0, .35, 1.95, .72)                          # what the live record cabinet fills. The new station stays inside, so no arm or camera comes nearer to anything

# ------------------------------------------------------------------ places
def at(x=0, y=0, z=0, rz=0, rx=0, ry=0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')

WALLS = {   # right for somebody who looks at the wall, normal into the room, a point on its face
    'back': ((1, 0, 0), (0, -1, 0), (0, BACK, 0)), 'left': ((0, 1, 0), (1, 0, 0), (LEFT, 0, 0)),
    'right': ((0, -1, 0), (-1, 0, 0), (RIGHT, 0, 0)), 'front': ((-1, 0, 0), (0, 1, 0), (0, FRONT, 0))}
def on_wall(wall, along, z=0, out=0):
    """`along` is the room's own x or y. The frame has its x to the right along the wall, its front (-Y) into the room, z up."""
    r, n, p = (Vector(v) for v in WALLS[wall]); o = p + Vector((abs(r.x) * along, abs(r.y) * along, z)) + n * out
    return Matrix.Translation(o) @ Matrix((r, -n, (0, 0, 1))).transposed().to_4x4()

def placed(make, M):
    """Run make() and move all it built, lamps included, by M."""
    before = set(bpy.data.objects); out = make(); bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o not in before and o.parent is None: o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update(); return out

yup = lambda M: dict(position=[round(c, 4) for c in (M.translation.x, M.translation.z, -M.translation.y)], quaternion=(lambda q: [round(c, 6) for c in (q.x, q.z, -q.y, q.w)])(M.to_quaternion()))      # place and turn for three.js

# ------------------------------------------------------------------ pictures
TMP = tempfile.TemporaryDirectory(prefix='studio_')
def paint(name, a, linear=True):
    """RGB, first row at the bottom, to a PNG that mat() can load."""
    a = np.clip(a, 0, 1)
    if linear: a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
    h, w = a.shape[:2]; i = bpy.data.images.new(name, w, h); i.pixels.foreach_set(np.dstack([a, np.ones((h, w))]).astype(np.float32).ravel())
    p = i.filepath_raw = f'{TMP.name}/{name}.png'; i.file_format = 'PNG'; i.save(); bpy.data.images.remove(i); return p

def pixels(path):
    """A picture as it is stored (sRGB), first row at the bottom."""
    i = bpy.data.images.load(path); i.colorspace_settings.name = 'Non-Color'; w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); return a.reshape(h, w, 4)[..., :3].copy()
to_linear = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)

def picture(name, w, h, m, M):
    """An upright rectangle w x h, middle at M's origin, facing its -Y."""
    o = link(bpy.data.objects.new(name, quad(name, w / 2, h / 2, m))); o.matrix_world = M; return o

def field(n, seed, power):
    """Cloudy noise that repeats at its edges, mean 0, deviation 1."""
    r = np.random.default_rng(seed); f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]); f[0, 0] = 1; a = np.fft.irfft2(np.fft.rfft2(r.normal(0, 1, (n, n))) * f ** power, (n, n)); a -= a.mean(); return a / a.std()

# ------------------------------------------------------------------ shapes
def boxes(name, parts, m, bevel=.002, seg=1, scale=None, grain='x', parent=None):
    """Many boxes as one object. A part is (size, place) or (size, place, turn about z)."""
    bm = bmesh.new()
    for p in parts:
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1); bmesh.ops.scale(b, vec=p[0], verts=b.verts)
        if bevel: bmesh.ops.bevel(b, geom=b.edges[:], offset=min(bevel, min(p[0]) * .45), segments=seg, affect='EDGES', profile=.5)
        bmesh.ops.transform(b, matrix=at(*p[1], p[2] if len(p) > 2 else 0), verts=b.verts); me = bpy.data.meshes.new('t'); b.to_mesh(me); b.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return finish(bm, name, m, (0, 0, 0), parent, scale, grain, 35 if bevel else None)

def cushion(name, size, m, e1=.38, e2=.28, warp=None, nu=56, nv=28, scale=.27, offs=None):
    """A stuffed block with round edges. warp moves each point, for a curved back."""
    c = lambda t, e: math.copysign(abs(math.cos(t)) ** e, math.cos(t)); s = lambda t, e: math.copysign(abs(math.sin(t)) ** e, math.sin(t)); a, b, h = (q / 2 for q in size); bm = bmesh.new(); f = warp or (lambda x, y, z: (x, y, z))
    rows = [[bm.verts.new(f(a * c(v, e1) * c(u, e2), b * c(v, e1) * s(u, e2), h * s(v, e1))) for u in (2 * math.pi * i / nu for i in range(nu))] for v in (math.pi * (j / nv - .5) for j in range(1, nv))]
    for p, q in zip(rows, rows[1:]):
        for i in range(nu): k = (i + 1) % nu; bm.faces.new((p[i], p[k], q[k], q[i]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); return finish(bm, name, m, (0, 0, 0), None, scale, 'y', 60, offs)

def blade(name, pts, w, t, m, side=0):
    """A flat bar w wide and t thick, bent along pts, which lie in the plane x = side."""
    bm = bmesh.new(); P = [Vector((0, *p)) for p in pts]; rows = []
    for i, p in enumerate(P): d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); q = d.cross(Vector((1, 0, 0))); rows.append([bm.verts.new(p + q * a * t / 2 + Vector((side + b * w / 2, 0, 0))) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))])
    for a, b in zip(rows, rows[1:]):
        for k in range(4): bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return finish(bm, name, m, (0, 0, 0), None, None, 'z', 35)

def panel(name, size, loc, power, color, aim, glossy=False):
    """A soft light that no camera shows. size: one number, or (width, height)."""
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.color = color
    if isinstance(size, tuple): l.shape = 'RECTANGLE'; l.size, l.size_y = size
    else: l.size = size
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; o.visible_glossy = glossy; return o

# ------------------------------------------------------------------ the same room for the web: STUDIO_LITE=1 draws curves with fewer steps. nf_ (the loudspeakers) and the pieces of the live modules stay as they are
LITE = os.environ.get('STUDIO_LITE') == '1'
if LITE:
    _lathe, _cushion, _boxes = lathe, cushion, boxes
    def lathe(name, prof, loc, m, segs=48, *a, **k): return _lathe(name, prof, loc, m, segs if name.startswith('nf_') else max(10, round(segs * .5)), *a, **k)
    def cushion(name, size, m, e1=.38, e2=.28, warp=None, nu=56, nv=28, *a, **k): return _cushion(name, size, m, e1, e2, warp, round(nu * .6), round(nv * .6), *a, **k)
    def boxes(name, parts, m, bevel=.003, *a, **k): return _boxes(name, parts, m, 0 if name in ('rs_lp', 'cr_lp', 'kb_keys', 'kc_black') else bevel, *a, **k)
    def tube(name, pts, radius, m, parent=None, res=6):
        """Four sides for a thin lead, six for a bar; steps by length and not by number of points."""
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 0 if radius < .0041 else 1; sp = cu.splines.new('NURBS'); n = len(pts); sp.points.add(n - 1); sp.use_endpoint_u = True; sp.order_u = 4 if n > 3 else n; cu.resolution_u = 1 if n > 20 else 2 if n == 2 else 4
        for q, w in zip(sp.points, pts): q.co = (*w, 1)
        t = bpy.data.objects.new(name, cu); COL.objects.link(t); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); me.materials.clear(); me.materials.append(m); me.name = name
        if not me.uv_layers: me.uv_layers.new(name='UVMap')
        me.uv_layers[0].name = 'UVMap'; me.shade_smooth(); return link(bpy.data.objects.new(name, me), parent)

# ------------------------------------------------------------------ materials of this room
S = 'studio/'                                                            # AH_ASSETS/tex/studio, see SOURCES.md
def lime_plaster(n=1536):
    """Off-white, put on by hand and pressed smooth: broad, shallow passes of the trowel that fade into each other, each with the faint drag lines of its blade, and a pinhole here and there. No sand: close to,
    sand reads as orange peel. Repeats at its edges. Gives colour and normals."""
    r = np.random.default_rng(31); h = np.zeros((n, n), np.float32); drag = np.zeros_like(h)
    for _ in range(420):
        L, W = r.uniform(110, 300), r.uniform(60, 130); R = int(math.hypot(L, W)) + 2; y, x = np.mgrid[-R:R, -R:R].astype(np.float32); t = r.uniform(0, math.pi); u = (x * math.cos(t) + y * math.sin(t)) / L; v = (y * math.cos(t) - x * math.sin(t)) / W
        q = np.clip(1 - u * u, 0, 1) * np.clip(1 - v * v, 0, 1); i = np.ix_((np.arange(-R, R) + r.integers(n)) % n, (np.arange(-R, R) + r.integers(n)) % n); k = q * q * .55; h[i] = h[i] * (1 - k) + k * (r.normal(0, .7) + r.uniform(-.5, .5) * v)
        line = np.convolve(r.normal(0, 1, 4 * R + 9) * (r.random(4 * R + 9) < .16), np.hanning(9) / 2, 'same'); drag[i] = drag[i] * (1 - k) + k * np.interp((v * W + u * L * r.uniform(-.02, .02)).ravel(), np.arange(-2 * R - 4, 2 * R + 5), line).reshape(v.shape)
    pit = field(n, 5, -.35).astype(np.float32); pit = np.clip(pit - 3.3, 0, 1) * 1.1; g = 5.0 * h + .085 * drag * np.clip(.35 + .6 * field(n, 12, -1.3), 0, 1).astype(np.float32) - pit; gy, gx = (np.roll(g, -1, a) - np.roll(g, 1, a) for a in (0, 1)); q = np.dstack([-gx, -gy, np.full_like(h, 2.6)]); q /= np.linalg.norm(q, axis=2)[..., None]
    return paint('lime_plaster', np.array((.700, .668, .600)) * (1 + .034 * field(n, 3, -1.6) + .070 * h)[..., None]), paint('lime_plaster_nor', q * .5 + .5, False)
def sealed_concrete(n=2048):
    """The scan is brown; a sealed studio slab is grey. Keep its marks, at half their strength, and give it one cool-warm drift."""
    a = to_linear(pixels(C + 'tex/studio/smooth_concrete_floor/diffuse.jpg')); q = a.shape[0] // n or 1; a = a[:n * q, :n * q].reshape(n, q, n, q, 3).mean((1, 3)); L = a.mean(2); L = (L / L.mean()) ** .42; c = field(n, 8, -1.7)
    return paint('sealed_concrete', (np.array((.205, .197, .186))[None, None] * (L * (1 + .07 * c))[..., None]))
def melange(name, tone, fleck, seed):
    """Thick wool cloth: the weave of the scan at four times its contrast, two yarns mixed, a little uneven as felted wool is."""
    a = to_linear(pixels(C + 'tex/studio/poly_wool_herringbone/diffuse.jpg'))[:1024, :1024].mean(2); n = a.shape[0]; L = (a / a.mean()) ** 1.7; k = np.clip(field(n, seed, -.12) * .34 + .06 * field(n, seed + 9, -1.2) + .26, 0, 1)[..., None]; return paint(name, (np.array(tone) * (1 - k) + np.array(fleck) * k) * L[..., None])
def WALL_PLASTER(): c, q = lime_plaster(); return mat('st_plaster', col=c, rough=.90, nortex=q, nor=1.0)
WALL_CONCRETE = lambda: mat('st_wall_concrete', S + 'concrete_wall_007', (1.15, 1.12, 1.16), nor=.45)
SLAB = mat('st_slab', col=sealed_concrete(), roughtex=C + 'tex/studio/smooth_concrete_floor/arm.jpg', nortex=C + 'tex/studio/smooth_concrete_floor/nor_gl.jpg', nor=.25, coat=.35)
def boards(x0, x1, y0, y1, w=.142):
    """Dark-stained oak boards, laid one by one along y: own length, own piece of the grain, own tone, a fine open joint."""
    tones = [mat(f'st_board_{i}', S + 'oak_veneer_01', c, nor=.55) for i, c in enumerate(((.225, .132, .080), (.190, .108, .064), (.262, .158, .098), (.208, .126, .082), (.170, .095, .056)))]; B = [bmesh.new() for _ in tones]; U = [b.loops.layers.uv.new('UVMap') for b in B]; g = .0011; e = .0016; x = x0
    while x < x1:
        y = y0 - rng.uniform(0, 1.6)
        while y < y1:
            q = y + rng.uniform(1.15, 2.35); k = rng.choices(range(5), (4, 4, 2, 4, 3))[0]; bm = B[k]; a = [(min(p, x1 + .1), min(max(r, y0 - .1), y1 + .1)) for p, r in ((x + g, y + g), (x + w - g, y + g), (x + w - g, q - g), (x + g, q - g))]; z = rng.uniform(-.0005, 0); top = [(p + (e if i in (0, 3) else -e), r + (e if i < 2 else -e), z) for i, (p, r) in enumerate(a)]; T = [bm.verts.new(p) for p in top]; D = [bm.verts.new((*p, z - .006)) for p in a]; ou, ov = rng.random(), rng.random()
            for f in [bm.faces.new(T)] + [bm.faces.new((D[i], D[(i + 1) % 4], T[(i + 1) % 4], T[i])) for i in range(4)]:
                for l in f.loops: c = l.vert.co; l[U[k]].uv = (ou + c.x / 1.1, ov + c.y / 1.1)
            y = q
        x += w
    for i, bm in enumerate(B): finish(bm, 'floor_boards', tones[i], (0, 0, 0), None, None, 'y')
WHITE = mat('st_white_paint', color=(.66, .645, .60), rough=.6)
TOP_WALNUT = lambda: mat('st_walnut', 'walnut_veneer', (.62, .60, .62), nor=.5)
TOP_OAK = lambda: mat('st_oak', S + 'oak_veneer_01', (.86, .80, .74), nor=.5)
CHAR = mat('st_charcoal', color=(.024, .025, .026), rough=.48)              # powder-coated steel
CASE = mat('st_case', color=(.040, .041, .043), rough=.55)                  # painted housings
SOFT = mat('st_soft_black', color=(.016, .016, .017), rough=.80)
SILVER = mat('st_silver', color=(.52, .52, .515), rough=.36, metal=.85)
weave = dict(rough=.96, nortex=C + 'tex/studio/poly_wool_herringbone/nor_gl.jpg', nor=1.6)
WOOL = mat('st_wool', col=melange('wool_oat', (.50, .41, .29), (.27, .215, .150), 41), **weave)
WOOL_R = mat('st_wool_rust', col=melange('wool_rust', (.31, .098, .050), (.13, .040, .026), 42), **weave)
WOOL_G = mat('st_wool_green', col=melange('wool_green', (.050, .098, .082), (.022, .046, .042), 44), **weave)
LEATHER = mat('st_leather', 'fabric_leather_02', (.40, .27, .25), nor=.9)        # its scan has one seam, at .35: keep the pieces clear of it
WINDOW_STEEL = mat('st_window_steel', color=(.018, .019, .020), rough=.42)
AMBER = mat('st_amber_led', color=(.1, .04, .01), rough=.4, emit=(1, .42, .08), emit_strength=5)
RED = mat('st_red_led', color=(.1, .01, .01), rough=.4, emit=(1, .05, .02), emit_strength=5)

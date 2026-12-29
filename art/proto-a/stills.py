"""Website prototype A: pictures of our objects for places that do not need live 3D.

  python ~/Projects/stoley-tools/ah-blender.py art/proto-a/stills.py -- single|book|lamp|door <out dir> [spp] [scale] [door angles, comma separated]

single  the newest record half out of its sleeve, seen from above, with its shadow, on nothing
book    the press kit as a cloth book with two of his photographs, on nothing
lamp    the table lamp against a wall in the green of the room's door: off and on, wide and tall
door    the room's own door from outside, ajar, with After Hours behind it"""
import os, sys
HERE_A = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE_A)); sys.path.insert(0, ROOT + '/art/after-hours')
from scene.kit import *
from scene.materials import *
from scene import zones
import numpy as np, tempfile
A = sys.argv[sys.argv.index('--') + 1:]; what = A[0]; OUT = os.path.abspath(A[1]); SPP = int(A[2]) if len(A) > 2 else 96; K = float(A[3]) if len(A) > 3 else 1
os.makedirs(OUT, exist_ok=True); PACK = C + 'gen/briefs/2026-12-24/pack/'; TMP = tempfile.TemporaryDirectory(prefix='proto_a_')
lin = lambda h: tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))

def camera(loc, target, lens_deg, w, h, shift=(0, 0), roll=0):
    c = bpy.data.cameras.new('cam'); c.sensor_fit = 'VERTICAL'; c.angle = math.radians(lens_deg); c.shift_x, c.shift_y = shift; c.clip_start = .01
    o = link(bpy.data.objects.new('cam', c)); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); scene.camera = o
    scene.render.resolution_x, scene.render.resolution_y = int(w * K), int(h * K); return o
def world(v, c=(1, 1, 1)):
    w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (*c, 1); b.inputs[1].default_value = v; return b
def shot(name):
    scene.render.filepath = f'{OUT}/{name}.png'; scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA' if scene.render.film_transparent else 'RGB'
    bpy.ops.render.render(write_still=True); print('shot', name, flush=True)
def ready(look='Khronos PBR Neutral'):
    gpu('proto-a ' + what); scene.cycles.samples = SPP; scene.view_settings.view_transform = look
def page_light():
    """The same light as on the live objects: a large soft key from the upper left, and a bright room."""
    world(.62); scene.render.film_transparent = True
    k = bpy.data.lights.new('key', 'SUN'); k.energy = 2.0; k.angle = math.radians(14); link(bpy.data.objects.new('key', k)).rotation_euler = Vector((.55, -.5, -1)).to_track_quat('-Z', 'Y').to_euler()
    a = bpy.data.lights.new('soft', 'AREA'); a.energy = 9; a.size = 1.2; o = link(bpy.data.objects.new('soft', a)); o.location = (-.7, .9, 1.1); o.rotation_euler = Vector((.7, -.9, -1.1)).to_track_quat('-Z', 'Y').to_euler()
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=4); me = bpy.data.meshes.new('page'); bm.to_mesh(me); bm.free(); p = link(bpy.data.objects.new('page', me)); p.is_shadow_catcher = True
def picture(name, w, h, path, loc, rz, t=.0006, rough=.45):
    m = mat('pic_' + name, col=path, rough=rough); me = quad(name, w / 2, h / 2, m); o = link(bpy.data.objects.new(name, me)); o.location = loc; o.rotation_euler = (-math.pi / 2, 0, rz); return o

if what == 'single':
    with stream('single'):
        r = empty('root'); r.rotation_euler.z = math.radians(9)
        box('card', (.315, .315, .0042), (0, 0, .0023), mat('card_dark', color=(.02, .018, .017), rough=.6), .0006, 1, parent=r, scale=None)
        q = picture('cover', .3142, .3142, PACK + 'twilight-zone.jpg', (0, 0, .00445), 0, rough=.62); q.parent = r; q.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .22
        from scene.modules import records as rec
        rec.record('x', r, (.148, .004, .0016), 0); 
        for o in bpy.data.objects:
            if o.name.startswith('label_'): o.data.materials[0] = mat('lab', col=PACK + 'twilight-zone.jpg', rough=.6)
        for o in r.children: 
            if o.name.startswith('record_'): o.rotation_euler.z = -.5
    page_light(); camera((.075, -.10, 1.75), (.075, -.004, 0), 20, 1500, 1150); ready(); shot('single')

if what == 'book':
    from scene.modules import foreground as fg
    def cover():
        n, w = 1360, 1000; y, x = np.mgrid[0:n, 0:w]; lo = bpy.data.images.load(PUBLIC + 'logo.png'); lw, lh = lo.size; a = np.array(lo.pixels[:], np.float32).reshape(lh, lw, 4)[..., 3]
        W2 = 760; ix = ((x - (w - W2) / 2 - 15) / W2 * lw).astype(int); iy = ((y - 640) / W2 * lw).astype(int); ok = (ix >= 0) & (ix < lw) & (iy >= 0) & (iy < lh); foil = np.where(ok, a[iy.clip(0, lh - 1), ix.clip(0, lw - 1)], 0)[..., None]
        r = np.random.default_rng(3); weave = lambda k, s: (1 + s * (r.normal(0, 1, (n, k)) * .5 + r.normal(0, 1, (n, 1)) * .3 + r.normal(0, 1, (1, k)) * .3))[..., None]
        cloth = np.array(lin('#B22A1B')); leaves = np.array((.62, .52, .38)) * (1 + .16 * np.clip(r.normal(0, 1, (n, 1)), -2, 2) + .03 * r.normal(0, 1, (n, 125)))[..., None]
        fg.TMP = TMP; return fg.paint('kit', np.hstack([(cloth * (1 - foil) + np.array((.90, .80, .62)) * foil) * weave(w, .10), cloth * weave(125, .08), leaves]))
    with stream('book'):
        m = mat('kit', col=cover(), rough=.72); fg.book('kit', fg.W, fg.D, .024, (0, 0, .0016), .10, m, True)
        white = mat('print_paper', color=(.86, .84, .80), rough=.5)
        for i, (f, w, h, x, y, a) in enumerate((('pinnacle-bw', .21, .14, .115, .055, -.20), ('sound-portrait', .125, .1875, .118, -.075, .16))):
            r = empty(f'print_{i}', (x, y, .0004 + i * .0005), a); box('sheet', (w + .012, h + .012, .0004), (0, 0, 0), white, 0, parent=r, scale=None); q = picture(f, w, h, PACK + f'photos/{f}.webp', (0, 0, .0003), 0); q.parent = r
    page_light(); camera((.045, -.62, 1.02), (.045, -.004, 0), 20, 1400, 1150); ready(); shot('book')

if what == 'lamp':
    from scene.modules import lamps
    with stream('lamps'): lamps.table_lamp(0, 0, 0)
    wall = mat('page_wall', color=lin('#29675A'), rough=.95); box('wall', (8, .02, 5), (0, .27, 2.4), wall, 0, scale=None, offs=(0, 0)) if False else None
    with stream('w'): box('wall', (8, .02, 5), (0, .27, 2.4), wall, 0); box('top', (8, 3, .02), (0, -1.2, -.01), wall, 0)
    ready('AgX'); bulb = [n for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED' and n.inputs['Emission Strength'].default_value > 0]; keep = [n.inputs['Emission Strength'].default_value for n in bulb]
    L = bpy.data.objects['L_table'].data
    for on in (1, 0):
        world(.05 if on else .10, (.62, .86, .74) if on else (.62, .86, .76)); L.energy = 30 if on else 0
        for n, v in zip(bulb, keep): n.inputs['Emission Strength'].default_value = v * .55 if on else 0
        for name, w, h, x, z, dist in (('wide', 1600, 1000, -.40, .34, 3.1), ('tall', 800, 1300, 0, .02, 3.1)):
            camera((x, -dist, z + .34), (x, 0, z), 20 if name == 'wide' else 25, w, h); shot(f'lamp-{name}-{"on" if on else "off"}')

if what == 'door':
    zones.build([z for z in zones.ZONES if z != 'pool']); bpy.context.view_layer.update()
    y0 = -4.11; back = -4.155; leaf = empty('leaf', (.088, back, 0)); parts = ('ent_door', 'ent_glass', 'ent_kick', 'ent_plate', 'ent_rose', 'ent_lever', 'ent_ball', 'ent_key', 'ent_latch')
    flip = Matrix.Translation((0, (y0 + back) / 2, 0)) @ Matrix.Diagonal((1, -1, 1, 1)) @ Matrix.Translation((0, -(y0 + back) / 2, 0)); inv = leaf.matrix_world.inverted()
    def copy(o, m):
        me = o.data.copy(); me.transform(m @ o.matrix_world); me.flip_normals(); return link(bpy.data.objects.new(o.name + '_out', me))
    bpy.context.view_layer.update(); inv = Matrix.Translation((-.088, -back, 0))
    for o in [o for o in bpy.data.objects if o.name.startswith(parts)]:
        c = copy(o, flip)
        for q in (o, c): mw = q.matrix_world.copy(); q.parent = leaf; q.matrix_parent_inverse = Matrix(); q.matrix_local = inv @ mw
    mid = Matrix.Translation((0, -4.1, 0)) @ Matrix.Diagonal((1, -1, 1, 1)) @ Matrix.Translation((0, 4.1, 0))
    for o in [o for o in bpy.data.objects if o.name.startswith(('ent_casing', 'ent_plinth'))]: copy(o, mid)
    with stream('door'):
        edge = mat('leaf_edge', color=(.075, .16, .12), rough=.6); gx0, gx1, gz0, gz1 = .365 - .088 - .02, .735 - .088 + .02, 1.31, 1.835       # the core leaves the glass free
        for x0, x1, z0, z1 in ((0, gx0, .026, 2.092), (gx1, .922, .026, 2.092), (gx0, gx1, .026, gz0), (gx0, gx1, gz1, 2.092)): box('leaf_core', (x1 - x0, .017 if .01 < x0 or x1 < .9 else .040, z1 - z0), ((x0 + x1) / 2, .0225, (z0 + z1) / 2), edge, 0, scale=None, parent=leaf)
        for x in (.0008, .9212): box('leaf_edge', (.0016, .044, 2.066), (x, .0225, 1.059), edge, 0, scale=None, parent=leaf)
        dark = mat('page_dark', color=lin('#7E3424'), rough=.92)
        for x0, x1, z0, z1 in ((-9, .05, 0, 6), (1.05, 10, 0, 6), (.05, 1.05, 2.13, 6)): box('outside', (x1 - x0, .02, z1 - z0), ((x0 + x1) / 2, -4.211, (z0 + z1) / 2), dark, 0, scale=None)
        box('street', (20, 9, .02), (0, -8.71, -.012), dark, 0, scale=None)
    l = light('L_out', 'AREA', (3.2, -8.2, 3.6), 150, 1.6, (1, .80, .62), (.45, -4.2, 1.1)); l.visible_camera = False
    s = light('L_spill', 'AREA', (.75, -1.6, 2.3), 130, .9, (1, .62, .30), (.7, -4.6, .4)); s.visible_camera = s.visible_glossy = False
    ready('AgX'); scene.view_settings.exposure = 1.0
    camera((1.75, -8.6, 1.40), (.60, -4.2, 1.10), 34, 1600, 1000, shift=(-.17, 0))
    for i, a in enumerate(A[4].split(',') if len(A) > 4 else ['24']):
        leaf.rotation_euler.z = -math.radians(float(a)); shot(f'door-{i:02d}')

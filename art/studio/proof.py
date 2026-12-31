"""Do the web models hold? Imports the packed GLB files again.

  ... --python proof.py -- piece <folder of GLBs> <name> <out folder>       alone in neutral light: front, side, three-quarter, wireframe
  ... --python proof.py -- room  <folder of GLBs> <out folder> [samples]    in the approved night, seen from the approved camera: whole and one long-lens crop for each piece, the originals and then the models"""
import os, sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio.common import *

mode, src, *rest = sys.argv[sys.argv.index('--') + 1:]; src = os.path.abspath(src); D = bpy.data.objects
def load(name):
    """The packed file; if this Blender cannot read meshopt, the same file unpacked by pack.mjs."""
    before = set(D); packed = f'{src}/{name}.glb'; plain = f'{src}/{name}-plain.glb'; f = plain if os.path.exists(plain) else packed; bpy.ops.import_scene.gltf(filepath=f); new = [o for o in D if o not in before]
    for o in new:
        if o.name.startswith(('record_test-loop-b', 'disc_test-loop-b', 'label_test-loop-b')): o.hide_render = True
    bpy.context.view_layer.update(); print('LOADED', os.path.basename(f), sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in new if o.type == 'MESH'), 'triangles'); return new
def camera(pos, aim, fov=None, ortho=None):
    c = bpy.data.cameras.new('cam'); c.clip_start = .02; o = link(bpy.data.objects.new('cam', c)); o.location = pos; o.rotation_euler = (Vector(aim) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); scene.camera = o; c.sensor_fit = 'VERTICAL'
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    else: c.angle = math.radians(fov)
def shoot(path, w, h, spp, exposure=0.0, look='AgX - Medium High Contrast'):
    s = scene.cycles; s.samples = spp; s.use_adaptive_sampling = True; s.max_bounces = 10; s.sample_clamp_indirect = 5; scene.view_settings.look = look; scene.view_settings.exposure = exposure; scene.render.resolution_x, scene.render.resolution_y = w, h; scene.render.filepath = os.path.abspath(path); bpy.ops.render.render(write_still=True)

if mode == 'piece':
    name, out = rest[:2]; new = load(name); os.makedirs(out, exist_ok=True); show = [o for o in new if o.type == 'MESH' and not (name == 'deck' and any(q in o.name for q in ('annie', 'kilimanjaro', 'push-that', 'seeking', 'yesu', 'loop-b')))]
    for o in new:
        if o.type == 'MESH' and o not in show: o.hide_render = True
    P = [o.matrix_world @ Vector(c) for o in show for c in o.bound_box]; lo, hi = (Vector([f(p[i] for p in P) for i in range(3)]) for f in (min, max)); mid = (lo + hi) / 2; size = (hi - lo).length
    w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.80, .81, .83, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
    panel('key', size * 1.4, mid + Vector((-size * 1.2, -size * 1.5, size * 1.5)), 55 * size * size, (1, .97, .93), mid, True); panel('rim', size, mid + Vector((size * 1.6, size * .6, size * 1.1)), 30 * size * size, (.9, .95, 1), mid, True); gpu('proof ' + name)
    def frame(d):                                                          # the whole piece in a 4:3 picture, seen along d
        q = (-d).to_track_quat('-Z', 'Y'); x, y = q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0)); w, h = ([f(p.dot(e) for p in P) for f in (min, max)] for e in (x, y)); c = mid + x * (sum(w) / 2 - mid.dot(x)) + y * (sum(h) / 2 - mid.dot(y)); camera(c + d.normalized() * size * 4, c, ortho=max(h[1] - h[0], (w[1] - w[0]) * .75) * 1.12)
    for v, d in dict(front=Vector((0, -1, 0)), side=Vector((1, 0, 0)), three=Vector((-.62, -1, .55))).items(): frame(d); shoot(f'{out}/{name}-{v}.png', 800, 600, 64, .3)
    m = bpy.data.materials.new('wire'); m.use_nodes = True; t = m.node_tree; n = t.nodes; wi = n.new('ShaderNodeWireframe'); wi.use_pixel_size = True; wi.inputs[0].default_value = .9; e = n.new('ShaderNodeEmission'); mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (.86, .85, .82, 1); mx.inputs[7].default_value = (.02, .05, .12, 1); t.links.new(wi.outputs[0], mx.inputs[0]); t.links.new(mx.outputs[2], e.inputs[0]); t.links.new(e.outputs[0], n['Material Output'].inputs[0])
    for o in show: o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
    scene.view_settings.view_transform = 'Standard'; shoot(f'{out}/{name}-wire.png', 1200, 900, 48, look='None'); sys.exit(0)

from studio import room
out = rest[0]; spp = int(rest[1]) if len(rest) > 1 else 96; os.makedirs(out, exist_ok=True); room.build(True); AT = room.places(); EYE = room.CAMS['main'][0]; still = D['tv_screen'].data.materials[0]
SHOTS = {'whole': (room.CAMS['main'][1], room.CAMS['main'][2], 1440, 900), 'crt': (AT['crt'] @ Vector((0, -.1, .22)), 10.5, 900, 700), 'neon': (AT['neon'] @ Vector((.40, 0, .20)), 12.5, 900, 700), 'monitor': (AT['monitor_l'] @ Vector((0, 0, .18)), 8, 900, 700), 'deck': (Vector((-.60, 1.70, .80)), 8.5, 900, 700)}; gpu('proof room'); scene.render.use_persistent_data = True
def series(tag):
    for k, (aim, fov, w, h) in SHOTS.items(): camera(EYE, aim, fov); shoot(f'{out}/{k}-{tag}.png', w, h, spp, .4)
    camera((-.36, 1.16, 1.13), (-.585, 1.70, .83), 32); shoot(f'{out}/deckview-{tag}.png', 900, 560, spp, .4)
series('original'); kids = lambda n: [o for o in D[n].children_recursive if o.type == 'MESH']; gone = kids('tv') + kids('turntable') + [o for o in D if o.name.startswith(('neon_tubes', 'neon_ends', 'cable_sign', 'sign_box', 'nf_'))]; print('REMOVED', len(gone), 'objects'); [bpy.data.objects.remove(o) for o in gone]
for k, M in (*AT.items(), ('deck', Matrix())):
    new = load(k.split('_')[0])
    for o in new:
        if o.parent is None: o.matrix_world = M @ o.matrix_world
        if o.name.startswith('tv_screen'): o.data.materials.clear(); o.data.materials.append(still)
bpy.context.view_layer.update(); series('model')

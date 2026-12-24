"""Bake one zone's Cycles lighting to UV2 lightmaps and export its GLB.
  Blender -b --factory-startup --python bake_export.py -- <zone> <lightmap px> <samples> [outdir] [pano]
The other zones listed as its context are in the scene for their light, but are not baked or exported.
`pano` also renders the reflection panorama, which every zone shares; without it the published one stays.
Writes <outdir>/<zone>/scene_raw.glb, lm_<group>.npy (denoised) and raw_<group>.npy, scene-data.json, scans.json and, with pano, room.hdr. Then run postprocess.sh <zone>."""
import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene.kit import *
from scene import zones, cameras
import numpy as np
ARGS = sys.argv[sys.argv.index('--') + 1:]
ZONE = ARGS[0]; Z = zones.ZONES[ZONE]; RES, SPP = int(int(ARGS[1]) * Z['lightmap']), int(ARGS[2]); ARGS = ARGS[3:]
B = os.path.join(HERE, next((a for a in ARGS if a != 'pano'), 'build'), ZONE) + '/'; os.makedirs(B, exist_ok=True)
T0 = time.time(); log = lambda *a: print('[bake %s %.0fs]' % (ZONE, time.time() - T0), *a, flush=True)
zones.build([ZONE, *Z['context']]); bpy.context.view_layer.update()
MODS = {o.name: zones.module(o['ah_module']) for o in bpy.data.objects}
get = lambda o, key, default=(): getattr(MODS[o.name], key, default)
PIVOTS = {p: m for m in MODS.values() for p in getattr(m, 'PIVOTS', ())}

def owner(o):
    while o:
        if o.name in PIVOTS: return o.name
        o = o.parent
def top(o):
    while o.parent: o = o.parent
    return o.name
def cull(o, keep):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.normal)], context='FACES'); bm.to_mesh(o.data); bm.free()

groups = {}; dyn = {}
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    if o.data.users > 1: o.data = o.data.copy()
    for uv in o.data.uv_layers:
        if uv.name != 'UVMap' and len(o.data.uv_layers) == 1: uv.name = 'UVMap'
    if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
    if o.name in get(o, 'BOUNCE_ONLY'): continue
    mine = zones.zone_of(o) == ZONE; d = owner(o)
    if d:
        if mine: dyn.setdefault(d, []).append(o)
        continue
    k = zones.match(get(o, 'KEEP', {}), o.name)
    if k: cull(o, k if callable(k) else lambda n: n.dot(Vector(k)) > .5)
    if mine:
        g = get(o, 'GROUP', None); g = g if isinstance(g, str) else zones.match(g, top(o))
        if not g: sys.exit(f'{o.name}: its module gives no lightmap GROUP for "{top(o)}"')
        groups.setdefault(g, []).append(o)

def join(obs, name, parent=None):
    dg = bpy.context.evaluated_depsgraph_get(); inv = parent.matrix_world.inverted() if parent else Matrix()
    out = []
    for o in obs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)) ; me.transform(inv @ o.matrix_world)
        if o.matrix_world.determinant() < 0: me.flip_normals()
        if not me.uv_layers: me.uv_layers.new(name='UVMap')
        n = bpy.data.objects.new(name, me); COL.objects.link(n); out.append(n)
    for o in obs: bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for n in out: n.select_set(True)
    bpy.context.view_layer.objects.active = out[0]; bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = name; j.data.name = name
    if parent: j.parent = parent; j.matrix_parent_inverse = Matrix()
    return j
for d, obs in dyn.items():
    if d.startswith(tuple(getattr(PIVOTS[d], 'SEPARATE', ())) or ('\0',)): continue
    join(obs, d + '_mesh', bpy.data.objects[d])
stat = {g: join(o, 'static_' + g) for g, o in groups.items()}
log('joined', {g: sum(len(p.vertices) - 2 for p in o.data.polygons) for g, o in stat.items()})

for g, o in stat.items():
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    lm = o.data.uv_layers.new(name='Lightmap'); o.data.uv_layers.active = lm
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0015, area_weight=0, scale_to_bounds=False)
    if g in Z['texels']:
        bpy.ops.object.mode_set(mode='OBJECT'); uv = o.data.uv_layers['Lightmap'].data
        for p in o.data.polygons:
            k = Z['texels'][g](p.center)
            if k != 1:
                for l in p.loop_indices: uv[l].uv = uv[l].uv * k
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=.0015)
    bpy.ops.object.mode_set(mode='OBJECT'); log('uv2', g, [u.name for u in o.data.uv_layers])

# --- bake: irradiance only, geometric normals (the runtime re-applies normal-map detail)
gpu(f'bake {ZONE} {RES}px {SPP}spp'); scene.cycles.samples = SPP; scene.cycles.use_adaptive_sampling = False
cut = []
for m in bpy.data.materials:
    if not m.node_tree: continue
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED' and n.inputs['Normal'].is_linked:
            l = n.inputs['Normal'].links[0]; cut.append((m, l.from_socket, n.inputs['Normal'])); m.node_tree.links.remove(l)
metal = []                                               # metals have no diffuse, which would bake black: treat as dielectric here
for m in bpy.data.materials:
    for n in (m.node_tree.nodes if m.node_tree else ()):
        if n.type == 'BSDF_PRINCIPLED':
            i = n.inputs['Metallic']; metal.append((m, i, i.default_value, i.links[0].from_socket if i.is_linked else None))
            if i.is_linked: m.node_tree.links.remove(i.links[0])
            i.default_value = 0
for m in set(MODS.values()):
    for n in getattr(m, 'HIDE_IN_BAKE', ()):
        for c in bpy.data.objects[n].children_recursive: c.hide_render = True
for g, o in stat.items():
    im = bpy.data.images.new('lm_' + g, RES, RES, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'
    tmp = []
    for m in o.data.materials:
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n; tmp.append((m, n))
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=6, use_clear=True)
    px = np.empty(RES * RES * 4, np.float32); im.pixels.foreach_get(px); np.save(B + f'raw_{g}.npy', px.reshape(RES, RES, 4)[::-1, :, :3])
    for m, n in tmp: m.node_tree.nodes.remove(n)
    log('baked', g)
for m, a, b in cut: m.node_tree.links.new(a, b)
for m, i, v, s in metal:
    i.default_value = v
    if s: m.node_tree.links.new(s, i)

# --- local reflection panorama, seen from just in front of the console
if 'pano' in ARGS:
    cam = bpy.data.cameras.new('pano'); cam.type = 'PANO'
    (cam if hasattr(cam, 'panorama_type') else cam.cycles).panorama_type = 'EQUIRECTANGULAR'
    po = link(bpy.data.objects.new('pano', cam)); po.location = (-.45, .75, 1.15); po.rotation_euler = (math.pi / 2, 0, 0)
    scene.camera = po; scene.render.resolution_x, scene.render.resolution_y = 512, 256
    scene.render.image_settings.file_format = 'HDR'; scene.render.filepath = B + 'room.hdr'; scene.cycles.samples = 128
    bpy.ops.render.render(write_still=True); bpy.data.objects.remove(po); log('pano')

yup = lambda v: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]
data = {'id': ZONE, 'white': Z['white'], 'hue': Z.get('hue', {}), 'cameras': {n: {'position': yup(p), 'target': yup(t), 'fov': f} for n, (p, t, f) in cameras.CAMS.items()} if Z['cameras'] else {}, 'lights': []}
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.data.type != 'AREA' and zones.zone_of(o) == ZONE:
        l = o.data; d = o.matrix_world.to_quaternion() @ Vector((0, 0, -1)); p = o.matrix_world.translation
        e = {'name': o.name, 'type': l.type.lower(), 'position': yup(p), 'color': [round(c, 3) for c in l.color], 'intensity': round(l.energy / (4 * math.pi), 3)}
        if l.type == 'SPOT': e.update(target=yup(p + d), angle=round(l.spot_size / 2, 4), penumbra=round(l.spot_blend, 2))
        data['lights'].append(e)
json.dump(data, open(B + 'scene-data.json', 'w'), indent=1)
json.dump({m.name: m['ah_scan'] for m in bpy.data.materials if 'ah_scan' in m}, open(B + 'scans.json', 'w'))

for n in Z['modules']:
    if hasattr(zones.module(n), 'before_export'): zones.module(n).before_export()
MINE = {n for n, m in MODS.items() if m in [zones.module(x) for x in Z['modules']] and n not in getattr(m, 'BOUNCE_ONLY', ())}
MINE |= {o.name for o in stat.values()} | {d + '_mesh' for d in dyn}
for o in list(bpy.data.objects):
    if o.type in ('LIGHT', 'CAMERA') or o.name not in MINE: bpy.data.objects.remove(o)
for o in list(bpy.data.objects):
    if o.name.startswith('src_') or (o.type == 'EMPTY' and not o.children): bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=B + 'scene_raw.glb', export_format='GLB', export_yup=True, export_apply=False, export_animations=False, export_image_format='AUTO')
log('exported', os.path.getsize(B + 'scene_raw.glb') // 1024, 'KB')

# --- the bake is noisy at any affordable sample count: indirect light shows as blotches a few texels wide
from scene.denoise import denoise
for g in stat:
    raw = np.load(B + f'raw_{g}.npy'); np.save(B + f'lm_{g}.npy', denoise(raw, B + 'dn_' + g)); log('denoised', g)

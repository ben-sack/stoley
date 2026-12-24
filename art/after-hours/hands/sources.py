"""Hand candidates, each loaded as one right hand with whatever rig it came with. Nothing here enters the site.
Files come from AH_ASSETS/hands/<candidate>/; see comparison.md for where each was downloaded and its licence."""
import bpy, bmesh, gzip, json, math, os, sys
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import ASSETS
D = os.path.join(ASSETS, 'hands') + '/'

def skin(name, col=None, nor=None, rough=.5, flat=(.55, .33, .24), nscale=1.0, tint=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    b.inputs['Base Color'].default_value = (*flat, 1)
    def tex(f, data):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f, check_existing=True) if isinstance(f, str) else f
        if data: t.image.colorspace_settings.name = 'Non-Color'
        t.image.alpha_mode = 'CHANNEL_PACKED'; return t
    if col:
        c = tex(col, False).outputs['Color']
        if tint:
            x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; nt.links.new(c, x.inputs[6]); x.inputs[7].default_value = (*tint, 1); c = x.outputs[2]
        nt.links.new(c, b.inputs['Base Color'])
    if nor:
        n = nt.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value = nscale; nt.links.new(tex(nor, True).outputs['Color'], n.inputs['Color']); nt.links.new(n.outputs[0], b.inputs['Normal'])
    return m

def new_objects(fn):
    before = set(bpy.data.objects); fn(); return [o for o in bpy.data.objects if o not in before]

def keep_verts(o, test):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not test(v.index)], context='VERTS'); bm.to_mesh(o.data); bm.free()

def keep_groups(o, words, least=.3):
    ids = {g.index for g in o.vertex_groups if any(w in g.name for w in words)}
    ok = {v.index for v in o.data.vertices if sum(g.weight for g in v.groups if g.group in ids) > least}; keep_verts(o, ok.__contains__)

def webxr():
    n = new_objects(lambda: bpy.ops.import_scene.gltf(filepath=D + 'webxr-generic-hand/right.glb'))
    o = next(x for x in n if x.name.startswith('r_hand')); a = next(x for x in n if x.type == 'ARMATURE')
    o.data.materials.clear(); o.data.materials.append(skin('webxr')); return o, a

def steamvr():
    n = new_objects(lambda: bpy.ops.import_scene.fbx(filepath=D + 'steamvr-glove/vr_glove_right_model_slim.fbx'))
    o = next(x for x in n if x.type == 'MESH'); a = next(x for x in n if x.type == 'ARMATURE')
    o.data.materials.clear(); o.data.materials.append(skin('steamvr', nor=D + 'steamvr-glove/vr_glove_normal.png', flat=(.05, .05, .05), rough=.6)); return o, a

def mint():
    n = new_objects(lambda: bpy.ops.import_scene.gltf(filepath=D + 'mint-human-hand/human-hand-model.glb')); return next(x for x in n if x.type == 'MESH'), None

def oga():
    n = new_objects(lambda: bpy.ops.import_scene.fbx(filepath=D + 'oga-fps-arms/x/FPS ARMS RIG 1.fbx'))
    o = next(x for x in n if x.type == 'MESH'); a = next(x for x in n if x.type == 'ARMATURE')
    keep_groups(o, [w + s for w in ('hand', 'thumb.01', 'thumb.02', 'thumb.03', 'palm_index', 'palm_middle', 'palm_ring', 'palm_pinky', *(f'f_{f}.0{i}' for f in ('index', 'middle', 'ring', 'pinky') for i in (1, 2, 3))) for s in ('.R',)])
    o.data.materials.clear(); o.data.materials.append(skin('oga', D + 'oga-fps-arms/x/new_diff.png')); return o, a

def rocketbox():
    n = new_objects(lambda: bpy.ops.import_scene.fbx(filepath=D + 'rocketbox-business-male-01/Business_Male_01.fbx'))
    o = next(x for x in n if x.type == 'MESH'); a = next(x for x in n if x.type == 'ARMATURE')
    keep_groups(o, ['R Hand', 'R Finger']); r = D + 'rocketbox-business-male-01/m005_body_'
    o.data.materials.clear(); o.data.materials.append(skin('rocketbox', r + 'color.tga', r + 'normal.tga'))
    for p in o.data.polygons: p.material_index = 0
    return o, a

def blender_scan(levels=None):
    f = D + 'blender-human-base-meshes/x/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend'
    with bpy.data.libraries.load(f) as (a, c): c.objects = [n for n in a.objects if n == 'Hand  - Realistic']
    o = c.objects[0]; bpy.context.scene.collection.objects.link(o); o.asset_clear()
    m = o.modifiers[0]; m.levels = m.render_levels = m.total_levels if levels is None else levels
    o.data.materials.clear(); o.data.materials.append(skin('scan')); o.data.shade_smooth(); return o, None

MH_SKINS = {'aksel': ('mindfront_aksel_skin/Aksel_Skin_diffuse.png', 'mindfront_aksel_skin/Aksel_Skin_NRM.png'),
            'african': ('mindfront_skin_male_african_middleage/skin_male_african_middleage.png', 'mindfront_skin_male_african_middleage/skin_male_african_middleage_NRM.png'),
            'eurasian': ('onlytheghosts_old_eurasian_male/old_eurasian_male_diffuse.png', None), 'bronze': ('toigo_light_skin_male_bronze/young_lightskinned_male_diffuse_Bronze.png', None)}

def makehuman(which='aksel', target='caucasian-male-young', forearm=True, upper=False):
    """MakeHuman's CC0 base mesh, shape target, weights and rig, read as plain data: no MakeHuman or MPFB code is used."""
    co, uv, faces, g = [], [], [], ''; joints = {}
    for l in open(D + 'mpfb2-data/base.obj'):
        t = l.split()
        if not t: continue
        if t[0] == 'v': co.append(Vector(map(float, t[1:4])))
        elif t[0] == 'vt': uv.append(tuple(map(float, t[1:3])))
        elif t[0] == 'g': g = t[1]
        elif t[0] == 'f':
            f = [tuple(int(i) - 1 for i in x.split('/')[:2]) for x in t[1:]]
            if g == 'body': faces.append(f)
            elif g.startswith('joint-'): joints.setdefault(g, set()).update(i for i, _ in f)
    for l in gzip.open(D + f'mpfb2-data/targets/{target}.target.gz', 'rt'):
        t = l.split()
        if len(t) == 4 and t[0].isdigit(): co[int(t[0])] += Vector(map(float, t[1:]))
    conv = lambda v: Vector((v.x, -v.z, v.y)) * .1                                       # decimetres, Y up, facing +Z -> Blender
    W = {k: v for k, v in json.load(open(D + 'mpfb2-data/weights.default.json'))['weights'].items() if k.endswith('.R') and k.startswith(('finger', 'metacarpal', 'wrist') + (('lowerarm',) if forearm else ()) + (('upperarm',) if upper else ()))}
    s = {}
    for v in W.values():
        for i, w in v: s[i] = s.get(i, 0) + w
    keep = sorted(i for i, w in s.items() if w > .5); idx = {i: n for n, i in enumerate(keep)}
    fs = [f for f in faces if all(i in idx for i, _ in f)]
    me = bpy.data.meshes.new('mh_hand'); me.from_pydata([conv(co[i]) for i in keep], [], [[idx[i] for i, _ in f] for f in fs])
    u = me.uv_layers.new(name='UVMap').data
    for l, t in zip(u, (t for f in fs for _, t in f)): l.uv = uv[t]
    o = bpy.data.objects.new('mh_hand', me); bpy.context.scene.collection.objects.link(o); me.shade_smooth()
    for k, v in W.items():
        vg = o.vertex_groups.new(name=k)
        for i, w in v:
            if i in idx: vg.add([idx[i]], w, 'REPLACE')
    rig = json.load(open(D + 'mpfb2-data/rig.default.json')); rig = rig.get('bones', rig)
    def at(j):
        if j['strategy'] == 'CUBE': ids = joints[j['cube_name']]
        elif j['strategy'] == 'VERTEX': ids = [j['vertex_index']]
        else: ids = j['vertex_indices']
        return conv(sum((co[i] for i in ids), Vector()) / len(ids))
    ar = bpy.data.objects.new('mh_rig', bpy.data.armatures.new('mh_rig')); bpy.context.scene.collection.objects.link(ar)
    bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode='EDIT')
    for k in W: b = ar.data.edit_bones.new(k); b.head, b.tail = at(rig[k]['head']), at(rig[k]['tail']); b.roll = rig[k]['roll']
    for k in W:
        if rig[k]['parent'] in W: ar.data.edit_bones[k].parent = ar.data.edit_bones[rig[k]['parent']]
    bpy.ops.object.mode_set(mode='OBJECT')
    c, n = MH_SKINS[which]; r = D + 'makehuman-skins02/x/skins/'
    me.materials.append(skin('mh_' + which, r + c, n and r + n, nscale=.7)); o.modifiers.new('rig', 'ARMATURE').object = ar
    return o, ar

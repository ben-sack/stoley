"""The remote for the television: a plain dark handset of our own, no name, no lettering. 42 x 148 x 15 mm. Writes remote.glb: one node `remote`, no pictures.
Its origin is the middle of the body, its long side runs along the page's -z (away from the hand), its keys look up.

  python ~/Projects/stoley-tools/ah-blender.py art/studio/seat/remote.py -- art/studio/seat/remote.glb"""
import bpy, bmesh, math, os, sys
from mathutils import Matrix
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); bpy.ops.wm.read_factory_settings(use_empty=True)
W, L, H = .042, .148, .015
def mat(n, c, rough):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough; return m
M = [mat('remote_body', (.017, .017, .018), .52), mat('remote_keys', (.062, .061, .058), .62), mat('remote_red', (.30, .024, .016), .5)]
bm = bmesh.new()
def part(size, at, bevel, seg, m, taper=0):
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1); bmesh.ops.scale(b, vec=size, verts=b.verts)
    for v in b.verts:
        if v.co.z < 0 and taper: v.co.x *= 1 - taper; v.co.y *= 1 - taper * .3
    up = [e for e in b.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > size[2] * .5]
    if bevel[0]: bmesh.ops.bevel(b, geom=up, offset=bevel[0], segments=seg[0], affect='EDGES', profile=.5)
    if bevel[1]: bmesh.ops.bevel(b, geom=[e for e in b.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6 and len(e.link_faces) == 2 and e.calc_face_angle(0) > .8], offset=bevel[1], segments=seg[1], affect='EDGES', profile=.5)
    for f in b.faces: f.material_index = m
    bmesh.ops.translate(b, vec=at, verts=b.verts); me = bpy.data.meshes.new('t'); b.to_mesh(me); b.free(); bm.from_mesh(me)
def key(x, y, r, m, h=.0011, n=14):
    b = bmesh.new(); bmesh.ops.create_cone(b, cap_ends=True, segments=n, radius1=r, radius2=r * .86, depth=h); bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.z < -.9], context='FACES')
    for f in b.faces: f.material_index = m
    bmesh.ops.translate(b, vec=(x, y, H / 2 + h / 2 - .0001), verts=b.verts); me = bpy.data.meshes.new('t'); b.to_mesh(me); b.free(); bm.from_mesh(me)
part((W, L, H), (0, 0, 0), (.0085, .0026), (4, 2), 0, .10)
key(0, .058, .0042, 2)                                                    # on and off, at the far end
for r in range(4):
    for c in (-1, 0, 1): key(c * .0118, .038 - r * .0118, .0038, 1)
for s in (-1, 1): part((.0085, .026, .0018), (s * .0095, -.028, H / 2 + .0004), (.0036, 0), (3, 0), 1)      # two rockers
bmesh.ops.triangulate(bm, faces=bm.faces[:]); me = bpy.data.meshes.new('remote'); bm.to_mesh(me); bm.free(); [me.materials.append(m) for m in M]; me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
o = bpy.data.objects.new('remote', me); bpy.context.scene.collection.objects.link(o); print('REMOTE', len(me.polygons), 'triangles')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_texcoords=False, export_apply=False); print('REMOTE', os.path.getsize(OUT), 'bytes')

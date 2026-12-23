"""One module alone, in the same neutral light every time, so work on different objects can be compared.

  Blender -b --factory-startup --python preview.py -- <module> <out.png> [--only <object prefix>] [--own-lights] [--angle az,el] [--px 800] [--spp 20]

Neutral means a mid-grey sweep, one large soft key, a weak fill and a rim, all white and scaled to the object. The module's
own lamps are switched off unless --own-lights is given. Emissive surfaces such as bulbs still glow."""
import os, sys, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene.kit import *
from scene import zones

p = argparse.ArgumentParser(prog='preview.py')
p.add_argument('module'); p.add_argument('out'); p.add_argument('--only'); p.add_argument('--own-lights', action='store_true')
p.add_argument('--angle'); p.add_argument('--px', type=int, default=800); p.add_argument('--spp', type=int, default=20)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
m = zones.build_module(a.module); opt = getattr(m, 'PREVIEW', {})
az, el = map(float, a.angle.split(',')) if a.angle else opt.get('angle', (-28, 18))      # degrees; 0,0 looks straight at the front (-Y)
bpy.context.view_layer.update()

def chain(o):
    while o: yield o.name; o = o.parent
for o in list(bpy.data.objects):
    if (o.type == 'LIGHT' and not a.own_lights) or o.name.startswith(tuple(opt.get('hide', ())) or ('\0',)) \
            or (a.only and o.type == 'MESH' and not any(n.startswith(a.only) for n in chain(o))): bpy.data.objects.remove(o)
pts = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == 'MESH' for c in o.bound_box]
if not pts: sys.exit(f'nothing to show in {a.module}' + (f' with prefix {a.only}' if a.only else ''))
lo, hi = (Vector([f(q[i] for q in pts) for i in range(3)]) for f in (min, max)); mid = (lo + hi) / 2; R = (hi - lo).length / 2

direction = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
c = bpy.data.cameras.new('preview'); c.sensor_fit = 'VERTICAL'; c.angle = math.radians(30); c.clip_start = R * .01; c.clip_end = R * 100
cam = link(bpy.data.objects.new('preview', c)); cam.location = mid + direction * R / math.sin(math.radians(15)) * .95
cam.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler(); scene.camera = cam

me = bpy.data.meshes.new('sweep'); g = bmesh.new(); bmesh.ops.create_grid(g, x_segments=1, y_segments=1, size=R * 40); g.to_mesh(me); g.free()
me.materials.append(mat_grey := bpy.data.materials.new('sweep')); mat_grey.use_nodes = True
mat_grey.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.18, .18, .18, 1); mat_grey.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
link(bpy.data.objects.new('sweep', me)).location = (mid.x, mid.y, lo.z - R * .002)
right = direction.cross(Vector((0, 0, 1))).normalized() * -1
for name, off, power, size in (('key', direction * 1.6 - right * 2 + Vector((0, 0, 2.6)), 260, 2.2), ('fill', direction * 2 + right * 3 + Vector((0, 0, .8)), 50, 3), ('rim', -direction * 2.2 + right + Vector((0, 0, 2.4)), 150, 1.4)):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power * R * R; l.size = size * R
    o = link(bpy.data.objects.new(name, l)); o.location = mid + off * R; o.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.05, .05, .05, 1)

gpu(f'preview {a.module}'); scene.cycles.samples = a.spp
scene.render.resolution_x, scene.render.resolution_y = a.px, a.px * 3 // 4; scene.render.filepath = os.path.abspath(a.out)
bpy.ops.render.render(write_still=True)

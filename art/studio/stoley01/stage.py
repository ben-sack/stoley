"""Table, light, camera and captions for the pictures of STOLEY-01. Nothing here belongs to the instrument."""
from parts import *

def plain(name, color, rough=.6, emit=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit; b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Specular IOR Level'].default_value = 0
    return m

def world(color, strength):
    w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*color, 1); w.node_tree.nodes['Background'].inputs[1].default_value = strength

def area(name, loc, target, size, power, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = color
    o = link(bpy.data.objects.new(name, l)); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def camera(loc, target, lens=70, fstop=None, focus=None, ortho=None):
    c = bpy.data.cameras.new('cam'); c.lens = lens; c.clip_start = .01; c.clip_end = 50
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
    o = link(bpy.data.objects.new('cam', c)); o.location = loc; d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler() if abs(d.x) + abs(d.y) > 1e-6 else (0, 0, 0); scene.camera = o; bpy.context.view_layer.update(); return o

def sweep(color=(.42, .41, .39)):
    """Seamless paper: floor and back wall in one curve."""
    g = Geo(); p = fillet([(-3000, 0, 0), (1500, 0, 700), (1500, 3000, 0), (1510, 3000, 0), (1510, -10, 0), (-3000, -10, 0)], 16)
    g.rings([(p[::-1], -4000), (p[::-1], 4000)], plain('paper_sweep', color, .9), SIDEWAYS); return node('sweep', g.mesh('sweep', 40, uv=0), Matrix(), None)

def caption(cam, lines, x=-.94, y=-.90, size=.045, color=(.03, .03, .03)):
    """Lettering fixed to the picture. x and y run from -1 to 1; size is a share of the picture's height."""
    c = cam.data; d = .02; ar = scene.render.resolution_y / scene.render.resolution_x
    w = c.ortho_scale / 2 if c.type == 'ORTHO' else d * c.sensor_width / 2 / c.lens; h = w * ar; mt = plain('caption', color, 1, 1.0)
    for i, (t, k, f) in enumerate(reversed(lines)):
        me = text(t, size * k * h * 2 * 1000 * .7, f, 'LEFT', 6); o = node('caption', me, Matrix(), cam); me.materials.append(mt); o.scale = (MM,) * 3
        o.location = (x * w, y * h + sum(q[1] for q in lines[len(lines) - i:]) * size * h * 2 * 1.25, -d); o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False

def render(path, w, h, spp, pct=100, look='AgX - Medium High Contrast', exposure=0):
    if not hasattr(render, 'ready'): gpu('stoley01 ' + os.path.basename(path)); render.ready = True      # once: the lock is held until Blender ends
    scene.cycles.samples = spp; r = scene.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, pct
    scene.view_settings.look = look; scene.view_settings.exposure = exposure; r.filepath = os.path.abspath(path); jpg = path.endswith('.jpg'); r.image_settings.file_format = 'JPEG' if jpg else 'PNG'
    if jpg: r.image_settings.quality = 92
    else: r.image_settings.color_mode = 'RGB'
    bpy.ops.render.render(write_still=True)

def sheet(paths, out, across, half=False):
    """Pictures of the same size, side by side. half: at half their size."""
    import numpy as np
    A = []
    for p in paths:
        i = bpy.data.images.load(os.path.abspath(p)); a = np.empty(len(i.pixels), 'f'); i.pixels.foreach_get(a); a = a.reshape(i.size[1], i.size[0], 4); A.append((a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4 if half else a)
    rows = [np.concatenate(A[k:k + across], 1) for k in range(0, len(A), across)][::-1]; a = np.concatenate(rows, 0)
    o = bpy.data.images.new('sheet', a.shape[1], a.shape[0]); o.pixels.foreach_set(a.ravel()); o.filepath_raw = os.path.abspath(out); o.file_format = 'JPEG'; o.save(quality=92)

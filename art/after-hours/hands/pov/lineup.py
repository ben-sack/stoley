"""The five arms in the same poses, framing and light, as fine as the triangle limit would let them be in the browser.
  Blender -b --factory-startup --disable-autoexec --python lineup.py -- <new folder> [names]        Then sheet.py puts the pictures together."""
import os, sys, math
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, numpy as np
from mathutils import Vector, Matrix
import arms, sources
import gpu_lock
A = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(A[0]); os.makedirs(OUT, exist_ok=True)
S = arms.S; LEVELS = {'makehuman': 1, 'reom': 1, 'antonia': 0, 'godot': 1, 'mhr': 0}
def material(n):
    if n == 'makehuman': r = arms.sources.D + 'makehuman-skins02/x/skins/mindfront_aksel_skin/Aksel_Skin_'; return sources.skin(n, r + 'diffuse.png', r + 'NRM.png', nscale=.7)
    if n == 'reom':
        m = sources.skin(n, S + 'reom/textures/4K/LightSkin_Arms_BaseColor.jpg'); t = m.node_tree; b = t.nodes['Principled BSDF']
        i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(S + 'reom/textures/4K/Arms_ChannelPack.png'); i.image.colorspace_settings.name = 'Non-Color'
        c = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(i.outputs[0], c.inputs[0]); u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .4; u.inputs['Distance'].default_value = .002
        t.links.new(c.outputs[0], u.inputs['Height']); t.links.new(u.outputs[0], b.inputs['Normal'])
        k = t.nodes.new('ShaderNodeTexImage'); k.image = bpy.data.images.load(S + 'reom/textures/Reom_FingerNail.png'); k.image.colorspace_settings.name = 'Non-Color'
        x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; t.links.new(k.outputs[0], x.inputs[0]); t.links.new(b.inputs['Base Color'].links[0].from_socket, x.inputs[6]); x.inputs[7].default_value = (.62, .36, .29, 1); t.links.new(x.outputs[2], b.inputs['Base Color']); return m
    if n == 'antonia': return sources.skin(n, S + 'antonia/textures/arms_albedo.png')
    if n == 'godot': r = S + 'godot-xr-tools/textures/'; return sources.skin(n, r + 'caucasian_realistic_baseColor.png', r + 'hands_normal.png')
    return sources.skin(n, flat=(.55, .33, .24))
RELAXED = {2: (15, 22, 12), 3: (20, 28, 15), 4: (24, 32, 18), 5: (28, 34, 20)}
PINCH = {2: (48, 42, 18), 3: (30, 38, 20), 4: (34, 42, 24), 5: (36, 44, 26)}
CURL = {f: (78, 88, 48) for f in (2, 3, 4, 5)}
T = lambda *d: tuple(np.radians(d))
for name in (A[1].split(',') if len(A) > 1 else arms.ALL):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; h = arms.ALL[name](); m = material(name); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .5
    poses = [(arms.posed(h, RELAXED, t=T(0, 0, 0, 5, 8)), 0, 0), (arms.pinch(h, PINCH), 75, 0), (arms.posed(h, CURL, t=T(-5, 28, 0, 25, 30)), -28, 0), (arms.posed(h, RELAXED, wrist=math.radians(-50)), 80, -38)]
    R = np.stack((-h.side, h.palm, h.fwd))              # picture: fingers up, back of the hand to the camera, thumb to the left
    R[2] = np.cross(R[0], R[1]); size = 1; tris = 0
    for k, (a, turn, tilt) in enumerate(poses):
        me = h.mesh(h.skin(h.matrices(a))); me.materials.append(m); o = bpy.data.objects.new(f'{name}{k}', me); sc.collection.objects.link(o)
        if LEVELS[name]: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = LEVELS[name]
        o.matrix_world = Matrix.Translation(((k % 2 - .5) * .24 + (k // 2) * 2, 0, -.045)) @ Matrix.Rotation(math.radians(tilt), 4, 'Y') @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix(R.tolist()).to_4x4()
    bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); print('TRIS', name, len(e.loop_triangles))
    for x in (0, 2):
        for loc, en, si in (((-.5, -.6, .6), 9, .35), ((.7, -.5, .1), 2.2, .5), ((.2, .6, .5), 7, .25)):
            l = bpy.data.lights.new('l', 'AREA'); l.energy = en; l.size = si; q = bpy.data.objects.new('l', l); q.location = Vector(loc) + Vector((x, 0, 0)); q.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(q)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.06, .06, .06, 1)
    cam = bpy.data.cameras.new('c'); cam.lens = 85; c = bpy.data.objects.new('c', cam); c.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(c); sc.camera = c
    gpu_lock.acquire('hands: comparison'); sc.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; sc.cycles.samples = 20; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x, sc.render.resolution_y = 800, 480
    for i in (0, 1): c.location = (i * 2, -1.15, 0); sc.render.filepath = f'{OUT}/{name}-{i}.png'; bpy.ops.render.render(write_still=True)

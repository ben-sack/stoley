"""Low, broken rain cloud over the street at dusk: a real body of cloud, lit from above by the last cold light and from below by the city. Photographed once
into <work>/sky.exr; street.py looks at it and lets it shine on roofs and asphalt.

  Blender -b --factory-startup --python street_sky.py -- <out.exr> [width] [samples]

The picture is kept as slopes, a = x / y and b = z / y, as the street's camera sees them. One unit is 100 metres."""
import math, os, sys
A, B = (-1.1, 1.9), (0, 1.5)                                             # what the picture covers, in slopes

if __name__ == '__main__':
    sys.dont_write_bytecode = True
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from studio.common import *
    out, *rest = sys.argv[sys.argv.index('--') + 1:]; WIDE = int(rest[0]) if rest else 1536; SPP = int(rest[1]) if len(rest) > 1 else 128
    BASE, TOP_, REACH = 4.6, 9.5, 150

    m = bpy.data.materials.new('cloud'); m.use_nodes = True; t = m.node_tree; n = t.nodes; n.clear(); L = t.links.new
    def node(kind, inputs=(), **props):
        q = n.new('ShaderNode' + kind)
        for k, v in props.items(): setattr(q, k, v)
        for k, v in dict(inputs).items():
            if hasattr(v, 'bl_idname'): L(v, q.inputs[k])
            else: q.inputs[k].default_value = v
        return q
    calc = lambda op, *v, clamp=False: node('Math', enumerate(v), operation=op, use_clamp=clamp).outputs[0]
    ramp = lambda v, a, b, c=0.0, d=1.0, how='SMOOTHSTEP': node('MapRange', {0: v, 1: a, 2: b, 3: c, 4: d}, interpolation_type=how).outputs[0]
    P = node('NewGeometry').outputs['Position']; xyz = node('SeparateXYZ', {0: P}).outputs; z = xyz[2]
    noise = lambda size, detail, rough, move, squash=1.0, twist=0.0: node('TexNoise', {'Vector': node('Mapping', {0: P, 1: move, 3: (1, 1, squash)}).outputs[0], 'Scale': 1 / size, 'Detail': detail, 'Roughness': rough, 'Distortion': twist}).outputs[0]
    cover = noise(11, 2, .5, (31, 7, 0), .2); body = noise(4.4, 12, .62, (3, 11, 2), 1.25, .25); scrap = noise(2.2, 10, .66, (40, 3, 9), 1.8, .3)
    high = calc('DIVIDE', calc('SUBTRACT', z, BASE), TOP_ - BASE)
    lift = calc('MULTIPLY', ramp(high, 0, .16), ramp(high, 1, .45))                                         # flat underneath, billows on top
    d1 = ramp(calc('ADD', calc('ADD', body, calc('MULTIPLY', calc('SUBTRACT', cover, .5), .95)), calc('MULTIPLY', calc('SUBTRACT', lift, 1), .30)), .485, .545)
    d2 = calc('MULTIPLY', ramp(calc('ADD', scrap, calc('MULTIPLY', calc('SUBTRACT', cover, .5), .4)), .545, .62), calc('MULTIPLY', ramp(z, 3.0, 3.7), ramp(z, 5.6, 4.6)))      # torn rags below
    veil = calc('MULTIPLY', ramp(noise(9, 6, .6, (5, 5, 5), .4), .35, .75), calc('MULTIPLY', ramp(z, TOP_ + .6, TOP_ + 1.4), .10))        # a thin high sheet, so that a gap is never plain sky
    d = calc('ADD', calc('ADD', calc('MULTIPLY', d1, 3.2), calc('MULTIPLY', d2, 1.4)), veil)
    v = node('VolumeScatter', {'Color': (.97, .97, .98, 1), 'Density': d, 'Anisotropy': .25}); L(v.outputs[0], node('OutputMaterial').inputs['Volume'])
    box('deck', (2 * REACH, REACH + 30, 9), (25, REACH / 2, 7.2), m, 0, scale=None)
    ground = bpy.data.materials.new('city'); ground.use_nodes = True; g = ground.node_tree.nodes; e = g.new('ShaderNodeEmission'); e.inputs[0].default_value = (1, .52, .30, 1); e.inputs[1].default_value = .050; ground.node_tree.links.new(e.outputs[0], g['Material Output'].inputs[0])
    box('city', (400, 400, .1), (0, 100, -.4), ground, 0, scale=None)

    w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; N = w.node_tree.nodes; l = w.node_tree.links.new; c = N.new('ShaderNodeTexCoord'); s = N.new('ShaderNodeSeparateXYZ'); r = N.new('ShaderNodeValToRGB'); l(c.outputs['Generated'], s.inputs[0]); l(s.outputs[2], r.inputs[0]); l(r.outputs[0], N['Background'].inputs[0]); E = r.color_ramp.elements
    E[0].position, E[0].color = 0, (.62, .46, .36, 1); E[1].position, E[1].color = .8, (.10, .16, .30, 1)
    for p, col in ((.10, (.48, .43, .42, 1)), (.28, (.26, .31, .42, 1))): E.new(p).color = col
    N['Background'].inputs[1].default_value = .42

    sun = light('last_light', 'SUN', (0, 0, 50), .55, math.radians(20), (.80, .88, 1.0), None); sun.rotation_euler = Vector((-.55, -.75, -.42)).to_track_quat('-Z', 'Y').to_euler()      # it stands behind the cloud, low and right
    H_ = round(WIDE * (B[1] - B[0]) / (A[1] - A[0])); c = bpy.data.cameras.new('cam'); o = link(bpy.data.objects.new('cam', c)); o.location = (0, 0, 0); o.rotation_euler = (math.pi / 2, 0, 0); scene.camera = o; c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36; c.lens = 36 / (A[1] - A[0]); c.shift_x = (A[0] + A[1]) / 2 / (A[1] - A[0]); c.shift_y = (B[0] + B[1]) / 2 / (A[1] - A[0]); c.clip_end = 1000
    gpu('street sky'); k = scene.cycles; k.samples = SPP; k.use_adaptive_sampling = True; k.adaptive_threshold = .02; k.volume_bounces = 6; k.max_bounces = 8; k.sample_clamp_indirect = 0
    for a_, v_ in (('volume_biased', True), ('volume_step_rate', .35), ('volume_max_steps', 1024)):
        if hasattr(k, a_): setattr(k, a_, v_)
    scene.view_settings.view_transform = 'Standard'; scene.render.resolution_x, scene.render.resolution_y = WIDE, H_; i = scene.render.image_settings; i.file_format = 'OPEN_EXR'; i.color_depth = '16'; i.color_mode = 'RGB'; scene.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)

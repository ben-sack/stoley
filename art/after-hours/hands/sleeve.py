"""A dark sleeve for a posed forearm: a cloth tube a little too long for the arm, settled over it so that it creases by itself."""
import bpy, numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import ASSETS

def fabric():
    m = bpy.data.materials.new('sleeve_fabric'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.016, .015, .016, 1); b.inputs['Roughness'].default_value = .88; b.inputs['Sheen Weight'].default_value = .12; b.inputs['Sheen Roughness'].default_value = .4
    uv = nt.nodes.new('ShaderNodeUVMap'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (22, 22, 1)        # one tile is 4.5 cm
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(ASSETS + '/gen/cloth_nor.png', check_existing=True); t.image.colorspace_settings.name = 'Non-Color'
    n = nt.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value = .7
    nt.links.new(uv.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], n.inputs['Color']); nt.links.new(n.outputs[0], b.inputs['Normal']); return m

def settle(name, verts, faces, wrist, elbow, past=.016, beyond=.22, frames=50, around=176, along=150, slack=1.28, cuff=.045, ribs=44, rib=.00055):
    """verts, faces: the posed hand and forearm. past: how far the cuff reaches beyond the wrist joint. beyond: length after the elbow."""
    sc = bpy.context.scene; wrist, elbow = np.array(wrist), np.array(elbow); ax = elbow - wrist; L = np.linalg.norm(ax); ax /= L
    me = bpy.data.meshes.new(name + '_body'); me.from_pydata(verts.tolist(), [], faces); body = bpy.data.objects.new(name + '_body', me); sc.collection.objects.link(body)
    body.modifiers.new('c', 'COLLISION'); body.collision.thickness_outer = .0015; body.collision.cloth_friction = 12
    q = verts - wrist; t = q @ ax; off = q - np.outer(t, ax)
    e1 = np.cross(ax, (0, 0, 1)); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
    T = np.linspace(-past, L + beyond, along); C, RR = [], []                       # centre and half widths of the arm along the axis
    for x in T:
        s = np.abs(t - np.clip(x, .004, L * .93)) < .014; o = off[s]; a, b = o @ e1, o @ e2
        C.append(((a.max() + a.min()) / 2, (b.max() + b.min()) / 2)); RR.append((np.ptp(a) / 2, np.ptp(b) / 2))
    k = np.ones(9) / 9; sm = lambda z: np.stack([np.convolve(np.pad(z[:, i], 4, 'edge'), k, 'valid') for i in (0, 1)], 1); C, RR = sm(np.array(C)), sm(np.array(RR))
    band = np.clip((T + past) / cuff, 0, 9)                                          # a snug ribbed cuff, loose cloth after it
    RR = RR + (.0032 + .0135 * (np.clip(band - .95, 0, 1) ** .6))[:, None]
    a = np.linspace(0, 2 * np.pi, around, endpoint=False); P = []
    for x, c, r, k in zip(T, C, RR, band):
        d = rib * np.cos(a * ribs) * (k < 1); P.append(wrist + ax * x + np.outer(c[0] + (r[0] + d) * np.cos(a), e1) + np.outer(c[1] + (r[1] + d) * np.sin(a), e2))
    P = np.concatenate(P); F = [(i * around + j, i * around + (j + 1) % around, (i + 1) * around + (j + 1) % around, (i + 1) * around + j) for i in range(along - 1) for j in range(around)]
    me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], F); u = me.uv_layers.new(name='UVMap').data
    for p in me.polygons:
        i, j = divmod(p.index, around)
        for li, (x, y) in zip(p.loop_indices, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))): u[li].uv = (y / around * .26, T[x])
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.shade_smooth(); me.materials.append(fabric())
    o.shape_key_add(name='Basis'); rest = o.shape_key_add(name='cut')                   # the cut of the cloth is longer than the arm
    stretch = P + np.outer(np.clip(np.repeat(T, around) + past - cuff, 0, None) * (slack - 1), ax); rest.data.foreach_set('co', stretch.ravel().astype('f')); rest.value = 0
    pin = o.vertex_groups.new(name='pin'); held = int((band < 1).sum()); pin.add(list(range(around * held)) + list(range(around * (along - 3), around * along)), 1, 'REPLACE')
    c = o.modifiers.new('cloth', 'CLOTH'); s = c.settings; s.quality = 6; s.mass = .18; s.tension_stiffness = s.compression_stiffness = 12; s.shear_stiffness = 4; s.bending_stiffness = .12; s.air_damping = 2
    s.vertex_group_mass = 'pin'; s.rest_shape_key = rest; c.collision_settings.distance_min = .0012; c.collision_settings.use_self_collision = True; c.collision_settings.self_distance_min = .0012; c.point_cache.frame_end = frames
    for fr in range(1, frames + 1): sc.frame_set(fr)
    out = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); out.name = name
    bpy.data.objects.remove(o); bpy.data.objects.remove(body); sc.frame_set(1)
    return out, T                                                                    # vertices run around first, then along; T is the distance past the wrist

def build(name, *a, **k):
    out, _ = settle(name, *a, **k); sc = bpy.context.scene
    r = bpy.data.objects.new(name, out); sc.collection.objects.link(r); out.shade_smooth()
    m = r.modifiers.new('thick', 'SOLIDIFY'); m.thickness = .0016; m.offset = 1; m.use_rim = True
    m = r.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = 1; return r

"""Loudspeakers, grilles off, on low stands."""
from ..kit import *
from ..materials import *

GROUP = 'props'

def speaker(name, x, y, rz):
    r = empty(name, (x, y, 0), rz); W, D, H_, z0, t = .40, .33, .74, .20, .022
    for sx in (-1, 1): box('spk_side', (t, D, H_), (sx * (W / 2 - t / 2), 0, z0 + H_ / 2), WALNUT, .003, parent=r, grain='z')
    for z in (z0 + t / 2, z0 + H_ - t / 2): box('spk_cap', (W - 2 * t + .001, D, t), (0, 0, z), WALNUT, .002, parent=r)
    box('spk_back', (W - .03, .02, H_ - .03), (0, D / 2 - .02, z0 + H_ / 2), BLACK, 0, parent=r, scale=None)
    fy = -D / 2 + .022
    box('spk_baffle', (W - 2 * t, .018, H_ - 2 * t), (0, fy + .009, z0 + H_ / 2), BLACK, 0, parent=r, scale=None)
    F = (math.pi / 2, 0, 0)
    def driver(cx, cz, R, dust, m=CONE):
        lathe('spk_frame', [(R * 1.13, 0), (R * 1.13, .004), (R * 1.10, .0055), (R * .99, .0055), (R * .97, .001)], (cx, fy, z0 + cz), STEEL_D, 64, parent=r, rot=F)
        lathe('spk_surround', [(R * .985, .001), (R * .96, .006), (R * .92, .0085), (R * .88, .006), (R * .855, 0)], (cx, fy, z0 + cz), RUBBER, 64, parent=r, rot=F)
        lathe('spk_cone', [(R * .86, .001), (R * .62, -.006), (R * dust, -.0165)], (cx, fy, z0 + cz), m, 64, parent=r, rot=F)
        lathe('spk_dust', [(R * dust * 1.02, -.0165), (R * dust * .8, -.009), (R * dust * .4, -.005), (0, -.004)], (cx, fy, z0 + cz), m, 40, parent=r, rot=F)
        for k in range(8):
            a = math.pi / 8 + k * math.pi / 4
            lathe('spk_bolt', [(0, .0075), (.0035, .007), (.004, .004)], (cx + R * 1.06 * math.cos(a), fy, z0 + cz + R * 1.06 * math.sin(a)), CHROME, 10, parent=r, rot=F)
    # cones recess into the baffle, so cut the baffle visually with a dark backing ring behind each driver
    bpy.data.objects.remove(bpy.data.objects['spk_baffle' if name == 'speaker_l' else [o.name for o in r.children if o.name.startswith('spk_baffle')][0]])
    drivers = [(0, .205, .142, .30), (.0, .455, .058, .34), (-.105, .60, .030, .45)]
    bm = bmesh.new(); w, h = W / 2 - t, H_ / 2 - t; N = 56
    outer = [bm.verts.new((sx * w, 0, H_ / 2 + sz * h)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    edges = [bm.edges.new((outer[i], outer[(i + 1) % 4])) for i in range(4)]
    for cx, cz, R, _ in drivers:
        ring = [bm.verts.new((cx + R * math.cos(2 * math.pi * i / N), 0, cz + R * math.sin(2 * math.pi * i / N))) for i in range(N)]
        edges += [bm.edges.new((ring[i], ring[(i + 1) % N])) for i in range(N)]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    for f in bm.faces:
        f.normal_update()
        if f.normal.y > 0: f.normal_flip()
    finish(bm, 'spk_baffle_cut', mat('baffle', color=(.020, .018, .016), rough=.6), (0, fy, z0), r, None, 'z').data.uv_layers.new(name='UVMap')
    for d in drivers: driver(*d)
    # horn / attenuator plate
    box('spk_plate', (.098, .004, .060), (.080, fy - .001, z0 + .60), FACE, .0015, parent=r, scale=None)
    for x_ in (.058, .102): lathe('spk_knob', [(0, 0), (.012, 0), (.011, .012), (0, .013)], (x_, fy - .003, z0 + .60), BLACK, 28, parent=r, rot=F)
    for sx in (-1, 1): box('stand_side', (.03, D - .04, .03), (sx * .15, 0, z0 - .016), STEEL_D, .003, parent=r, scale=None)
    for sx in (-1, 1):
        for sy in (-1, 1): box('stand_leg', (.022, .022, z0 - .03), (sx * .15, sy * .12, (z0 - .03) / 2), STEEL_D, .002, parent=r, scale=None)

def build():
    with stream(2021): speaker('speaker_l', -1.70, 1.70, math.radians(9))
    with stream(2037): speaker('speaker_r', .72, 1.70, math.radians(-9))

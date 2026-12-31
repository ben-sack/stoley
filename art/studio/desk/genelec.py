"""Genelec 8040B, dark grey: 237 x 223 mm, 365 mm high on its Iso-Pod, drawn from the maker's measurements and pictures (looked at, nothing copied from a file).

  from studio.desk.genelec import genelec;  genelec(M)       M: where it stands, front to -Y, origin on the surface under its middle

A cast body in two halves with one seam, its front one piece with the waveguide of the tweeter; hexagonal mesh in front of the woofer; a small green light; a rubber foot."""
from .parts import *

W, H, D, LIFT = .237, .350, .223, .015                                  # body, and how high its lowest point stands over the table
WZ, TZ, WR = H - .2255, H - .078, .0905                                  # woofer and tweeter above the body's lowest point; radius of the mesh

def side(z): t = (z - .172) / np.where(z > .172, H - .172, .172); return W / 2 - np.where(t > 0, .0140 * np.abs(t) ** 2.3, .0165 * np.abs(t) ** 2.5)       # half the width at height z
def outline(inset, n):
    """Closed loop of the body, seen from the front, n points by angle round the woofer's middle; inset makes it smaller by that much all round."""
    a = 2 * math.pi * (np.arange(n) + .5) / n; dx, dz = np.cos(a), np.sin(a); lo, hi = np.zeros(n), np.full(n, .5); r = max(.0165 - inset * .55, .004)
    def f(t):
        x, z = np.abs(dx * t), WZ + dz * t; u = x - side(z) + inset + r; v = np.where(dz > 0, z - (H - .0165 * (x / .104) ** 2), -z + .0085 * (x / .100) ** 2) + inset + r
        return np.hypot(np.maximum(u, 0), np.maximum(v, 0)) + np.minimum(np.maximum(u, v), 0) - r
    for _ in range(40): mid = (lo + hi) / 2; q = f(mid) > 0; hi = np.where(q, mid, hi); lo = np.where(q, lo, mid)
    return np.stack([dx * lo, WZ + dz * lo], 1)
def dish(x, z):
    """How deep the front lies at x, z: the waveguide, steep at the tweeter and running out level."""
    dz = z - TZ; r = np.hypot(x, dz) + 1e-9; h = np.where(dz > 0, .0625, .0565); out = 1 / np.hypot(x / r / .092, dz / r / h); q = np.clip((r - .0236) / (out - .0236), 0, 1); return .0205 * (1 - q) ** 2.0 * (1 + .55 * q)

def paint_(): 
    def make():
        q = Look('gn_paint', metal=.25, spec=.5); base = q.mix(q.ramp(q.noise(5200., 0.), .60, .74), (.064, .067, .071, 1), (.150, .155, .162, 1)); q.used(base, .43, .13, .05); return q.grain(2100., .16, .00012).m
    return once('gn_paint', make)
def mesh_():
    """Perforated steel sheet: six-sided holes 1.55 mm across, 1.9 mm apart. The holes let light and eye through."""
    def make():
        q = Look('gn_mesh', (.020, .020, .021), .42, .6, two_sided=True); s = q.n('SeparateXYZ', {0: q.co()}); p = .0019; x = q.math('DIVIDE', s.outputs[0], p); y = q.math('DIVIDE', s.outputs[1], p * math.sqrt(3))
        def cell(ox, oy):                                                 # distance to the middle of the nearest cell, measured as a hexagon
            a = q.math('ABSOLUTE', q.math('SUBTRACT', q.math('FRACT', q.math('ADD', x, ox)), .5)); b = q.math('MULTIPLY', q.math('ABSOLUTE', q.math('SUBTRACT', q.math('FRACT', q.math('ADD', y, oy)), .5)), math.sqrt(3)); return q.math('MAXIMUM', a, q.math('ADD', q.math('MULTIPLY', a, .5), q.math('MULTIPLY', b, math.sqrt(3) / 2)))
        d = q.math('MINIMUM', cell(100., 100.), cell(100.5, 100.5)); q.set('Alpha', q.math('GREATER_THAN', d, .5 * 1.48 / 1.9)); q.set('Normal', q.n('Bump', {'Strength': .8, 'Distance': .0003, 'Height': q.ramp(d, .40, .50)}).outputs[0]); return q.m
    return once('gn_mesh', make)

def genelec(M, on=True, N=288):
    before = set(bpy.data.objects); F = lambda x, z, y=0.: Matrix.Translation((x, y - D / 2, z + LIFT)) @ UP; P = paint_(); black = plain('gn_black', (.012, .012, .0125), .55)
    # front: from the edge of the mesh to the roll of the edge, with the waveguide pressed in
    a = 2 * math.pi * (np.arange(N) + .5) / N; ring = np.stack([WR * np.cos(a), WZ + WR * np.sin(a)], 1); flat = outline(.0185, N); L = []
    for y, r in ((.0050, WR - .0022), (.0010, WR - .0010), (.0002, WR - .0003)): L.append([(r * math.cos(t), y - D / 2, WZ + r * math.sin(t) + LIFT) for t in a])
    for t in np.linspace(0, 1, 40): q = ring * (1 - t) + flat * t; y = dish(q[:, 0], q[:, 1]); L.append([(x, v - D / 2, z + LIFT) for (x, z), v in zip(q, y)])
    def loop(inset, y): L.append([(x, y - D / 2, z + LIFT) for x, z in outline(inset, N)])
    for k in range(1, 13): t = math.pi / 2 * k / 12; loop(.0185 * (1 - math.sin(t)), .0245 * (1 - math.cos(t)))
    for y, i in ((.045, -.0004), (.070, -.0006), (.0964, -.0004)): loop(i, y)
    o = skin('gn_front', L, P, sharp=50)
    o.data.flip_normals(); L = []; loop(.0012, .0955); loop(.0012, .0985); skin('gn_seam', L, black).data.flip_normals(); L = []
    for y, i in [(.0977, -.0002)] + [(.0982 + .1000 * t, .0115 * t ** 1.9) for t in np.linspace(.08, 1, 14)]: loop(i, y)
    y1, i1 = .1982, .0115
    for k in range(1, 10): t = math.pi / 2 * k / 9; loop(i1 + .019 * (1 - math.cos(t)), y1 + (D - y1) * math.sin(t))
    b = skin('gn_back', L, P, cap=(False, True), sharp=50); b.data.flip_normals()
    # tweeter: a turned ring at the throat, the dome behind its own small mesh
    y = .0205; turned('gn_throat', [(.0247, -.0030), (.0247, .0007), (.0240, .0012), (.0230, .0011), (.0216, .0004), (.0206, -.0018), (.0190, -.0050), (.0172, -.0062), (.0150, -.0064)], P, F(0, TZ, y), 96)
    turned('gn_well', [(.0172, -.0062), (0, -.0062)], black, F(0, TZ, y), 48); turned('gn_dome', [(.0110, -.0058), (.0106, -.0040), (.0085, -.0012), (.0050, .0006), (0, .0012)], plain('gn_dome', (.30, .30, .31), .28, 1.), F(0, TZ, y), 48)
    turned('gn_dome_mesh', [(.0162, -.0060), (.0160, -.0026)] + [(.0160 * math.cos(t), -.0026 + .0098 * math.sin(t)) for t in np.linspace(.08, math.pi / 2, 12)][:-1] + [(0, .0072)], mesh_(), F(0, TZ, y), 64)
    # woofer behind the mesh
    cone = once('gn_cone', lambda: Look('gn_cone').used((.085, .085, .088), .46, .05).grain(700., .25).m); f = F(0, WZ)
    turned('gn_basket', [(.0900, -.0045), (.0835, -.0060), (.0820, -.0085)], black, f, 96); turned('gn_surround', [(.0835, -.0085)] + [(.0765 + .0068 * math.cos(t), -.0085 + .0062 * math.sin(t)) for t in np.linspace(.1, math.pi - .1, 9)] + [(.0690, -.0090)], once('gn_surround', lambda: Look('gn_surround', spec=.6).used((.034, .034, .035), .34, .12).m), f, 96)
    turned('gn_cone', [(.0697, -.0090), (.0560, -.0165), (.0400, -.0265), (.0268, -.0360)], cone, f, 96); turned('gn_cap', [(.0275, -.0362), (.0230, -.0300), (.0150, -.0255), (.0070, -.0235), (0, -.0230)], cone, f, 64)
    turned('gn_mesh', [(.0896, -.0040), (.0894, -.0016), (.0885, -.0004), (.0865, .0004), (.0780, .0014), (.0600, .0026), (.0350, .0037), (0, .0043)], mesh_(), f, 128, sharp=60)
    # name in raised letters, light
    words('gn_name', 'GENELEC', .0086, plain('gn_letters', (.52, .52, .53), .32, 1.), F(0, H - .3305, .0002), 'text', depth=.0009, track=.96, sx=1.0)
    turned('gn_led_ring', [(.0036, .0001), (.0034, .0006), (.0027, .0005), (.0024, -.0006)], black, F(.0772, H - .3085), 24); turned('gn_led', [(.0025, -.0006), (.0021, .0005), (.0010, .0010), (0, .0011)], lit('gn_led_on', (.01, .62, .06), 2.2) if on else plain('gn_led_off', (.02, .09, .03), .25), F(.0772, H - .3085), 20)
    # back: flared port, sunk panel with its sockets and heads of screws. Seen only from the side
    B = lambda x, z: Matrix.Translation((x, D / 2, z + LIFT)) @ Matrix.Rotation(math.pi, 4, 'Z') @ UP
    tool = lathe('tool', [(0, -.05), (.0445, -.05), (.0445, .05), (0, .05)], (0, 0, 0), black, 64); tool.matrix_world = B(0, .262); bpy.context.view_layer.update(); k = b.modifiers.new('port', 'BOOLEAN'); k.object = tool; k.solver = 'EXACT'; bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(b.evaluated_get(bpy.context.evaluated_depsgraph_get())); b.modifiers.clear(); b.data = me; me.materials.clear(); me.materials.append(P); me.polygons.foreach_set('material_index', [0] * len(me.polygons)); bpy.data.objects.remove(tool)
    turned('gn_port', [(.0460, -.0002), (.0430, .0012), (.0380, .0002), (.0320, -.0080), (.0295, -.0250), (.0290, -.0600), (0, -.0600)], black, B(0, .262), 64)
    slab('gn_panel', .128, .150, .0024, plain('gn_panel', (.020, .020, .021), .5), B(0, .108), .008, .0008); [turned('gn_screw', [(.0032, 0), (.0032, .0010), (.0022, .0018), (0, .0018)], dark_screw(), B(x, z) @ Matrix.Translation((0, 0, .0024)), 16) for x in (-.058, .058) for z in (.040, .176)]
    turned('gn_xlr', [(.0125, 0), (.0125, .0020), (.0108, .0024), (.0100, -.0080), (0, -.0080)], steel(), B(-.034, .052) @ Matrix.Translation((0, 0, .0024)), 32); slab('gn_iec', .030, .024, .0035, black, B(.030, .052) @ Matrix.Translation((0, 0, .0024)), .004, .001)
    # Iso-Pod: one piece of rubber, two bars with a round foot at each end, joined by a cradle that follows the belly
    R = rubber()
    for s in (-1, 1):
        n = 40; X = np.linspace(-.079, .079, n); loops = []
        for x in X:
            u = min(1., (.079 - abs(x)) / .012); e = math.sqrt(max(0, 1 - (1 - u) ** 2)); foot = min(1., max(0., (abs(x) - .036) / .016)); foot = foot * foot * (3 - 2 * foot); lo = .0125 * (1 - foot); hi = .0195 + .0075 * foot; mid = (lo + hi) / 2 if foot < .5 else .0135; hh = max((hi - lo) / 2 * max(e, .05), .0003); dd = (.0105 + .0060 * foot) * max(e, .05)
            loops.append([(x, s * .066 + dd * math.copysign(abs(math.cos(t)) ** .75, math.cos(t)), mid + hh * math.copysign(abs(math.sin(t)) ** .62, math.sin(t))) for t in (2 * math.pi * i / 28 for i in range(28))])
        skin('gn_pod', loops, R, cap=(True, True), sharp=60).data.flip_normals()
    boxes('gn_cradle', [((.050, .125, .0050), (0, 0, .0140)), ((.012, .125, .0050), (-.036, 0, .0165)), ((.012, .125, .0050), (.036, 0, .0165))], R, .0015, 2)
    bpy.context.view_layer.update(); obs = [o for o in bpy.data.objects if o not in before]
    for o in obs:
        if o.data.polygons and o.name.startswith(('gn_pod',)): bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
        o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update(); return obs

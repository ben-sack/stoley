"""Sennheiser HD 25, put down flat: drawn from the maker's measurements and by looking at their pictures, nothing taken from a file.

Drawn as it is worn (x from ear to ear, y front to back, z up, 0 at the middle of the cups) and then laid on its cups' rims and the tip of one band: the band
runs towards +y, one half of it lies on the table, the other stands open above. Origin: on the table between the cups."""
from .parts import *

R = .0375                                                                # radius of a cup's housing
PIV = (.0850, .0680)                                                     # the joint between arm and band: out to the side, up
OPEN = math.radians(14)                                                  # how far each half of the band is opened

def fold(n, seed, lo=5, hi=26):
    """Small folds of thin leatherette round a ring: a repeating noise, -1 to 1."""
    r = np.random.default_rng(seed); t = np.linspace(0, 2 * math.pi, n, endpoint=False); a = sum(r.normal() / k ** .35 * np.cos(k * t + r.uniform(0, 6.3)) for k in range(lo, hi)); return a / np.abs(a).max()

def hd25(M=Matrix(), lead=None):
    """lead: points on the table, in the frame of M, where the lead goes after it leaves the left cup."""
    before = set(bpy.data.objects); shell = moulded('hd_shell', (.0175, .0175, .0180), .46, .34, .14); dull = moulded('hd_dull', (.0125, .0125, .0130), .56, .25, .10); hide = once('hd_hide', lambda: Look('hd_hide', spec=.55).used((.0135, .0132, .0130), .36, .10, .12).grain(420., .22, .0004, detail=4.).m)
    foam = once('hd_foam', lambda: Look('hd_foam').used((.070, .070, .072), .95, .05).grain(1500., .8, .0006).m); white = plain('hd_white', (.66, .66, .65), .45); red = plain('hd_red', (.52, .022, .018), .42); wire = once('hd_wire', lambda: Look('hd_wire', spec=.5).used((.014, .014, .0145), .42, .08).m); gold = plain('hd_gold', (.72, .48, .19), .22, 1.)
    side = lambda s: Matrix(((0, 0, s, 0), (s, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))                                                       # a drawing in x, y with its z outwards; x to the front or back, y up
    for s in (-1, 1):
        C = Matrix.Translation((s * .0480, 0, 0)) @ Matrix.Rotation(s * math.radians(7), 4, 'Y') @ side(s)
        h = turned('hd_cup', [(0, 0), (.0366, 0), (.0375, .0008), (.0375, .0050), (.0368, .0058), (.0366, .0068), (.0372, .0080), (.0366, .0120), (.0350, .0154), (.0325, .0176), (.0280, .0192), (.0180, .0206), (0, .0214)], shell, C, 120)
        wedge = prism('t', [(-.0165, .0300), (-.0060, -.0010), (.0060, -.0010), (.0165, .0300), (.0165, .06), (-.0165, .06)], .0168, .0400, dull, 0, 1, M=C); bpy.context.view_layer.update(); cut(h, [wedge]); slab('hd_well', .0330, .0300, .0004, dull, C @ Matrix.Translation((0, .0160, .0166)), .004, .0001)
        turned('hd_ring', [(.0378, -.0030), (.0384, -.0022), (.0384, .0000), (.0376, .0006)], dull, C, 96)
        # cushion: a stuffed ring in thin leatherette, its folds deepest at the inner edge
        n = 220; f1, f2 = fold(n, 3 + s), fold(n, 9 + s, 9, 40); L = []
        for t in np.linspace(-.35 * math.pi, 1.30 * math.pi, 22):
            k = max(0., math.sin(t)) ; inner = max(0., -math.cos(t)); L.append([((lambda q: (q * math.cos(a), q * math.sin(a), -.0045 - .0088 * abs(math.sin(t)) ** .85 * math.copysign(1, math.sin(t)) - .0009 * k * f1[i] - .0005 * k * f2[i]))(.0258 + (.0112 + .0006 * f2[i] * k) * math.copysign(abs(math.cos(t)) ** .8, math.cos(t)) - .0007 * inner * f1[i])) for i, a in enumerate(2 * math.pi * np.arange(n) / n)])
        o = skin('hd_cushion', L, hide, None, sharp=None); o.data.flip_normals(); o.matrix_world = C; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); hide.use_backface_culling = False
        turned('hd_foam', [(.0165, -.0062), (.0100, -.0068), (0, -.0070)], foam, C, 48).data.flip_normals(); foam.use_backface_culling = False
        # arm: one flat bar from below the cup to the joint, with a kink where it leaves the cup
        P = [(.0688, -.0440), (.0700, -.0300), (.0722, .0000), (.0745, .0290), (.0758, .0340), (.0826, .0530), (.0845, .0600), (.0850, .0690)]; L = []
        for i, (x, z) in enumerate(P):
            a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]; d = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized(); nrm = Vector((d.z, 0, -d.x)); w = .0063 if z < .05 else .0068
            L.append([tuple(Vector((s * (x + nrm.x * h_), y, z + nrm.z * h_))) for y, h_ in ((w, -.0016), (w, .0010), (w - .0010, .0020), (-w + .0010, .0020), (-w, .0010), (-w, -.0016))])
        o = skin('hd_arm', L, dull, None, (True, True), 25); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); b_ = o.modifiers.new('b', 'BEVEL'); b_.width = .0005; b_.segments = 2
        T = Matrix.Translation((s * .0722, 0, 0)) @ Matrix.Rotation(s * math.radians(4), 4, 'Y') @ side(s)      # the slider with the maker's sign
        slab('hd_slider', .0168, .0162, .0046, shell, T @ Matrix.Translation((0, 0, -.0006)), .0010, .0006, 3); slab('hd_frame', .0118, .0104, .0003, white, T @ Matrix.Translation((0, 0, .0040)), .0004, .0001); slab('hd_field', .0108, .0094, .0004, dull, T @ Matrix.Translation((0, 0, .0040)), .0002, .0001)
        for q in (-1, 1): prism('hd_sign', [(q * x, q * y) for x, y in ((-.0046, .0039), (-.0046, -.0039), (-.0030, -.0039), (-.0004, .0022), (.0010, .0030), (.0030, .0039))], .0044, .00452, white, 0, 1, M=T)
        J = Matrix.Translation((s * PIV[0], 0, PIV[1])) @ side(s); turned('hd_joint', [(.0140, -.0040), (.0142, .0010), (.0136, .0016), (.0132, .0016), (.0128, .0028), (.0120, .0028), (.0116, .0038), (.0108, .0038), (.0104, .0047), (.0096, .0047), (.0092, .0055), (.0080, .0058), (0, .0062)], shell, J, 72); turned('hd_joint_in', [(.0125, .0040), (.0110, .0062), (0, .0062)], dull, Matrix.Translation((s * PIV[0], 0, PIV[1])) @ side(-s), 48)
        plug = red if s > 0 else plain('hd_plug', (.016, .016, .0165), .4); top = Vector((s * .0420, .0020, .0372)); e = Vector((-s * .10, 0, 1)).normalized(); turned('hd_plug', [(.0022, 0), (.0022, .0060)] + [(.0015 + .0005 * (i % 2), .0062 + .0009 * i) for i in range(8)] + [(.0011, .0142)], plug, Matrix.Translation(top) @ e.to_track_quat('Z', 'Y').to_matrix().to_4x4(), 20)
        cable('hd_wire', [tuple(top + e * .013), tuple(top + e * .024), (s * .050, .006, .072), (s * .064, .010, .080), (s * .074, .008, .072), (s * .0820, .008, .074), (s * .0835, .0100, .088)], .00105, wire, 12)
    # two halves of the band, each a thin springy strip with its own pad
    for h in (-1, 1):
        e = Vector((0, h * math.sin(OPEN), math.cos(OPEN))); n = Vector((0, math.cos(OPEN), -h * math.sin(OPEN))); o0 = Vector((0, h * .0062, PIV[1] + .004)); a, b = PIV[0] - .0002, .0790
        at_ = lambda t, d=0.: Vector((a * math.copysign(abs(math.cos(t)) ** .92, math.cos(t)), 0, 0)) + o0 + e * (b * math.sin(t) ** .96 if math.sin(t) > 0 else 0) + (Vector((math.cos(t) / a, 0, 0)) + e * (math.sin(t) / b)).normalized() * d
        L = []
        for t in np.linspace(0, math.pi, 97): w = .0064; L.append([tuple(at_(t, d) + n * y) for y, d in ((-w, -.0008), (-w, .0006), (-w + .0010, .0012), (w - .0010, .0012), (w, .0006), (w, -.0008))])
        o = skin('hd_band', L, dull, None, (True, True), 30); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
        for s in (0, 1): c = [tuple(at_(t if not s else math.pi - t, d) + n * y) for t in (.02, .21) for y, d in ((-.0070, -.0014), (-.0070, .0016), (.0070, .0016), (.0070, -.0014))]; o = new('hd_sleeve', c, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], shell, None, 30); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); q = o.modifiers.new('b', 'BEVEL'); q.width = .0008; q.segments = 2
        k = 150; f1, f2 = fold(k, 21 + h, 8, 40), fold(k, 27 + h, 14, 60); L = []; m = 26
        for i, t in enumerate(np.linspace(math.radians(47), math.radians(133), k)):
            u = 2 * i / (k - 1) - 1; end = max(.06, (1 - max(0, (abs(u) - .90) / .10) ** 2) ** .5) if abs(u) < 1 else .06; L.append([tuple(at_(t, -.0046 - (.0046 * end + .0005 * f1[i] * end * max(0, -math.sin(q))) * math.sin(q) * -1 if False else -.0044 + (.0044 * end + (.0007 * f1[i] + .0004 * f2[i]) * end * max(0, -math.sin(q))) * math.sin(q)) + n * ((.0070 * end + .0003 * f2[i]) * math.copysign(abs(math.cos(q)) ** .7, math.cos(q)))) for q in (2 * math.pi * j / m for j in range(m))])
        o = skin('hd_pad', L, hide, None, (True, True), None); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    # the lead: out of the foot of the left arm
    lay = Matrix.Translation((0, 0, R + .0009)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))) @ Matrix.Rotation(-math.radians(1.2), 4, 'X')
    slab('hd_clip', .0098, .0050, .0120, dull, Matrix.Translation((-.0692, 0, -.0410)) @ Matrix.Rotation(math.pi, 4, 'X'), .0015, .0008); moved(before, lay)
    if lead:
        p = lay @ Vector((-.0686, 0, -.0520)); d = (lay.to_3x3() @ Vector((0, 0, -1))); pts = [p, p + d * .012, p + d * .030 + Vector((0, 0, -.014))] + [Vector(q) for q in lead]; cable('hd_lead', [tuple(q) for q in pts], .00155, wire, 14)
        e = (Vector(lead[-1]) - Vector(lead[-2])).normalized(); J = Matrix.Translation(Vector(lead[-1]) + Vector((0, 0, .0030))) @ e.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        turned('hd_jack', [(.0017, -.004)] + [(.0021 + .0006 * (i % 2), -.002 + .0016 * i) for i in range(9)] + [(.0040, .0130), (.0046, .0150), (.0046, .0280), (.0040, .0290)], dull, J, 32)
        turned('hd_jack', [(.0040, .0290), (.0047, .0296)] + [(.0047 - .0002 * (i % 2), .0300 + .0006 * i) for i in range(12)] + [(.0044, .0376), (.0031, .0380), (.0031, .0520), (.0027, .0524), (.0031, .0528), (.0031, .0590), (.0024, .0600), (.0021, .0616), (.0029, .0640), (.0022, .0668), (0, .0680)], gold, J, 40)
    return moved(before, M)

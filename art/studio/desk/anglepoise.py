"""The desk lamp as an Anglepoise, after the 1227 and the Type 75: two square bars below, two above, three springs that carry them, the shade with its open collar.
Foot, elbow, head and light stand exactly where the approved lamp has them, so the light on the desk is the same. Origin: on the desk at the clamp."""
from .parts import *
from ..common import light

A, B, H = Vector((0, 0, .030)), Vector((-.05, -.02, .455)), Vector((.33, -.29, .640))

def anglepoise(M=Matrix(), on=True):
    before = set(bpy.data.objects); paint = once('ap_paint', lambda: Look('ap_paint', spec=.5).used((.016, .017, .018), .30, .12, .10).grain(1100., .10, .0001).m); chrome = once('ap_chrome', lambda: Look('ap_chrome', metal=1.).used((.60, .59, .57), .16, .05, .10).m); black = rubber()
    f = Vector((H.x - B.x, H.y - B.y, 0)).normalized(); n = Vector((-f.y, f.x, 0)); basis = lambda o, z: Matrix.Translation(o) @ Matrix((n.cross(z).normalized(), n, z)).transposed().to_4x4()       # x in the lamp's plane, y across it, z along the bar
    def bar(p, q, w=.0068, r=.0010): z = (q - p); l = z.length; z = z.normalized(); x = n.cross(z).normalized(); y = z.cross(x); m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = p; return slab('ap_bar', w, w, l, paint, m, r, .0004)
    def plate(name, pts, side, th=.0022, m=paint):
        """A pressed plate on one side of the bars, through the given points."""
        c = sum(pts, Vector()) / len(pts); ax = [((p - c).dot(f), (p - c).z) for p in pts]; a = []; r = .0100
        for i in range(60): t = 2 * math.pi * i / 60; d = (math.cos(t), math.sin(t)); s = max(x * d[0] + y * d[1] for x, y in ax); a.append(max(((x + r * d[0], y + r * d[1]) for x, y in ax), key=lambda p: p[0] * d[0] + p[1] * d[1]))
        W = Matrix((f, Vector((0, 0, 1)), n * (1 if side > 0 else -1))).transposed().to_4x4(); W = Matrix.Translation(c + n * side * .0042) @ W; L = [[(x * (1 if side > 0 else 1), y, z) for x, y in a] for z in (0, th)]; o = skin(name, L if side < 0 else L, m, None, (True, True)); o.matrix_world = W; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
        for p in pts: P = Matrix.Translation(p + n * side * (.0042 + th)) @ (n * side).to_track_quat('Z', 'Y').to_matrix().to_4x4(); turned('ap_nut', [(.0050, 0), (.0050, .0030), (.0044, .0036), (.0022, .0036), (.0022, .0054), (0, .0056)], chrome, P, 6, sharp=20)
    # the bushing screwed into the desk's top
    turned('ap_socket', [(.0290, 0), (.0290, .0028), (.0275, .0040), (.0180, .0052), (.0165, .0066), (.0130, .0080), (.0118, .0100), (.0118, .0230), (.0105, .0245), (0, .0245)], paint, None, 48)
    # foot of the arm: bracket that turns in the socket
    lo = [A + f * s * .0150 + Vector((0, 0, .010 + .004 * s)) for s in (-1, 1)]; el = [B + f * s * .0150 + Vector((0, 0, .004 * s)) for s in (-1, 1)]; low = A + Vector((0, 0, -.004)); tail = B - f * .0060 + Vector((0, 0, .0240))
    for s in (-1, 1): plate('ap_bracket', [low, *lo], s); plate('ap_elbow', [*el, tail], s)
    for p, q in zip(lo, el): bar(p, q)
    U = (H - B).normalized(); up = U.cross(n).normalized(); up = up if up.z > 0 else -up; aim = Vector((.62, -.52, 0)); Z = (H - aim).normalized(); q = Z.to_track_quat('Z', 'Y').to_matrix().to_4x4(); neck = H + Z * .058; back = neck - f * .0420
    e1 = [el[1], tail]; e2 = [back - Vector((0, 0, .0110)), back + Vector((0, 0, .0110))]
    for p, r in zip(e1, e2): bar(p, r, .0060)
    for s in (-1, 1): plate('ap_wrist', [*e2, back + f * .0130], s, .0018)
    turned('ap_wing', [(.0030, 0), (.0090, .0020), (.0098, .0050), (.0098, .0100), (.0085, .0118), (0, .0122)], black, Matrix.Translation(back + f * .0130 + n * .0095) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4(), 28); slab('ap_stem', .0090, .0090, .032, paint, Matrix.Translation(back + f * .008) @ f.to_track_quat('Z', 'Y').to_matrix().to_4x4(), .001, .0004)
    # springs: hooks at both ends, close winding
    def spring(p, q, r=.0056, wire=.00085, step=.0030):
        z = q - p; l = z.length; Q = Matrix.Translation(p) @ z.to_track_quat('Z', 'Y').to_matrix().to_4x4(); a, b = .020, l - .020; k = int((b - a) / step); pts = [(0, 0, 0), (0, 0, a - .004)] + [(r * math.cos(2 * math.pi * i / 10), r * math.sin(2 * math.pi * i / 10), a + (b - a) * i / (10 * k)) for i in range(10 * k + 1)] + [(0, 0, b + .004), (0, 0, l)]
        c = bpy.data.curves.new('ap_spring', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = wire; c.bevel_resolution = 1; s = c.splines.new('POLY'); s.points.add(len(pts) - 1); [setattr(t, 'co', (*w, 1)) for t, w in zip(s.points, pts)]; o = link(bpy.data.objects.new('ap_spring_c', c)); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.materials.clear(); me.materials.append(chrome); me.shade_smooth(); link(bpy.data.objects.new('ap_spring', me)).matrix_world = Q
    along = lambda t: el[0].lerp(el[1], .5) * t + lo[0].lerp(lo[1], .5) * (1 - t)
    for s in (-1, 0, 1): spring(low + n * s * .0088 + (f * .001), along(.50 if s else .44) + n * s * .0088)
    o_ = along(.50); bar(lo[0].lerp(el[0], .50), lo[1].lerp(el[1], .50), .0050); turned('ap_pin', [(.0020, -.0115), (.0020, .0115), (0, .0115)], chrome, Matrix.Translation(o_) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4(), 14); turned('ap_pin', [(.0024, -.0115), (.0024, .0115), (0, .0115)], chrome, Matrix.Translation(low) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4(), 14)
    # shade
    Q = Matrix.Translation(H) @ q; two = once('ap_shade', lambda: Look('ap_shade', spec=.5, two_sided=True).used((.016, .017, .018), .28, .12, .10).grain(900., .08, .0001).m); white = once('ap_white', lambda: Look('ap_white', (.70, .67, .60), .45, two_sided=True).m)
    turned('ap_bell', [(.0215, .0420), (.0240, .0400), (.0262, .0360), (.0290, .0290), (.0400, .0160), (.0530, -.0010), (.0640, -.0200), (.0676, -.0290), (.0684, -.0302), (.0684, -.0312), (.0674, -.0316), (.0664, -.0308)], two, Q, 96)
    turned('ap_inside', [(.0664, -.0306), (.0630, -.0200), (.0520, -.0006), (.0390, .0162), (.0280, .0290), (.0215, .0350), (0, .0350)], white, Q, 96)
    turned('ap_collar', [(.0205, .0400), (.0205, .0800), (.0196, .0822), (.0170, .0832), (.0060, .0836), (.0056, .0856), (0, .0858)], two, Q, 72); turned('ap_band', [(.0211, .0455), (.0215, .0460), (.0215, .0490), (.0211, .0495)], chrome, Q, 72)
    for i in range(12): slab('ap_slot', .0034, .0160, .0004, plain('ap_dark', (.003, .003, .003), .8), Q @ Matrix.Rotation(2 * math.pi * i / 12, 4, 'Z') @ Matrix.Translation((.0205, 0, .0640)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), .0016, .0001, 1, 4)
    turned('ap_switch', [(.0044, 0), (.0044, .0060), (.0036, .0072), (0, .0074)], black, Q @ Matrix.Translation((0, 0, .0850)), 24)
    glow = once('ap_bulb', lambda: (lambda k: k.set('Emission Color', (1, .66, .36, 1)).set('Emission Strength', k.math('MULTIPLY', k.ramp(k.n('LayerWeight', {'Blend': .35}).outputs[1], .95, .10, .35, 1.), 9. if on else 0.)).m)(Look('ap_bulb', (.80, .77, .70), .30)))
    turned('ap_bulb', [(0, -.0260), (.0080, -.0248), (.0150, -.0205), (.0190, -.0130), (.0200, -.0060), (.0185, .0030), (.0145, .0130), (.0130, .0220)], glow, Q, 48).visible_shadow = False; turned('ap_holder', [(.0150, .0200), (.0165, .0220), (.0165, .0350)], plain('ap_bakelite', (.02, .016, .013), .35), Q, 40)
    # the flex: from the collar in a loop to the arm, down it, off the clamp
    top = Q @ Vector((0, 0, .084)); L = [top, top + Vector((0, 0, .012)), top - f * .030 + Vector((0, 0, .018)), e2[1] - f * .055 + Vector((0, 0, .008)), e1[1].lerp(e2[1], .6) + up * .0060, e1[1].lerp(e2[1], .3) + up * .0058, tail + up * .010, tail - f * .030 + Vector((0, 0, .004)), el[0] - f * .026 - Vector((0, 0, .030)), along(.7) - f * .024, along(.4) - f * .023, along(.12) - f * .024, A - f * .034 + Vector((0, 0, -.014)), Vector((-.046, .012, .0034)), Vector((-.064, .016, .0026)), Vector((-.078, .020, .0030)), Vector((-.0845, .022, -.004)), Vector((-.0850, .024, -.050)), Vector((-.070, .060, -.20))]
    cable('ap_flex', [tuple(v) for v in L], .0024, once('ap_flex', lambda: Look('ap_flex').used((.030, .029, .028), .85, .10).grain(1., .9, .0004, (900, 900, 300)).m), 12)
    if on:
        l = light('L_desk', 'SPOT', (0, 0, -.026), 48, .022, (1, .70, .42), (0, 0, -1), 125, .55); bpy.context.view_layer.update(); o = l if hasattr(l, 'matrix_world') else bpy.data.objects['L_desk']; o.matrix_world = Q @ o.matrix_world
    return moved(before, M)

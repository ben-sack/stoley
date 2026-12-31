"""The desk lamp behind the booking form, large: the picture of art/proto-a/stills.py ("lamp") with a finer lamp in it.

  python ~/Projects/stoley-tools/ah-blender.py art/studio/lamp.py -- <out dir> [spp] [scale] [on|off|both]
  STUDIO_NODE=<checkout with node_modules> node art/studio/lamp.mjs <out dir> public/studio/lamp

Camera, room, colours and the lights that reach the room are those of the old recipe, number for number. New are only the things
that show: the turned foot, its brass, the linen, the trim, and what stands in the open top of the shade. None of the new parts
inside the shade throws a shadow or lights the room, so wall and table stay as they were. Everything is made here: no files."""
import os, sys
HERE_S = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE_S)); sys.path.insert(0, ROOT + '/art/after-hours')
from scene.kit import *
from scene.materials import mat
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(A[0]); SPP = int(A[1]) if len(A) > 1 else 256; K = float(A[2]) if len(A) > 2 else 1; WHICH = A[3] if len(A) > 3 else 'both'
os.makedirs(OUT, exist_ok=True)
lin = lambda h: tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))
R0, Z0, R1, Z1, BULB_Z = .128, .235, .082, .405, .325                       # the shade and the point light, as in scene/modules/lamps.py
L = math.hypot(R0 - R1, Z1 - Z0); SIN = (R0 - R1) / L; COS = (Z1 - Z0) / L; HEM = .0082
LIT = []                                                                     # (socket, value with the lamp on)

# ------------------------------------------------------------------ meshes
def turned(name, prof, m, parent, segs=720, uv=None):
    """Closed or open profile of (radius, z), already finely sampled, turned around z. Normals are smooth everywhere: edges are real small radii."""
    p = np.array(prof, float); n = len(p); a = np.arange(segs + 1) * 2 * math.pi / segs - math.pi / 2 + math.pi      # the seam is at the back
    co = np.stack([p[:, 0, None] * np.cos(a[:-1]), p[:, 0, None] * np.sin(a[:-1]), np.repeat(p[:, 1, None], segs, 1)], -1).reshape(-1, 3)
    i, j = np.mgrid[0:n - 1, 0:segs]; k = (j + 1) % segs; f = np.stack([i * segs + j, i * segs + k, (i + 1) * segs + k, (i + 1) * segs + j], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(name); me.from_pydata(co.tolist(), [], f.tolist()); me.materials.append(m); me.shade_smooth()
    if uv:
        u = np.stack([np.stack(uv(q, a[r]), -1) for q, r in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))], 2).reshape(-1, 2); me.uv_layers.new(name='UVMap').data.foreach_set('uv', u.astype(np.float32).ravel())
    return link(bpy.data.objects.new(name, me), parent)

def curve(pts, step=.0004):
    """A smooth line through the points (centripetal Catmull-Rom)."""
    P = [np.array(p, float) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for p0, p1, p2, p3 in zip(P, P[1:], P[2:], P[3:]):
        t = np.cumsum([0] + [math.sqrt(np.linalg.norm(b - a)) for a, b in ((p0, p1), (p1, p2), (p2, p3))]); s = np.linspace(t[1], t[2], max(2, int(np.linalg.norm(p2 - p1) / step)), endpoint=False)[:, None]
        m = lambda a, b, u, v: (v - s) / (v - u) * a + (s - u) / (v - u) * b
        a1, a2, a3 = m(p0, p1, t[0], t[1]), m(p1, p2, t[1], t[2]), m(p2, p3, t[2], t[3]); out += m(m(a1, a2, t[0], t[2]), m(a2, a3, t[1], t[3]), t[1], t[2]).tolist()
    return out + [P[-2].tolist()]

def arc(cx, cz, r, a0, a1, n=14): return [(cx + r * math.cos(t), cz + r * math.sin(t)) for t in np.radians(np.linspace(a0, a1, n))]

# ------------------------------------------------------------------ nodes
class Nodes:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']; s.out = next(n for n in s.t.nodes if n.type == 'OUTPUT_MATERIAL')
    def n(s, kind, inputs={}, **kw):
        x = s.t.nodes.new('ShaderNode' + kind)
        for k, v in kw.items(): setattr(x, k, v)
        for k, v in inputs.items(): s.put(x.inputs[k], v)
        return x
    def put(s, sock, v): s.t.links.new(v, sock) if isinstance(v, bpy.types.NodeSocket) else setattr(sock, 'default_value', v)
    def math(s, op, a, b=0, c=0): return s.n('Math', {0: a, 1: b, 2: c}, operation=op).outputs[0]
    def ramp(s, v, a, b, c=0, d=1): return s.n('MapRange', {0: v, 1: a, 2: b, 3: c, 4: d}, interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s, f, a, b, blend='MIX'):
        x = s.n('Mix', data_type='RGBA', blend_type=blend); s.put(x.inputs[0], f); s.put(x.inputs[6], a); s.put(x.inputs[7], b); return x.outputs[2]
    def noise(s, scale, detail=4, stretch=None):
        co = s.n('TexCoord').outputs['Object']
        if stretch: co = s.n('Mapping', {0: co, 3: stretch}).outputs[0]
        return s.n('TexNoise', {0: co, 'Scale': scale, 'Detail': detail}).outputs[0]
    def seen(s, room, eye):
        """`room` for every ray except the camera's own while the lamp is on: the inside of a lit shade is far beyond what a photograph holds."""
        on = s.n('Value').outputs[0]; LIT.append((on, 1.0)); f = s.math('MULTIPLY', s.n('LightPath').outputs['Is Camera Ray'], on)
        x = s.n('MixShader', {0: f, 1: room, 2: eye}); s.t.links.new(x.outputs[0], s.out.inputs[0])

def picture(name, a, data=True):
    h, w = a.shape[:2]; a = a if a.ndim == 3 else np.repeat(a[..., None], 3, 2); i = bpy.data.images.new(name, w, h, float_buffer=True, is_data=data)
    if not data: i.colorspace_settings.name = 'Linear Rec.709'
    i.pixels.foreach_set(np.dstack([a, np.ones((h, w))]).astype(np.float32).ravel()); i.update(); i.pack(); return i

# ------------------------------------------------------------------ linen
# The cloth is cut flat, as for a real shade: a ring sector, with the grain straight at the front and the seam at the back.
PITCH = .00150; CW, CY0, CY1 = .72, .205, .497; NX = 9600; NY = int(NX * (CY1 - CY0) / CW)
def cloth():
    r = np.random.default_rng(5); px = CW / NX; y, x = np.mgrid[0:NY, 0:NX].astype(np.float32); y = (y + .5) * px; x = (x + .5) * px
    def field(mm):                                                           # soft noise, features about `mm` wide, mean 0, spread 1
        fy, fx = np.fft.fftfreq(NY, px)[:, None], np.fft.rfftfreq(NX, px)[None]; s = np.exp(-(fx ** 2 + fy ** 2) * (mm * .001) ** 2 * 4)
        a = np.fft.irfft2(np.fft.rfft2(r.normal(0, 1, (NY, NX)).astype(np.float32)) * s, (NY, NX)).astype(np.float32); return a / a.std()
    def yarn(across, along, n, m):
        c = across / PITCH; i = c.astype(int).clip(0, n - 1); at = (along / px).astype(int).clip(0, m - 1); f = np.fft.rfftfreq(m, px)
        def on(mm, s): q = np.fft.irfft(np.fft.rfft(r.normal(0, 1, (n, m)), axis=1) * np.exp(-(f * mm * .001) ** 2 * 4), m, axis=1); return s * q / q.std()
        slub = on(16, 1); thick = np.clip(1 + r.normal(0, .11, (n, 1)) + .09 * slub + .30 * np.clip(slub - 1.7, 0, 2) + on(2.5, .06), .6, 1.75).astype(np.float32)
        lean = on(9, .10).astype(np.float32)[i, at]; w = thick[i, at]; tone = (r.normal(0, 1, (n, 1)) * .7 + on(30, .5)).astype(np.float32)[i, at]
        body = np.sqrt(np.clip(1 - ((c - i - .5 + lean) * 2 / np.minimum(w, 1.2)) ** 2, 0, 1)); over = np.cos(np.pi * (along / PITCH - .5)) * np.where(i % 2, -1, 1)
        return body * w, body * w * .5 + over * .35, tone
    wx, wy = field(22) * .00022, field(22) * .00022; nx, ny = int(CW / PITCH) + 2, int((CY1 - CY0) / PITCH) + 2
    (a, ha, ta), (b, hb, tb) = yarn((x + wx).clip(0), y, nx, NY), yarn((y + wy).clip(0), x, ny, NX)
    h = np.maximum(ha, hb); thr = np.exp(-1.0 * (a + b)); thr /= thr.mean(); tone = np.where(ha > hb, ta, tb); return h, thr, tone, field(35)

H, THR, TONE, SOFT = cloth()
def glow(v, bulb=BULB_Z):
    """Light on the wall of the shade at v (0 below, 1 above), as in the old recipe: strongest beside the bulb, some of it from everywhere."""
    R = R0 + (R1 - R0) * v; dz = Z0 + (Z1 - Z0) * v - bulb; f = lambda R, dz: R / (R * R + dz * dz) ** 1.5; q = np.linspace(0, 1, 512)
    return .05 + .95 * (f(R, dz) / f(R0 + (R1 - R0) * q, Z0 + (Z1 - Z0) * q - bulb).max()) ** 1.7
def cloth_images():
    px = CW / NX; y, x = np.mgrid[0:NY, 0:NX].astype(np.float32); rho = np.hypot((x + .5) * px - CW / 2, (y + .5) * px + CY0); v = np.clip((R0 / SIN - rho) / L, 0, 1); del x, y
    e = glow(v); heat = np.stack([np.ones_like(e), e ** .24, e ** .60], -1)
    weave = (.42 + .58 * THR) * (1 + .035 * SOFT) * (1 - .05 * TONE)
    lum = (e * weave)[..., None] * heat * np.array((1, .51, .19)) * 1.25
    gx, gy = (np.roll(H, -1, i) - np.roll(H, 1, i) for i in (1, 0)); n = np.dstack([-gx * 1.6, -gy * 1.6, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    col = np.clip(.92 * (1 + .075 * TONE) * (.72 + .28 * np.clip(H / 1.0, 0, 1.25)), 0, 1)
    return picture('linen_glow', lum, False), picture('linen_nor', n * .5 + .5), picture('linen_col', col), picture('linen_thr', weave)
GLOW_I, NOR_I, COL_I, THR_I = cloth_images(); del H, THR, TONE, SOFT

def cloth_mat(name, glow_i, gain, tint=(1, 1, 1), relief=.8, edge=.40):
    q = Nodes(name); tex = lambda i: q.n('TexImage', image=i, interpolation='Cubic').outputs[0]
    nor = q.n('NormalMap', {0: relief, 1: tex(NOR_I)}).outputs[0]; q.put(q.b.inputs['Normal'], nor); q.put(q.b.inputs['Roughness'], .95); q.put(q.b.inputs['Specular IOR Level'], .3)
    q.put(q.b.inputs['Base Color'], q.mix(1, tex(COL_I), (.60 * tint[0], .44 * tint[1], .27 * tint[2], 1), 'MULTIPLY'))
    see = q.n('VectorMath', {0: nor, 1: q.n('NewGeometry').outputs['Incoming']}, operation='DOT_PRODUCT').outputs['Value']      # cloth seen at a slant is thicker
    q.put(q.b.inputs['Emission Color'], tex(glow_i)); on = q.n('Value').outputs[0]; LIT.append((on, gain)); q.put(q.b.inputs['Emission Strength'], q.math('MULTIPLY', on, q.math('POWER', q.math('MAXIMUM', see, .02), edge)))
    return q.m

def shade(parent):
    flat = lambda rho, a: ((rho * np.sin((a - 1.5 * math.pi) * SIN) + CW / 2) / CW, (rho * np.cos((a - 1.5 * math.pi) * SIN) - CY0) / (CY1 - CY0))
    n = 96; vs = np.linspace(0, 1, n); at = lambda v, d: (R0 + (R1 - R0) * v + d * COS, Z0 + (Z1 - Z0) * v + d * SIN); uv = lambda i, a: flat((R0 / SIN - vs[i] * L), a)
    turned('shade_out', [at(v, 0) for v in vs], cloth_mat('linen', GLOW_I, GAIN), parent, uv=uv)
    # inside: the old cloth for the room, a picture of a lit lining for the camera
    q = Nodes('lining'); q.put(q.b.inputs['Base Color'], (.48, .352, .216, 1)); q.put(q.b.inputs['Roughness'], .95); weave = q.n('TexImage', image=THR_I, interpolation='Cubic').outputs[0]
    z = q.n('SeparateXYZ', {0: q.n('TexCoord').outputs['Object']}).outputs[2]
    fall = q.ramp(z, Z1 - .017, Z1 - .002, 1, .34); c = q.mix(fall, (1, .36, .09, 1), (1, .50, .18, 1)); f = q.math('MULTIPLY', fall, q.math('ADD', .62, q.math('MULTIPLY', .38, weave)))
    q.seen(q.b.outputs[0], q.n('Emission', {0: c, 1: q.math('MULTIPLY', f, LINING)}).outputs[0]); turned('shade_in', [at(v, -.0012) for v in vs[::-1]], q.m, parent, uv=lambda i, a: uv(n - 1 - i, a))
    # the binding: a bias tape folded over a thin wire at each edge
    s0 = HEM / L; e = .00135
    for name, edge, d in (('low', 0, 1), ('top', 1, -1)):
        w = lambda s, h: at(edge + d * s / L, h); k = curve([w(HEM, .00005), w(HEM - .0003, .00060), w(HEM - .0011, .00078), w(HEM * .6, .00070), w(.0031, .00072), w(.0021, .00105), w(.0010, .00115), w(.0001, .00050), w(-.0002, -.0006), w(.0003, -.0017), w(.0015, -.0022), w(.0026, -.0018), w(.0036, -.0014)], .00012); m = len(k); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(k), axis=0), axis=1))]); r = R0 if d > 0 else R1; c45 = math.sqrt(.5)
        u = lambda i, a, s=s, r=r: (.5 + (((a - 1.5 * math.pi) * r) * c45 + s[i] * c45) * .92 / CW, .5 + (((a - 1.5 * math.pi) * r) * c45 - s[i] * c45) * .92 / (CY1 - CY0))
        g = float(glow(np.array([edge + d * .5 * s0]))[0]) * TRIM; tape = cloth_mat('tape_' + name, THR_I, g, (.95, .84, .72), .55, .75); em = tape.node_tree.nodes['Principled BSDF'].inputs['Emission Color']; t = tape.node_tree
        mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (1, .335, .068, 1); so = t.nodes.new('ShaderNodeMix'); so.data_type = 'RGBA'; so.inputs[0].default_value = .30; so.inputs[6].default_value = (1, 1, 1, 1); t.links.new(em.links[0].from_socket, so.inputs[7]); t.links.new(so.outputs[2], mx.inputs[6]); t.links.new(mx.outputs[2], em)
        q = Nodes.__new__(Nodes); q.t = t; q.b = t.nodes['Principled BSDF']; g_ = q.n('NewGeometry')      # its inner lap, for the camera only
        on = q.n('Value').outputs[0]; LIT.append((on, .93)); dim = q.math('MULTIPLY', q.math('MULTIPLY', on, q.n('LightPath').outputs['Is Camera Ray']), q.math('LESS_THAN', q.n('VectorMath', {0: g_.outputs['Normal'], 1: q.n('VectorMath', {0: g_.outputs['Position'], 1: (1, 1, 0)}, operation='MULTIPLY').outputs[0]}, operation='DOT_PRODUCT').outputs['Value'], 0))
        base_ = q.b.inputs['Base Color']; q.put(base_, q.mix(dim, base_.links[0].from_socket, (0, 0, 0, 1)))
        turned('tape_' + name, k, tape, parent, uv=u).visible_shadow = False

# ------------------------------------------------------------------ brass
def brass(name='old_brass', eye=None):
    """Brass that has been handled for years: brown in the hollows, thin on the shoulders, hairlines from polishing, a few dull prints."""
    q = Nodes(name); b = q.b; cloud = q.noise(26, 6); fine = q.noise(150, 5); prints = q.noise(9, 3); point = q.n('NewGeometry').outputs['Pointiness']; z = q.n('SeparateXYZ', {0: q.n('TexCoord').outputs['Object']}).outputs[2]
    turn = q.noise(1, 3, (6, 6, 2600)); hair = q.noise(1, 2, (90, 90, 900)); specks = q.ramp(q.noise(420, 3), .665, .72)
    age = q.math('ADD', q.math('MULTIPLY', q.ramp(cloud, .36, .68), .62), q.math('MULTIPLY', q.ramp(fine, .42, .66), .28)); foot = q.ramp(z, .050, .012, 0, .30); age = q.math('MINIMUM', q.math('ADD', age, foot), 1)
    c = q.mix(age, (.66, .445, .195, 1), (.40, .245, .105, 1)); c = q.mix(q.math('MULTIPLY', specks, .7), c, (.13, .075, .035, 1)); c = q.mix(q.ramp(point, .492, .44, 0, .75), c, (.12, .070, .032, 1)); c = q.mix(q.ramp(point, .515, .58, 0, .6), c, (.80, .57, .28, 1))
    ro = q.math('ADD', .215, q.math('MULTIPLY', age, .13)); ro = q.math('ADD', ro, q.math('MULTIPLY', q.ramp(prints, .52, .64), .07)); ro = q.math('ADD', ro, q.math('MULTIPLY', q.math('SUBTRACT', turn, .5), .10)); ro = q.math('ADD', ro, q.math('MULTIPLY', specks, .2))
    q.put(b.inputs['Base Color'], c); q.put(b.inputs['Metallic'], 1); q.put(b.inputs['Roughness'], ro); q.put(b.inputs['Anisotropic'], .45); q.put(b.inputs['Tangent'], q.n('Tangent', direction_type='RADIAL', axis='Z').outputs[0])
    h = q.math('ADD', q.math('MULTIPLY', turn, .35), q.math('ADD', q.math('MULTIPLY', hair, .35), q.math('MULTIPLY', q.math('SUBTRACT', 1, specks), .9))); q.put(b.inputs['Normal'], q.n('Bump', {'Strength': .10, 'Distance': .0004, 'Height': h}).outputs[0])
    if eye: e = q.n('Emission', {0: (*eye, 1), 1: 1.0}); q.seen(b.outputs[0], e.outputs[0])
    return q.m

def foot(parent, m):
    p = [(.0005, .0008), (.0608, .0008)] + arc(.0608, .0032, .0024, -80, -5) + [(.0637, .0040)] + arc(.0617, .0058, .0020, 0, 80) + arc(.0600, .0084, .0006, 250, 180, 6) + arc(.0588, .0086, .0010, 20, 95, 8)
    p += curve([(.0570, .00975), (.0470, .0110), (.0360, .0134), (.0265, .0177), (.0198, .0232), (.0156, .0284)])[1:] + arc(.0148, .0307, .0014, -75, 75) + curve([(.0143, .0328), (.0128, .0395), (.0120, .0490), (.0142, .0610), (.0220, .0770), (.0335, .1040), (.0362, .1240), (.0333, .1430), (.0258, .1590), (.0166, .1730), (.0116, .1850), (.0096, .1990)])[1:]
    p += arc(.0098, .2006, .0008, -70, 70) + [(.0092, .2025)] + [(.009, z) for z in np.linspace(.2035, .30, 60)]
    return turned('foot', p, m, parent, 960)

# ------------------------------------------------------------------ what stands in the open top
def inside(parent):
    """A frosted bulb in its holder, and the wire that carries the shade: a ring under the top binding and three arms down to the holder."""
    out = []; wire = brass('wire', (.115, .040, .010)); q = Nodes('frosted'); q.put(q.b.inputs['Base Color'], (.80, .78, .72, 1)); q.put(q.b.inputs['Roughness'], .32)
    face = q.n('LayerWeight', {0: .5}).outputs['Facing']; z = q.n('SeparateXYZ', {0: q.n('TexCoord').outputs['Object']}).outputs[2]; e = q.n('Emission', {0: q.mix(q.ramp(face, .1, .95), (1, .70, .40, 1), (1, .50, .20, 1)), 1: q.math('MULTIPLY', q.ramp(face, 0, 1, 1, .5), BULB_EYE)}); 
    q.seen(q.b.outputs[0], e.outputs[0])
    out.append(turned('bulb', curve([(.0125, .322), (.0135, .331), (.0190, .345), (.0265, .359), (.0300, .3735)]) + arc(0, .3737, .0300, 1, 90, 60)[1:-1] + [(.0002, .4037)], q.m, parent, 256))
    out.append(turned('holder', [(.0092, .296)] + arc(.0125, .299, .0025, -90, 0) + [(.015, .325)] + arc(.0135, .3265, .0015, 0, 90) + [(.012, .328)], wire, parent, 128))
    rr = R1 - .0062; zr = Z1 - .0052; ring = turned('wire_ring', arc(rr, zr, .0011, 0, 360, 20), wire, parent, 512); out.append(ring)
    for k in range(3):
        a = math.radians(38 + 120 * k); c, s = math.cos(a), math.sin(a); d = lambda r, z: (c * r, s * r, z)
        t = tube('wire_arm', [d(rr, zr), d(rr - .010, zr), d(.052, zr - .0004), d(.043, zr - .006), d(.038, .37), d(.030, .335), d(.016, .318)], .0011, wire, parent, 16); out.append(t)
    for o in out: o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return out

GAIN, TRIM, LINING, BULB_EYE = .60, .35, 1.05, 7.0
root = empty('lamp'); metal = brass(); base = foot(root, metal); shade(root); inside(root); light('L_table', 'POINT', (0, 0, BULB_Z), 34, .028)
# the old bulb stays, unseen: it stands inside the point light, hides six tenths of it and so sets the brightness of the room
from scene.materials import BULB
old = turned('old_bulb', [(.0001, .30), (.012, .302), (.022, .33), (.016, .355), (.0001, .362)], BULB, root, 20); old.visible_camera = False; LIT.append((BULB.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 12.1))
with stream('w'):
    wall = mat('page_wall', color=lin('#29675A'), rough=.95); box('wall', (8, .02, 5), (0, .27, 2.4), wall, 0); box('top', (8, 3, .02), (0, -1.2, -.01), wall, 0)
# something for the brass to mirror on the dark side of the room: a tall dim window. Linked to the foot alone, so the room does not know it
only = bpy.data.collections.new('foot_only'); only.objects.link(base)
def window(name, loc, w, h, power, col):
    d = bpy.data.lights.new(name, 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y = w, h; d.color = col; o = link(bpy.data.objects.new(name, d)); o.location = loc; o.rotation_euler = (Vector((0, 0, .1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False; o.light_linking.receiver_collection = only; return d, power
WINDOWS = [window('window', (-1.5, -1.7, .75), .55, 1.5, (1.6, .8), (1, .80, .58)), window('window_r', (1.7, -.9, .5), .25, 1.2, (.5, .25), (.75, 1, .85))]

gpu('studio lamp'); c = scene.cycles; c.samples = SPP; c.use_adaptive_sampling = False; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; c.denoising_quality = 'HIGH'; c.filter_width = 1.35; scene.view_settings.view_transform = 'AgX'
cam = bpy.data.cameras.new('cam'); cam.sensor_fit = 'VERTICAL'; cam.angle = math.radians(20); cam.clip_start = .01; o = link(bpy.data.objects.new('cam', cam)); o.location = (-.40, -3.1, .68); o.rotation_euler = (Vector((-.40, 0, .34)) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler(); scene.camera = o
r = scene.render; r.resolution_x, r.resolution_y = int(3840 * K), int(2400 * K); r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '16'; r.image_settings.compression = 15
w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
if os.environ.get('LAMP_CLOSE'): x0, x1, y0, y1 = map(float, os.environ['LAMP_CLOSE'].split(',')); r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, y0, y1
for on in (1, 0):
    if WHICH not in ('both', 'on' if on else 'off'): continue
    bg.inputs[0].default_value = (.62, .86, .74, 1) if on else (.62, .86, .76, 1); bg.inputs[1].default_value = .05 if on else .10; bpy.data.objects['L_table'].data.energy = 30 if on else 0
    for s, v in LIT: s.default_value = v if on else 0
    for d, p in WINDOWS: d.energy = p[0] if on else p[1]
    r.filepath = f'{OUT}/lamp-{"on" if on else "off"}.png'; bpy.ops.render.render(write_still=True); print('shot', r.filepath, flush=True)

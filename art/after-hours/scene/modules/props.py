"""Side table with its book and tumbler, the plant, and the framed wordmark."""
from ..kit import *
from ..materials import *
import tempfile
import numpy as np

GROUP = {'logo_frame': 'hifi', '': 'props'}

PIVOTS = ('tumbler',)                                  # not animated: a node of its own, so real lights and reflections play on the glass

# ------------------------------------------------------------------ cut-glass tumbler
CUTS, GLASS_H = 12, .088
TMP = tempfile.TemporaryDirectory(prefix='ah_props_')
def paint(name, a):
    """Linear RGBA, first row at the bottom, to a PNG."""
    a = a.copy(); c = np.clip(a[..., :3], 0, 1); a[..., :3] = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    h, w = a.shape[:2]; i = bpy.data.images.new(name, w, h, alpha=True); i.alpha_mode = 'CHANNEL_PACKED'; i.pixels.foreach_set(a.astype(np.float32).ravel())
    p = i.filepath_raw = f'{TMP.name}/{name}.png'; i.file_format = 'PNG'; i.save(); bpy.data.images.remove(i)
    return p

def glass_material():
    """Plain alpha blending, no transmission pass. Clear walls hide almost nothing; the rim, the thick foot and the cut edges, where real glass
    bends light most, are painted lighter and denser. U runs across one cut; V is height on the outside (0 to .5) and the inside (.5 to 1)."""
    n = 128; v, u = (np.mgrid[0:n, 0:64] + .5) / np.array((n, 64))[:, None, None]; out = v < .5; z = np.where(out, v * 2, v * 2 - 1) * GLASS_H
    bump = lambda x, w: np.exp(-(x / w) ** 2)
    phi = (u - .5) * 2 * math.pi / CUTS; edge = bump(z - cut_top(phi), .0011) * (z < .053) + bump(np.minimum(u, 1 - u), .035) * np.clip(1 - z / .050, 0, 1)
    rim = bump(z - GLASS_H, .0018); foot = bump(z, .010) * out + .8 * bump(z - .012, .0025)
    k = np.clip(.85 * rim + .55 * foot + .60 * edge * out, 0, 1)
    a = np.dstack([.015 + .50 * k, .013 + .44 * k, .010 + .35 * k, (.14 + .60 * k)])
    glint = np.dstack([k, .74 * k, .46 * k, np.ones_like(k)])                  # lamp light carried to the edges, so the glass reads, here against lit brick
    m = mat('tumbler_glass', col=paint('tumbler', a), rough=.04, emit=(1, 1, 1), emit_tex=paint('tumbler_glint', glint), emit_strength=.85); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['IOR'].default_value = 1.52
    nt.links.new(next(x for x in nt.nodes if x.type == 'TEX_IMAGE').outputs['Alpha'], b.inputs['Alpha'])
    return m

R_out = lambda z: .0375 + .0032 * z / GLASS_H                               # the blank before cutting
CUT0, CUT1 = R_out(0) * math.cos(math.pi / CUTS), .050                      # flat cuts lean outwards and run out at this height
cut_r = lambda z, phi: (CUT0 + (R_out(CUT1) - CUT0) * z / CUT1) / np.cos(phi)
def cut_top(phi):
    """Height at which a cut meets the round wall: this is what gives each flute its arched top."""
    s1, s2 = (R_out(CUT1) - CUT0) / CUT1, .0032 / GLASS_H
    return (R_out(0) - CUT0 / np.cos(phi)) / (s1 / np.cos(phi) - s2)

def tumbler(loc):
    r = empty('tumbler', loc); per = 6; N = CUTS * per
    outer = [0, .0025, .010, .020, .030, .038, .044, .050, .068, GLASS_H - .0008]; bm = bmesh.new(); lay = bm.loops.layers.uv.new('UVMap')
    ring = lambda f, z: [bm.verts.new((f(i) * math.cos(2 * math.pi * i / N), f(i) * math.sin(2 * math.pi * i / N), z)) for i in range(N)]
    phi = lambda i: ((i % per) / per - .5) * 2 * math.pi / CUTS if i % per else math.pi / CUTS
    rows = [(ring(lambda i: min(R_out(z), cut_r(z, phi(i))) - (.0016 if z == 0 else 0), z), z / GLASS_H * .5) for z in outer]
    rows += [(ring(lambda i: R_out(GLASS_H) - .0009, GLASS_H), .499)]
    rows += [(ring(lambda i: q, z), .5 + z / GLASS_H * .4999) for q, z in ((.0386, GLASS_H - .0006), (.0372, .050), (.0336, .017), (.0310, .0128), (.0001, .0120))]
    for (a, va), (b, vb) in zip(rows, rows[1:]):
        for i in range(N):
            j = (i + 1) % N; f = bm.faces.new((a[i], a[j], b[j], b[i])); u = (i % per) / per
            for l, q in zip(f.loops, ((u, va), (u + 1 / per, va), (u + 1 / per, vb), (u, vb))): l[lay].uv = q
    finish(bm, 'tumbler_glass', glass_material(), (0, 0, 0), r, None, 'z', 11)
    # the drink is opaque: always drawn before the glass, so nothing needs sorting. U 0 is its side, amber where light gathers at the foot and
    # deep above; U 1 is its surface from the middle (V 0) out to the wall, where it is shallow and paler
    n = 64; v = ((np.arange(n) + .5) / n)[:, None]; deep, lit = np.array((.095, .024, .003)), np.array((.46, .135, .012))
    side = deep + (lit - deep) * np.clip(1 - v / .75, 0, 1) ** 1.6; side[int(n * .94):] = lit * .8
    top = deep + (lit * .7 - deep) * v ** 5; a = np.ones((n, 16, 4)); a[:, :8, :3] = side[:, None]; a[:, 8:, :3] = top[:, None]; tex = paint('whisky', a)
    w = lathe('whisky', [(0, .0131), (.0310, .0131), (.0335, .0172), (.0355, .0345), (.0351, .0340), (.0300, .0338), (.0200, .0338), (0, .0338)], (0, 0, 0), mat('whisky', col=tex, rough=.06, emit=(1, 1, 1), emit_tex=tex, emit_strength=.22), 48, parent=r)
    uv = w.data.uv_layers['UVMap'].data
    for p in w.data.polygons:
        for l in p.loop_indices:
            co = w.data.vertices[w.data.loops[l].vertex_index].co
            uv[l].uv = (.75, min(math.hypot(co.x, co.y) / .0355, .99)) if p.normal.z > .5 else (.25, min(max((co.z - .0131) / .0214, .01), .99))

def side_table():
    # Beside the chair's arm on the speaker side, 74 mm off it and 0.24 m behind the middle of the armrest. Level with the middle it would stand
    # between the arrival camera and the speaker's main cone. The rug ends under it, so it stands on the floor and the front legs press into the pile
    SX, SY = .914, 1.048
    gltf('side_table_tall_01', (SX, SY, 0), .3, .72)
    TZ = .761 * .72
    box('book_a', (.15, .215, .022), (SX - .015, SY + .02, TZ + .011), mat('book_ox', color=(.13, .032, .024), rough=.6), .002, rot=(0, 0, .35), scale=None)
    box('book_a_pages', (.144, .211, .017), (SX - .0165, SY + .0195, TZ + .011), PAPER, 0, rot=(0, 0, .35), scale=None)
    tumbler((SX, SY + .01, TZ + .0225))

# wordmark: existing repository PNG in a small frame on the plaster wall
def logo_frame():
    r = empty('logo_frame', (-2.392, .10, 1.52), math.radians(90))
    W, H_ = .62, .42
    for s in (-1, 1):
        box('fr_v', (.020, .024, H_), (s * (W / 2 - .01), -.012, 0), BLACK, .002, parent=r, scale=None)
        box('fr_h', (W, .024, .020), (0, -.012, s * (H_ / 2 - .01)), BLACK, .002, parent=r, scale=None)
    box('fr_mat', (W - .03, .006, H_ - .03), (0, -.004, 0), mat('mat_board', color=(.62, .55, .44), rough=.92), 0, parent=r, scale=None)
    m = bpy.data.materials.new('logo_print'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(PUBLIC + 'logo.png')
    nt.links.new(t.outputs[0], b.inputs['Base Color']); nt.links.new(t.outputs[1], b.inputs['Alpha']); b.inputs['Roughness'].default_value = .9
    o = bpy.data.objects.new('logo_print', quad('logo_print', .20, .20 * .468, m)); o.location = (0, -.0078, 0); link(o, r)

def build():
    side_table()
    for o in gltf('potted_plant_02', (-2.08, .92, 0), math.radians(70), 1.05):
        if 'dirt' in o.name: o.modifiers.new('d', 'DECIMATE').ratio = .08
    logo_frame()

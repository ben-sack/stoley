"""Technics SL-1200MK2, plate 453 x 353 mm, drawn from the maker's plan (looked at, nothing copied from a file).

  fixed()             in place of the live deck: its empties turntable, tt_platter, tt_tonearm, arm_headshell, tt_record stay where they are, so platter, spindle, pivot, record and the lift under the finger do too.
                      Two measures therefore differ from the real one: the platter is 307 mm wide, not 332, and the arm's foot stands 18 mm further right.
  second(name, M)     the other deck, true to size, no record on it, our own slipmat. M: spindle, on the plate's surface, front to -Y.
Millimetres, x and y from the spindle, z from the plate. Moving parts: <tt>_platter turns, <tt>_tonearm swings, <tt>_pitch runs along Y (+-46)."""
from .tools import *

SILVER = real('sl_silver', (.47, .475, .485), .37, .72, grain=.28, bump=.22, smudge=.05, dust=.03)
KEYS = real('sl_keys', (.52, .525, .53), .33, .85, brush=0, bump=.10, smudge=.08)
ALUM = real('sl_alum', (.66, .665, .67), .25, 1, spin=.75, smudge=.06, dust=.02)
POLISH = real('sl_polish', (.78, .78, .79), .34, .55, smudge=.05)
BAND = real('sl_band', (.060, .062, .066), .42, .6, grain=.2, bump=.1, smudge=.05, dust=.03)
CHROME2 = real('sl_chrome', (.76, .76, .77), .09, 1, smudge=.06)
SATIN = real('sl_satin', (.50, .50, .51), .32, 1, grain=.3, bump=.06, smudge=.07)
BLACKP = real('sl_black', (.020, .020, .021), .42, smudge=.08, dust=.03)
SOFT = real('sl_rubber', (.018, .018, .018), .72, smudge=.05, dust=.05)
INKP = real('sl_ink', (.035, .036, .040), .5, smudge=0)
STROBE = lit('strobe', (1, .055, .010), 1.3); GREEN2 = lit('sl_green', (.20, 1, .05), .9)
TIP = real('sl_tip', (.55, .42, .22), .25, 1, smudge=0)

def sheet(name, outer, holes, z0, z1, m, parent, M=Matrix(), bevel=.45):
    """A flat plate with true holes, its edges eased."""
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = (z1 - z0) / 2 - bevel; c.bevel_depth = bevel; c.bevel_resolution = 2; c.offset = -bevel
    for pts in [outer] + holes: s = c.splines.new('POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = True; [setattr(q, 'co', (x, y, 0, 1)) for q, (x, y) in zip(s.points, pts)]
    o = bpy.data.objects.new('t', c); me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); me.transform(Matrix.Diagonal((MM, MM, MM, 1)) @ M @ Matrix.Translation((0, 0, (z0 + z1) / 2))); me.materials.clear(); me.materials.append(m); shade(me, 30) if callable(shade) else None
    q = bpy.data.objects.new(name, me); q.parent = parent; COL.objects.link(q); return q

def felt(light):
    """Our slipmat: STOLEY's own lettering printed on felt."""
    n = 'dj_felt_' + ('light' if light else 'dark')
    if n in bpy.data.materials: return bpy.data.materials[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; I = N['Principled BSDF'].inputs; root = os.path.dirname(os.path.dirname(os.path.dirname(HERE_)))
    i = N.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(root, 'public', 'site', 'photos', 'logo-ink.webp'), check_existing=True); i.extension = 'CLIP'; w, h = i.image.size; c = N.new('ShaderNodeTexCoord'); a = N.new('ShaderNodeMapping'); long = .205; a.inputs['Scale'].default_value = (1 / long, w / h / long, 1); a.inputs['Location'].default_value = (.5, .5, 0); L(c.outputs['Object'], a.inputs[0]); L(a.outputs[0], i.inputs[0])
    z = N.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = 900; z.inputs['Detail'].default_value = 3; L(c.outputs['Object'], z.inputs[0]); y = N.new('ShaderNodeTexNoise'); y.inputs['Scale'].default_value = 14; L(c.outputs['Object'], y.inputs[0])
    base, ink = ((.50, .455, .375), (.030, .028, .027)) if light else ((.022, .022, .024), (.50, .47, .41)); k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; L(i.outputs['Alpha'], k.inputs[0]); r = N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value, r.inputs['From Max'].default_value, r.inputs['To Min'].default_value = .30, .50, .90; L(z.outputs[0], r.inputs[0]); L(r.outputs[0], k.inputs[1])      # the print lies on the fibres, not between them
    x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = (*base, 1); x.inputs[7].default_value = (*ink, 1); L(k.outputs[0], x.inputs[0]); v = N.new('ShaderNodeHueSaturation'); q = N.new('ShaderNodeMath'); q.operation = 'ADD'; q.operation = 'MULTIPLY_ADD'; L(y.outputs[0], q.inputs[0]); q.inputs[1].default_value = .22; q.inputs[2].default_value = .89; L(q.outputs[0], v.inputs['Value']); L(x.outputs[2], v.inputs['Color']); L(v.outputs[0], I['Base Color']); I['Roughness'].default_value = .95; I['Sheen Weight'].default_value = .25
    b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .5; b.inputs['Distance'].default_value = .0003; L(z.outputs[0], b.inputs['Height']); L(b.outputs[0], I['Normal']); return m

def platter(name, parent, R, top, light, z=0):
    """R: outer edge; top: height of the mat. Four rows of strobe dots: 33 1/3 turns stand still under the lamp in the second row, the others at +6, +3.3 and -3.3 %."""
    small = R < 160; P = Matrix.Translation((0, 0, -z)); hi = top - 3.0; r1 = R - (5.6 if small else 15.5); lo = 4.0; g = Geo()
    g.turned([(R - 4, -2), (R - .9, .6), (R - .2, 1.6), (R, 2.6), (R - .2, lo - .4), (R - 1.0, lo)], ALUM, P, 192, False, False); g.turned([(r1 + .6, hi - .8), (r1 + .2, hi - .2), (r1 - .5, hi), (R - 11 if small else R - 17.4, hi), (R - 12 if small else R - 18.4, hi - 1.0), (.1, hi - 1.0)], ALUM, P, 192, False, False); put(name + '_metal', g, Matrix(), parent, 40, True)
    g = Geo(); g.turned([(R - 1.0, lo), (r1 + .6, hi - .8)], BAND, P, 192, False, False); a, b = Vector((R - 1.0, lo)), Vector((r1 + .6, hi - .8)); d = b - a; L = d.length; d.normalize(); out = Vector((d.y, -d.x)) if d.y > 0 else Vector((-d.y, d.x))
    for (count, u, r) in ((190, .125, .95), (180, .375, 1.62), (174, .645, 1.05), (168, .875, .85)):
        r *= L / 20.5 if small else 1.0; c = a + d * L * u + out * .16
        for i in range(count):
            t = 2 * math.pi * i / count; e, f = Vector((math.cos(t), math.sin(t))), Vector((-math.sin(t), math.cos(t)))
            for rr, zz in ((r, 0),): g.face([P @ Vector((*(e * (c.x + d.x * q * rr) + f * p * rr), c.y + d.y * q * rr)) for p, q in circle(1, 9)], POLISH)
    put(name + '_dots', g, Matrix(), parent, 40)
    g = Geo(); q = R - 7 if small else 147.5; g.turned([(q, hi - .9), (q, top - .5), (q - .5, top), (3.9, top)], felt(light), P, 128, False, False); put(name + '_mat', g, Matrix(), parent, 40)
    g = Geo(); g.turned([(3.55, top - 2), (3.55, top + 9.0), (3.2, top + 10.4), (2.0, top + 11.3), (.01, top + 11.5)], CHROME2, P, 32, False, False); put(name + '_spindle', g, Matrix(), parent, 50)

def body(name, root, T, piv, R, px, tower, target):
    """Everything that stands still. T: from spindle and plate to root. piv: the arm's pivot; px: middle of the pitch slot; tower: height of the strobe lamp; target: height of the needle lamp."""
    g, k = Geo(), Geo(); W0, W1, D0, D1 = -179.1, 273.9, -176.9, 176.1; c = Vector((piv[0] + 3.3, piv[1] + 1.6)) if R > 160 else Vector((205, 87.1)); rd = 60.7 if R > 160 else 58.5; well = R + 3.4; at = lambda x, y, z=0: T @ Matrix.Translation((x, y, z))
    box_ = lambda x0, y0, x1, y1, r=.5: [((x0 + x1) / 2 + x, (y0 + y1) / 2 + y) for x, y in rrect(x1 - x0, y1 - y0, r, 3)]; hole = lambda x, y, r, n=64: circle(r, n, x, y) if False else [(x + a, y + b) for a, b in circle(r, n)]
    keys = [(-169, -166.3, -126.8, -133.1), (-122, -166, -98.2, -158.8), (-96.6, -166, -72.7, -158.8)]
    sheet(name + '_plate', box_(W0, D0, W1, D1, 1.6), [hole(0, 0, well, 192), hole(*c, rd, 128), hole(-143.5, 142.1, 20.4), hole(144.8, 144.2, 7.0, 40), hole(-157.9, -106.2, 13.0), hole(82.9, -157.9, 5.7, 32), box_(px - 10.2, -134.2, px + 10.2, -10.6, 1)] + [box_(a - .5, b - .5, e + .5, f + .5, .8) for a, b, e, f in keys], -6, 0, SILVER, root, T)
    g.slab(W1 - W0 - 1, D1 - D0 - 1, -70, -5.5, BLACKP, T, 1, .3, 2, (W0 + W1) / 2, (D0 + D1) / 2); g.turned([(well + 1, -5), (well - .4, -5.2), (R - 6, -5.2)], GAP, T, 128, False, False); g.turned([(well - .1, -5), (well - .1, -.35), (well - .5, -.25), (well - 1.0, -5)], SATIN, T, 160, False, False)
    # the 45 rpm centre in its recess, the spare shell's thread
    g.turned([(20.5, -4), (.1, -4)], BLACKP, at(-143.5, 142.1), 48, False, False); u = Geo(); u.turned([(19.4, -4), (19.4, .8), (18.9, 1.3), (18.2, 1.35)], ALUM, Matrix(), 72, False, False); disc(u, 18.2, ALUM, Matrix.Translation((0, 0, 1.35)), 72, 0, 6, 3.9); u.turned([(3.9, 1.36), (3.7, 1.2), (3.6, -3)], GAP, Matrix(), 32, False, False); put(name + '_adaptor', u, at(-143.5, 142.1), root, spin=True); g.turned([(3.7, 1.42), (.1, 1.42)], GAP, at(-143.5, 142.1), 24, False, False)
    g.turned([(7.4, -.2), (6.6, -.3), (6.2, -1), (6.1, -5)], SATIN, at(144.8, 144.2), 40, False, False); g.turned([(6.2, -4.9), (.1, -4.9)], GAP, at(144.8, 144.2), 32, False, False)
    # power and strobe
    u = Geo(); u.turned([(12.4, -4), (12.4, tower - 6.2)], SATIN, Matrix(), 64, False, False); u.rings([(flutes(12.2, 60, .35, 4), tower - 5.8), (flutes(12.2, 60, .35, 4), tower - .8), (flutes(11.6, 60, .1, 4), tower - .2)], BLACKP, Matrix(), False, False); disc(u, 11.6, ALUM, Matrix.Translation((0, 0, tower - .2)), 64, .3); put(name + '_power', u, at(-157.9, -106.2), root, spin=True)
    q = math.atan2(106.2, 157.9); u = Geo(); [u.face([Vector((12.5 * math.cos(q + a), 12.5 * math.sin(q + a), z)) for a, z in ((a0, 1.0), (a0 + .09, 1.0), (a0 + .09, tower - 7.4), (a0, tower - 7.4))], STROBE) for a0 in np.arange(-.54, .54, .09)]; put(name + '_strobe', u, at(-157.9, -106.2), root)
    for t, x, y in (('off', -5.0, 5.5), ('on', 5.0, 5.5)): k.add(text(t, 1.7), INK, at(-157.9 + x, -106.2 + y, tower + .04))
    for t, y in (('+6', -112), ('+3.3', -115), ('0', -118), ('-3.3', -121)): k.add(text(t, 1.0, align='LEFT'), INKP, at(-138.2, y, .06)); k.face([at(-139.6 + a, y + .5 + b, .06) @ Vector() for a, b in circle(.35 if t != '0' else .6, 10)], INKP)
    for i, (a, b, e, f) in enumerate(keys): g.box = None; g.slab(e - a, f - b, -4, 1.7 if i == 0 else .9, KEYS, T, .7, .4, 3, (a + e) / 2, (b + f) / 2, False)
    k.add(text('start \u00b7 stop', 1.9), INKP, at(-147.9, -150.6, 1.76)); k.add(text('33', 1.6), INKP, at(-115, -163.3, .96)); k.add(text('45', 1.6), INKP, at(-89.6, -163.3, .96)); g.slab(3.4, .9, .9, 1.0, real('sl_red', (.9, .03, .01), .4, emit=(1, .03, .01), strength=.8, smudge=0), T, .1, .02, 1, -105, -162.4, False); g.slab(3.4, .9, .9, 1.0, real('sl_redoff', (.10, .012, .010), .4, smudge=0), T, .1, .02, 1, -79.5, -162.4, False)
    u = Geo(); u.turned([(5.4, -4), (5.4, target - .7), (4.8, target)], SATIN, Matrix(), 40, False, False); disc(u, 4.8, ALUM, Matrix.Translation((0, 0, target)), 40, 0); put(name + '_target', u, at(82.9, -157.9), root, spin=True)
    # pitch
    g.slab(20, 123.2, -4, -.25, SATIN, T, .8, .3, 2, px, -72.4, False); g.slab(3.4, 109, -.3, -.2, GAP, T, 1.7, .02, 4, px, -72.2, False); u = Geo(); pr = fillet([(-9.2, .6, .3), (-8.6, 6.4, .8), (-1.6, 4.4, 1.6), (1.6, 4.4, 1.6), (8.6, 6.4, .8), (9.2, .6, .3)], 3); u.rings([(pr, x) for x in (-8.9, 8.9)], KEYS, SIDEWAYS); u.slab(17.9, .5, 4.42, 4.6, INKP, Matrix(), .05, .03, 1); put(name + '_pitch', u, at(px, -76.5), root)
    sx = px - 13.4
    for i in range(17):
        y = -72.2 + (8 - i) * 6.05; big = i % 2 == 0; k.face([at(sx + a, y + b, .06) @ Vector() for a, b in ((-1.5 if big else -.8, -.16), (0, -.16), (0, .16), (-1.5 if big else -.8, .16))], INKP); n = abs(8 - i); big and n and k.add(text(('-' if i < 8 else '+') * (n == 8) + str(n), 1.7, align='RIGHT'), INKP, at(sx - 2.2, y - .85, .06))
    g.turned([(1.1, 0), (1.0, .5), (.1, .8)], GREEN2, at(sx - 1.4, -72.2), 16, False, False); k.add(text('pitch adj.', 1.8), INKP, at(px, -139.6, .06))
    lx = 116 if R > 160 else 104; slab_word(k, 5.7, INKP, at(lx, -158.2, .06)); k.add(text('QUARTZ', 2.5, 'expanded', 'LEFT'), INKP, at(lx + 38.5, -158.2, .06)); k.add(text('Direct Drive Turntable System  SL-1200MK2', 1.75, align='LEFT'), INKP, at(lx, -162.8, .06))
    # the arm's foot: a dish with a ring to set the height, and what stands on it
    C, V = at(*c), at(*piv); g.turned([(rd + .9, -.1), (rd + .7, .35), (rd + .1, .45), (rd - .4, 0), (rd - .5, -1.6), (rd - 5, -2.0)], SATIN, C, 128, False, False); u = Geo(); u.turned([(rd - 5, -2.0), (rd - 6.4, -3.6), (rd - 9, -5.0), (rd - 12, -5.4), (30, -5.4)], real('sl_dish', (.20, .202, .21), .30, .9, smudge=.06, dust=.04), C, 128, False, False); join(g, u)
    rr = 41 if R > 160 else 39.5; u = Geo(); u.rings([(flutes(rr, 120, .5, 4), z) for z in (-5, 6.6)] + [(circle(rr - 1.0, 480), 7.4), (circle(rr - 5.4, 480), 7.4), (circle(rr - 5.6, 480), 5)], BLACKP, Matrix(), False, False); put(name + '_height', u, V, root)
    for i in range(31):
        a = math.radians(-160 + i * 6.0); big = i % 5 == 0; e, f = Vector((math.cos(a), math.sin(a))), Vector((-math.sin(a), math.cos(a))); k.face([V @ Vector((*(e * (rr - 1.3 - b * (2.0 if big else 1.1)) + f * s * .16), 7.46)) for b, s in ((0, 1), (1, 1), (1, -1), (0, -1))], INK)
        if big: k.add(text(str(i // 5), 1.7), INK, V @ Matrix.Rotation(a + math.pi / 2, 4, 'Z') @ Matrix.Translation((0, -(rr - 4.9) - .85 + 1.7 * 0, 7.47)) if False else V @ Matrix.Translation((*(e * (rr - 4.3)), 7.47)) @ Matrix.Rotation(a + math.pi / 2, 4, 'Z') @ Matrix.Translation((0, -.85, 0)))
    g.turned([(rr - 5.6, 6.0), (rr - 6.2, 8.2), (.1, 8.2)], SATIN, V, 96, False, False); g.turned([(17, 8.2), (17, 13), (16, 14.2), (12, 14.6), (11.5, 24), (10, 25), (.1, 25)], SATIN, V, 64, False, False)
    for a0, a1 in ((150, 235),): pen(g, ell(0, 0, 28, 28, a0, a1, 16), 4.6, GAP, V @ Matrix.Translation((0, 0, 8.28)))
    [screw(g, x, y, 2.4, 8.2, V, SATIN, x) for x, y in ((-23, 20), (-14, -26), (24, -17))]
    knob(g, 22, 14, 6.2, 9, BLACKP, 8.2, 30, 24, .3, line=None, cap=BLACKP, M=V); k.add(text('LOCK', 1.5), INK, V @ Matrix.Translation((22, 13.2, 17.34)))
    # anti-skating
    ax = 43 if R > 160 else 36.5; A = V @ Matrix.Translation((ax, -3.6, 0)); g.slab(26, 13, 8.2, 14, SATIN, V, 2, .6, 3, ax - 13, -3.6, False); knob(g, 0, 0, 12.4, 6, BLACKP, 12.5, 0, 48, .3, line=None, cap=BLACKP, taper=.96, M=A); k.add(text('ANTI-SKATING', 1.15, 'condensed'), INK, A @ Matrix.Translation((0, 4.6, 18.62)))
    for i in range(13): a = math.radians(200 - i * 18); e, f = Vector((math.cos(a), math.sin(a))), Vector((-math.sin(a), math.cos(a))); k.face([A @ Vector((*(e * (9.9 - b * (1.6 if i % 4 == 0 else .9)) + f * s * .12), 18.62)) for b, s in ((0, 1), (1, 1), (1, -1), (0, -1))], INK)
    # lift: lever and the bar under the arm; the rest with its clip
    B = V @ Matrix.Translation((20, -24, 0)); g.slab(13, 11, 8.2, 20, SATIN, B, 1.4, .6, 3, 0, 0, False); H = B @ Matrix.Translation((2, 0, 17)) @ Matrix.Rotation(math.radians(21), 4, 'Z') @ Matrix.Rotation(math.radians(-10), 4, 'X'); g.slab(2.4, 34, -1.0, 1.0, SATIN, H, .9, .3, 3, 0, -18, True); g.slab(5.6, 20, -1.5, 1.6, BLACKP, H, 2.6, .5, 4, 0, -36, True)
    g.turned([(2.6, 8), (2.6, 37)], CHROME2, V @ Matrix.Translation((8, -21, 0)), 24, False, True); g.slab(30, 2.6, 37, 39.4, BLACKP, V, 1.2, .5, 3, -2, -21, True)
    E = V @ Matrix.Translation((0, -46.5, 0)); g.slab(9, 12, -5, 10, SATIN, E, 2, .5, 3, 8.5, 3, False); g.turned([(3.0, 8), (2.9, 42), (2.4, 43)], SATIN, E @ Matrix.Translation((8.5, 0, 0)), 24, False, True); g.slab(18, 6.0, 41, 43.4, BLACKP, E, 1.6, .5, 3, 2.5, 0, True); g.rings([(rrect(3, 6, 1, 2), 43), (rrect(2.4, 5.6, .9, 2), 51)], BLACKP, E @ Matrix.Translation((-6.4, 0, 0)), False, True); g.rings([(rrect(3, 6, 1, 2), 43), (rrect(2.4, 5.6, .9, 2), 52.5)], BLACKP, E @ Matrix.Translation((6.6, 0, 0)), False, True)
    # the two posts of the gimbal
    G = V @ Matrix.Rotation(math.radians(-38), 4, 'Z'); [g.slab(6.5, 15, 14, 57, SATIN, G, 2.2, .7, 4, s * 16.5, 0, False) for s in (-1, 1)]; g.slab(39.5, 15, 14, 20, SATIN, G, 2.2, .7, 4, 0, 0, False); [g.turned([(4.2, 0), (4.2, 1.2), (3.4, 1.8), (.1, 1.8)], ALUM, G @ Matrix.Translation((s * 19.6, 0, 50)) @ Matrix.Rotation(s * math.pi / 2, 4, 'Y'), 24, False, True) for s in (-1, 1)]
    g.slab(39.5, 14, 57, 60.4, SATIN, G, 2.2, .8, 4, 0, 0, True); screw(g, 0, 0, 3.4, 60.4, G, CHROME2, .4)
    put(name + '_parts', g, Matrix(), root); put(name + '_print', k, Matrix(), root)

def arm(name, par, hs, length=1.0):
    """The S-shaped arm. Its origin is the pivot, 0 is its place on the rest; hs: the empty for the shell, or None. The needle and the end of the lift stay where the live arm has them."""
    q = length; X = Matrix(); y = lambda v: v * q; g = Geo(); R90 = Matrix.Rotation(-math.pi / 2, 4, 'X')
    path = [(0, 30, 1), (0, 10, 1), (0, -30, 0), (3, -60, -1), (14, -95, -2.4), (24.5, -130, -3.6), (27.5, -150, -4.4), (25.5, -172, -5.6), (16.6 + 3.4, -196.7 + 8.4, -6.6)]; tube(name + '_tube', [(a * MM, y(b) * MM, c * MM) for a, b, c in path], .00475, CHROME2, par)
    g.turned([(6.2, -30), (6.4, -28), (6.4, -9), (7.4, -7), (7.4, 9), (6.4, 11), (6.2, 27), (5.2, 28)], CHROME2, Matrix.Translation((0, 0, .7)) @ R90, 40, True, True); g.turned([(4.6, -13.4), (4.6, 13.4)], SATIN, Matrix.Rotation(math.radians(-38), 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y'), 24, True, True)
    # the weight, its ring of figures, the stub behind
    W = Matrix.Translation((0, 0, 1)) @ R90; g.rings([(flutes(15.8, 90, .35, 4), 32), (flutes(15.8, 90, .35, 4), 38.6), (circle(15.4, 360), 39)], BLACKP, W, True, True); u = Geo(); u.turned([(14.4, 39), (15.8, 39.6), (16, 40.2), (16, 58.6), (15.4, 59.4), (8, 59.6)], ALUM, Matrix(), 96, False, True); put(name + '_weight', u, W, par, 40, True); g.turned([(7.8, 59), (7.8, 69), (7.2, 69.8), (.1, 69.8)], SATIN, W, 40, False, False)
    for i in range(24): t = 2 * math.pi * i / 24; e, f = Vector((math.cos(t), math.sin(t))), Vector((-math.sin(t), math.cos(t))); g.face([W @ Vector((*(e * 15.92 + f * s * .16), zz)) for zz, s in ((36.4, 1), (38.6 if i % 4 == 0 else 37.6, 1), (38.6 if i % 4 == 0 else 37.6, -1), (36.4, -1))][::-1], INK)
    put(name + '_mount', g, X, par)
    # collar, shell, cartridge: the real 22 degrees about the needle's place
    S = Matrix.Translation((16.6, y(-196.7), -7)) @ Matrix.Rotation(math.radians(-22), 4, 'Z') if q == 1 else Matrix.Translation((16.6, y(-196.7), -7)) @ Matrix.Rotation(math.radians(-22), 4, 'Z'); hp = hs or par; I = (Matrix.Diagonal((1 / MM, 1 / MM, 1 / MM, 1)) @ hs.matrix_local.inverted() @ Matrix.Diagonal((MM, MM, MM, 1))) if hs else Matrix(); N = I @ S
    g = Geo(); F = Matrix.Rotation(math.pi / 2, 4, 'X'); g.turned([(5.4, -9), (5.6, -8.4), (5.6, -3.6), (5.2, -3.2)], CHROME2, F, 40, False, False); g.rings([(flutes(6.0, 36, .4, 4), -3.2), (flutes(6.0, 36, .4, 4), 3.4)], CHROME2, F, True, True); g.turned([(4.6, 3.4), (4.6, 9.0)], BLACKP, F, 32, False, True); put(name + '_collar', g, N, hp)
    shell = [(-4.8, -8), (4.8, -8), (7.4, -11), (7.0, -24), (8.9, -31), (8.9, -56.5), (-8.9, -56.5), (-8.9, -31), (-7.0, -24), (-7.4, -11)][::-1]; holes = [[(a, b - z) for a, b in circle(2.5, 24)] for z in (15.5, 23, 30.5)] + [[(s * 6.3 + a, -46.5 + b) for a, b in rrect(2.6, 12, 1.3, 4)] for s in (-1, 1)]
    o = sheet(name + '_shell', shell, holes, .2, 2.4, real('sl_shell', (.030, .030, .032), .36, .5, grain=.2, bump=.05, smudge=.06), hp, N, .35); g = Geo(); cart = real('sl_cart', (.016, .016, .017), .28, smudge=.06); g.rings([([(a, b - 45) for a, b in rrect(w, l, 1.2, 3)], z) for w, l, z in ((13.6, 19, -8.4), (15, 21.5, -7.2), (15, 21.5, .15))], cart, Matrix(), True, True)
    g.rings([([(a, b - 51.5) for a, b in rrect(w, l, .8, 3)], z) for w, l, z in ((5, 8, -10.4), (9, 12, -8.0))], real('sl_stylus', (.42, .035, .022), .33, smudge=.05), Matrix(), True, True); g.slab(.55, 5.5, -10.9, -10.4, TIP, Matrix(), .1, .05, 1, 0, -51.0, True); g.rings([(circle(.28, 8, ), -11.3), (circle(.4, 8), -10.8)], TIP, Matrix.Translation((0, -52, 0)), True, True); [screw(g, s * 6.3, -43, 1.9, 2.4, Matrix(), CHROME2, s) for s in (-1, 1)]; put(name + '_cart', g, N, hp)
    for i, col in enumerate(((.75, .75, .72), (.62, .03, .02), (.03, .14, .50), (.03, .32, .08))): x = -2.7 + 1.8 * i; tube(f'{name}_lead_{i}', [N @ Vector((x * .5, -9.5, -1.2)) * MM, N @ Vector((x * 1.4, -20, -3.6 - .5 * (i % 2))) * MM, N @ Vector((x * 1.2, -29, -2.2)) * MM, N @ Vector((x, -35, -3.4)) * MM], .00045, real(f'sl_lead{i}', col, .45, smudge=0), hp)
    # the lift ends where the live one does: a finger is fitted under it
    O = Matrix.Translation((2, -198, -7)) @ Matrix.Rotation(math.radians(-6), 4, 'Z'); ends = [O @ Vector(p) for p in ((16, -44, 1.5), (22, -46, 5))]; ends = [Vector((e.x, y(e.y), e.z)) for e in ends]; st = S @ Vector((8.4, -34, 1.4)); tube(name + '_lift', [(I @ p) * MM for p in (st, st.lerp(ends[0], .6), *ends)], .0009, CHROME2, hp)

def fixed(light=False):
    """Takes the live deck's meshes away and puts these under the same empties."""
    D = bpy.data.objects; root, pl, ar, hs, rec = (D[n] for n in ('turntable', 'tt_platter', 'tt_tonearm', 'arm_headshell', 'tt_record')); keep = {o.name for o in rec.children_recursive}; [D.remove(o) for o in [o for o in root.children_recursive if o.type != 'EMPTY' and o.name not in keep]]
    body('tt', root, Matrix.Translation((-55, 0, 97.5)), (215, 85), 153.5, 253.6, 13.8, .8); platter('platter', pl, 153.4, 28.65, light, 2.5); arm('arm', ar, hs)

def second(name, M, light=True, yaw=0):
    root = bpy.data.objects.new(name, None); COL.objects.link(root); root.matrix_world = M; e = []
    for n, p in (('_platter', (0, 0, 0)), ('_tonearm', (197.4, 85.5, 45))): o = bpy.data.objects.new(name + n, None); o.parent = root; o.matrix_local = Matrix.Translation(Vector(p) * MM); COL.objects.link(o); e.append(o)
    body(name, root, Matrix(), (197.4, 85.5), 166, 241.6, 21, 14); platter(name + '_pl', e[0], 166, 23.4, light); arm(name + '_arm', e[1], None, 230 / 244.9); e[1].rotation_euler.z = math.radians(yaw); return root

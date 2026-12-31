"""Pioneer DJ DJM-900NXS2, 333 x 397 mm, drawn from the maker's plan (looked at, nothing copied from a file). Origin: middle of the panel, on its surface; the body hangs below, front to -Y.

  mixer(name, M)                      everything under the empty `name`
Parts that shall move or light later: <name>_meter_1..4, <name>_meter_L, <name>_meter_R (one lamp per 3 dB, drawn from the bottom up), <name>_fader_1..4 (run along Y, 51 mm), <name>_cross (runs along X), <name>_cues, <name>_fx, <name>_display, <name>_tap_ring."""
from .tools import *
from .player import SOFTB, GLOSS, DARKM, SPUN, CHROME_, PANE, WHITE_L, GREEN_L, BLUE_L, RED_L, AMBER_L, PLAY_L, T_W, T_G, round_button

K, O = 4.805, (800, 1021)
TOP = real('djm_top', (.0165, .0168, .0175), .44, grain=.30, bump=.20, smudge=.09, dust=.035)
PLATE = real('djm_plate', (.0125, .0125, .013), .42, grain=.30, bump=.12, smudge=.10, dust=.035)
KNOB = real('djm_knob', (.018, .018, .019), .56, smudge=.10, dust=.03)
CROWN = real('djm_crown', (.024, .024, .025), .62, smudge=.10, dust=.03)
GREY = real('djm_grey', (.165, .167, .172), .50, smudge=.10, dust=.03)
SKIRT_W = real('djm_skirt', (.56, .57, .58), .40, smudge=.08, dust=.03)
BRASS = real('djm_jack', (.80, .56, .20), .25, 1, smudge=.05)
CUE_K = lit('cue_key', (1, .15, 0), .75, (.35, .08, .01)); FX_K = lit('fx_key', (.01, .20, 1), .85, (.02, .08, .30)); ONOFF = lit('onoff', (.03, .30, 1), 1.0, (.03, .12, .35)); OLED = lit('oled', (.72, .90, 1), .8)
M_G, M_A, M_R = lit('meter_g', (.42, .95, 0), .75), lit('meter_a', (1, .24, 0), .85), lit('meter_r', (1, .01, .03), .9)
M_OFF = [real('meter_off_' + n, c, .35, smudge=0) for n, c in (('g', (.045, .055, .012)), ('a', (.060, .032, .010)), ('r', (.060, .008, .010)))]
CH = (394, 600.5, 807, 1013.5)

def endless(p, x, y, cap, m=INK, way='LEFT', z=.05):
    """-infinity: a stroke and two rings; x is its left or right end."""
    w = cap * 2.6; a = p.at(x, y); x0 = a[0] - (w if way == 'RIGHT' else 0); T = p.M @ Matrix.Translation((x0, a[1], z)); bar(p.ink, 0, -.09 * cap, cap * .55, .09 * cap, m, T)
    for i in (0, 1): lens(p.ink, cap * (1.12 + .82 * i), 0, cap * .47, cap * .36, cap * .30, cap * .20, 0, 360, m, T, 18)
def marks(p, x, y, r, lo, hi, top=True, dots=True, cap=1.9, dy=54, dx=34):
    p.scale(x, y, r, n=9 if dots else 3, size=.42, span=300)
    if top: p.line((x, y - r * K - 1), (x, y - (r + 1.9) * K), w=.4)
    for s, t in ((-1, lo), (1, hi)):
        if t == '-oo': endless(p, x + s * (dx - 8), y + dy, cap, way='RIGHT' if s < 0 else 'LEFT')
        elif t: p.text(x + s * dx, y + dy, t, cap)
def band(p, x0, y0, x1, y1, body='', cap=3.0, pitch=1.13):
    """A field of fine printed dots, left open behind its word."""
    a, b = p.at(x0, y1), p.at(x1, y0); nx, ny = int((b[0] - a[0]) / pitch), int((b[1] - a[1]) / pitch); r = .17; mid = p.at((x0 + x1) / 2, (y0 + y1) / 2); half = len(body) * cap * .42 + .8
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = (a[0] + b[0]) / 2 + (i - nx / 2) * pitch, (a[1] + b[1]) / 2 + (j - ny / 2) * pitch
            if body and abs(x - mid[0]) < half and abs(y - mid[1]) < cap * .7: continue
            p.ink.face([p.M @ Vector((x + u * r, y + v * r, .035)) for u, v in ((-1, 0), (0, -1), (1, 0), (0, 1))], INK_GREY)
    if body: p.text((x0 + x1) / 2, (y0 + y1) / 2, body, cap)
def key(p, x0, y0, x1, y1, m, body, cap=2.6, h=2.4, r=.9, g=None):
    p.box(x0 - 3, y0 - 3, x1 + 3, y1 + 3, .02, .12, GAP, 1.1, .05); p.box(x0, y0, x1, y1, 0, h, m, r, .55, 3, g); body and p.text((x0 + x1) / 2, (y0 + y1) / 2, body, cap, INK_DARK, z=h + .03)
def outlined(p, L, x0, y0, x1, y1, m, body, cap=2.0):
    p.box(x0 - 3, y0 - 3, x1 + 3, y1 + 3, .02, .12, GAP, 1.1, .05); p.box(x0, y0, x1, y1, 0, 1.9, m, 1.1, .5, 3, L); p.box(x0 + 8, y0 + 7, x1 - 8, y1 - 7, 1.85, 2.0, GLOSS, .3, .05)
    rows = body.split('\n'); [p.text((x0 + x1) / 2, (y0 + y1) / 2 + (i - (len(rows) - 1) / 2) * 13, t, cap, INK, z=2.04) for i, t in enumerate(rows)]
def slide(p, x0, y0, x1, y1, at, wide=.34, frame=True):
    if frame: p.frame(x0, y0, x1, y1, .18, INK_GREY, .04, 1.6)
    q = 8 if frame else 0; p.box(x0 + q, y0 + q, x1 - q, y1 - q, .01, .05, GAP, .5, .01); a, b = x0 + q, x1 - q; w = (b - a) * wide; c = a + w / 2 + (b - a - w) * at; p.box(c - w / 2, y0 + q + 2, c + w / 2, y1 - q - 2, 0, 1.7, SOFTB, .4, .35); p.line((c, y0 + q + 8), (c, y1 - q - 8), w=.42, m=INK_GREY, z=1.74)
def usb(p, L, x0, y0, x1, y1):
    p.box(x0, y0, x1, y1, 0, .8, SOFTB, 1.2, .4); p.box(x0 + 9, y0 + 6, x1 - 9, y0 + 88, .8, 1.5, KNOB, .6, .3); L.fill(x0 + 9, y1 - 17, x1 - 9, y1 - 7, GREEN_L, .84, .3)
def selector(p, x, y, angle, stops):
    g = p.g; T = p.T(x, y) @ Matrix.Rotation(-math.radians(angle), 4, 'Z'); g.turned([(8.0, 0), (8.0, 2.2), (7.7, 3.2), (7.2, 3.6)], KNOB, T, 48, False, True); g.rings([(rrect(7.4, 14.2, 1.2, 3), 3.4), (rrect(6.4, 13.6, 1.0, 3), 13.0), (rrect(5.6, 12.8, .9, 3), 13.7)], KNOB, T, False); g.slab(1.0, 6.7, 13.65, 13.9, INK, T, .05, .05, 1, 0, 3.4, False); g.face([T @ Vector(q) for q in ((-.5, 7.6, 3.65), (-.5, 6.75, 13.88), (.5, 6.75, 13.88), (.5, 7.6, 3.65))], INK)
    for a in stops: u, v = math.sin(math.radians(a)), math.cos(math.radians(a)); meet(p.ink, u * 8.9, v * 8.9, u * 11.2, v * 11.2, .34, INK, .04, p.T(x, y))

def mixer(name, M):
    root = bpy.data.objects.new(name, None); COL.objects.link(root); p = Panel(K, O); g, k = p.g, p.ink; L = Panel(K, O); cues, fx = Geo(), Geo()
    w = 333; prof = fillet([(-198.2, -7.0, .5), (-192.6, -.1, .8), (-192, 0, .2), (197.6, 0, .9), (198.2, -1, .3), (198.2, -60, .1), (-198.2, -60, .1)], 2); g.rings([(prof, x) for x in (-w / 2, w / 2)], TOP, SIDEWAYS)
    p.box(296, 1236, 1115, 1944, -2, .22, PLATE, .6, .15); [p.line(*q, w=.14, m=INK_GREY, z=.24) for q in (((297, 1944), (297, 1237), (1114, 1237), (1114, 1944)),)]
    [screw(g, *p.at(x, y), 2.7, .24 if 297 < x < 1114 and y > 1240 else .02, slot=x * 1.7 + y) for x, y in ((34, 112), (497, 112), (1090, 112), (1566, 112), (34, 788), (34, 1392), (34, 1902), (268, 1902), (1141, 1902), (1566, 1902), (1566, 1246), (1566, 1494), (704, 870), (704, 1686), (323, 1266), (1085, 1266), (323, 1902), (1085, 1902))]
    player_word(k, 7.4, INK, p.T(793, 126, .05)); [p.line((x, 131), (x, 1855), w=1.0, m=m, z=.05) for x, m in ((284, INK), (1124, INK_GREY), (1275.5, INK))]
    for x in (497, 704, 910.5): [p.line((x, a), (x, b), w=.7, m=INK_GREY, z=.26 if a > 1236 else .05) for a, b in (((206, 846), (897, 1223)) if x == 704 else ((206, 1223),)) + ((1243, 1308), (1564, 1660 if x == 704 else 1726))]
    # left: computers, microphone, colour effects, headphones
    band(p, 24, 132, 275, 161, 'USB'); usb(p, L, 35, 186, 125, 306); usb(p, L, 174, 186, 264, 306); p.frame(139, 171, 160, 184, .3, INK, .04, .2); p.line((134, 188), (165, 188), w=.4); p.text(79, 323, 'A', 2.8); p.text(220, 323, 'B', 2.8); p.text(149, 355, 'MIDI', 1.9); p.text(149, 370, 'ON/OFF', 1.9)
    for x in (80, 218.5): outlined(p, L.g, x - 30, 342, x + 30, 382, GREEN_L, '-', 2.6)
    band(p, 24, 392, 275, 421, 'MIC'); p.text(149, 437, 'LEVEL', 2.3); p.line((117, 437), (91, 437), (91, 443), w=.18, m=INK_GREY); p.line((181, 437), (207, 437), (207, 443), w=.18, m=INK_GREY)
    for x, t, a in ((91, 'MIC 1', -150), (207, 'MIC 2', -150)): p.text(x, 455, t, 2.2); knob(g, *p.at(x, 507), 4.7, 14, GREY, 0, a, 14, .3, skirt=6.4, line_w=.8); marks(p, x, 507, 7.4, '-oo', '0', False, dy=39, dx=31, cap=1.8)
    for y, t in ((603, 'HI'), (686, 'LOW')): knob(g, *p.at(149, y), 4.7, 14, KNOB, 0, 0, 14, .3, skirt=6.4, line_w=.8); marks(p, 149, y, 7.4, '-12', '+12', dy=39, dx=37, cap=1.8); p.text(84 if t == 'LOW' else 91, y, t, 2.3)
    p.text(217, 645, 'EQ', 2.2); p.line((206, 603), (216, 603), (216, 631), w=.18, m=INK_GREY); p.line((206, 686), (216, 686), (216, 659), w=.18, m=INK_GREY)
    p.text(111, 746, 'OFF', 1.95); p.text(148, 746, 'ON', 1.95); p.text(207, 746, 'TALK OVER', 1.95); p.dot(254, 746, 1.4, M_OFF[2], .06, 20); p.line((111, 756), (111, 760), (130, 760), w=.18); p.line((149, 760), (254, 760), (254, 756), w=.18); [p.dot(x, 760, .5) for x in (135, 149, 163)]; slide(p, 100, 770, 200, 806, .0, .42, False)
    p.box(100, 833, 200, 855, 0, .9, real('djm_fxoff', (.018, .035, .085), .35, smudge=.05), .3, .2); p.text(149, 844, 'BEAT FX', 2.2, INK_DARK, z=.95)
    band(p, 24, 900, 275, 1224); p.fill(92, 979, 207, 1001, TOP, .045); p.text(149, 990, 'SOUND COLOR FX', 2.9)
    for i, t in enumerate(('SPACE', 'DUB\nECHO', 'SWEEP', 'NOISE', 'CRUSH', 'FILTER')): x, y = 68 + 81.5 * (i % 3), 941 + 97.5 * (i // 3); outlined(p, L.g, x - 29, y - 22, x + 29, y + 22, WHITE_L if t == 'FILTER' else SKIRT_W, t, 1.75)
    p.fill(97, 1085, 201, 1107, TOP, .045); p.text(149, 1096, 'PARAMETER', 2.4); knob(g, *p.at(149, 1159), 6.9, 14, KNOB, 0, 0, 14, .5, skirt=7.2, cap=DARKM, line_w=.9); marks(p, 149, 1159, 9.4, 'MIN', 'MAX', dy=47, dx=44, cap=1.9)
    band(p, 24, 1233, 275, 1261, 'LINK'); key(p, 98, 1265 + 3, 202, 1312, CUE_K, 'CUE', g=cues); band(p, 24, 1322, 275, 1350, 'HEADPHONES', 2.9); p.text(93, 1365, 'MONO SPLIT', 1.9); p.text(192, 1365, 'STEREO', 1.9); p.dot(140, 1367, .5); p.dot(159, 1367, .5); slide(p, 117, 1376, 183, 1409, 1, .5, False)
    for y, t, a, lo, hi, tp in ((1507, 'MIXING', 25, 'CUE', 'MASTER', True), (1645, 'LEVEL', -40, '-oo', '0', False)): p.text(149, y - 60, t, 2.4); knob(g, *p.at(149, y), 5.7, 15, KNOB, 0, a, 14, .4, skirt=7.9, line_w=.95); marks(p, 149, y, 9.4, lo, hi, tp, dx=44 if t == 'MIXING' else 34, cap=2.0)
    p.text(149, 1739, 'PHONES', 2.4); p.turned(149, 1793, [(4.8, 0), (4.8, 1.2), (3.2, 1.5), (1.9, 1.2), (1.8, -4)], SOFTB, 40); p.dot(149, 1793, 1.8, GAP, .3, 20); p.turned(149, 1880, [(5.1, 0), (5.1, .9), (4.7, 1.3), (3.4, 1.2), (3.2, -6)], BRASS, 40); p.dot(149, 1880, 3.25, GAP, .1, 24)
    # four channels
    level = (11, 0, 10, 9)
    for i, x in enumerate(CH):
        on = i in (0, 2); selector(p, x, 230, (-14, 45, 45, -14)[i], (-75, -45, -14, 14, 45, 78)); y = 167; p.frame(x - 76, 162, x - 61, 172, .25, INK, .04, .2); p.line((x - 78, 175), (x - 59, 175), w=.3); p.text(x - 21, y, 'DIGITAL', 1.95); p.text(x + 28, y, 'LINE', 1.95); p.text(x - 82, 188, 'A', 1.95); p.text(x - 54, 188, 'B', 1.95); p.line((x - 82, 197), (x - 82, 208), (x - 47, 218), w=.2); p.text(x + 69, 188, 'PHONO', 1.95); p.text(x + 72, 208, 'RETURN', 1.85, font='condensed'); p.text(x + 82, 222, 'AUX', 1.85, font='condensed'); p.text(x + 71, 266, str(i + 1), 9.2, font='condensed')
        p.box(x - 95, 304, x - 36, 324, 0, .35, GLOSS, .4, .1); p.text(x - 65, 314, 'CLIP', 2.0, real('clip_off', (.16, .02, .02), .5, smudge=0), z=.38); p.text(x, 313, 'TRIM', 2.4); p.text(x + 59, 312, ('DECK 3/C', 'DECK 1/A', 'DECK 2/B', 'DECK 4/D')[i], 1.95, INK_GREY, font='condensed')
        knob(g, *p.at(x, 370), 4.8, 15, GREY, 0, (0, -8, 5, 0)[i], 16, .35, skirt=6.8, line_w=.9); marks(p, x, 370, 8.2, '-oo', '+9', False, dy=43, dx=34, cap=1.9)
        for y, t, a in ((512, 'HI', (0, 0, -12, 0)[i]), (658, 'MID', (0, 0, 0, 8)[i]), (805, 'LOW', (-70, 0, 0, 0)[i])):
            p.text(x, y - 63, t, 2.4); knob(g, *p.at(x, y), 6.6, 17, KNOB, 0, a, 14, .5, skirt=7.9, skirt_m=SKIRT_W, line_w=1.0, cap=CROWN); marks(p, x, y, 9.5, '', '+6', dx=34, cap=1.9); p.text(x - 24, y + 54, '-26/', 1.9, align='RIGHT'); p.fill(x - 23, y + 47, x + 3, y + 61, INK, .05, .3); endless(p, x - 20, y + 54, 1.6, INK_DARK, z=.08)
        p.line((x + 64, 512), (x + 78, 512), (x + 78, 636), w=.2, m=INK_GREY); p.line((x + 78, 682), (x + 78, 805), (x + 64, 805), w=.2, m=INK_GREY); p.text(x + 78, 649, 'EQ/', 2.1); p.fill(x + 63, 659, x + 93, 675, INK, .05, .3); p.text(x + 78, 667, 'ISO', 2.0, INK_DARK, z=.08)
        meters(p, root, name, str(i + 1), x - 87.5, level[i], [str(v) if v >= 0 else '-' + str(-v) for v in range(12, -31, -3)], x - 82, (1, 4)); p.text(x - 65, 847, 'dB', 1.9, INK_GREY, font='condensed')
        band(p, x - 102, 900, x + 96, 1072); p.fill(x - 33, 908, x + 33, 930, TOP, .045); p.text(x, 919, 'COLOR', 2.4); p.fill(x - 62, 928, x + 62, 1048, TOP, .045, 2); [p.ring(x, 990, 11.9, 11.4, INK, .06, 30, *q) for q in ((93, 240), (87, -60))]; knob(g, *p.at(x, 990), 8.6, 16, DARKM, 0, (0, 0, 35, 0)[i], 14, .8, cap=SPUN, line_w=1.2); [(p.fill(x + a - 17, 1041, x + a + 17, 1060, TOP, .045), p.text(x + a, 1050, t, 2.0)) for a, t in ((-51, 'LOW'), (47, 'HI'))]
        key(p, x - 51, 1091, x + 52, 1138, CUE_K if on else real('djm_cueoff', (.23, .075, .022), .36, smudge=.06), 'CUE', g=cues if on else None); key(p, x - 49, 1176, x + 50, 1198, FX_K if i == 0 else real('djm_fxoff', (.018, .035, .085), .35, smudge=.05), 'BEAT FX', 2.2, 1.2, .3, fx if i == 0 else None)
        p.box(x - 7, 1313, x + 8, 1560, .2, .26, GAP, .3, .01)
        for j in range(11): y = 1331 + j * 21.1; [p.line((x + a, y), (x + b, y), w=.42 if j in (0, 10) else .28, m=INK if j in (0, 10) else INK_GREY, z=.26) for a, b in ((-67, -8), (9, 67))]; i < 3 and p.text(x + 103, y, str(10 - j), 2.1, z=.26)
        cap(name + f'_fader_{i + 1}', root, p.T(x + .5, 1331 + (.8, 10, 1.6, 9.4)[i] * 21.1), 0)
        p.text(x - 37, 1640, 'A', 2.1, z=.26); p.text(x, 1640, 'THRU', 2.1, z=.26); p.text(x + 35, 1640, 'B', 2.1, z=.26); [p.dot(x + a, 1655, .5, z=.26) for a in (-14, 0, 14)]; p.line((x - 37, 1650), (x - 37, 1655), (x - 21, 1655), w=.18, z=.26); p.line((x + 36, 1650), (x + 36, 1655), (x + 21, 1655), w=.18, z=.26); q = Panel(K, O, Matrix.Translation((0, 0, .22))); slide(q, x - 39, 1662, x + 39, 1711, .5); join(g, q.g); join(k, q.ink)
    p.text(704, 1752, 'CROSS FADER ASSIGN', 2.4, z=.26); p.line((355, 1742), (355, 1752), (595, 1752), w=.18, m=INK_GREY, z=.26); p.line((1052, 1742), (1052, 1752), (812, 1752), w=.18, m=INK_GREY, z=.26); p.text(655, 1782, 'MAGVEL', 2.5, font='expanded', z=.26); p.text(757, 1782, 'FADER', 2.5, font='expanded', z=.26)
    p.box(576, 1859, 833, 1873, .2, .26, GAP, .3, .01); [p.line((595 + j * 21.6, a), (595 + j * 21.6, b), w=.42 if j in (0, 5, 10) else .26, m=INK if j in (0, 5, 10) else INK_GREY, z=.26) for j in range(11) for a, b in ((1807, 1858), (1874, 1922))]; cap(name + '_cross', root, p.T(704, 1866), 90)
    p.text(518, 1865, 'A', 3.9, z=.26); p.line((502, 1856), (496, 1865), (502, 1874), w=.5, z=.26); p.text(890, 1865, 'B', 3.9, z=.26); p.line((906, 1856), (912, 1865), (906, 1874), w=.5, z=.26)
    # master
    x = 1206; band(p, 1132, 131, 1267, 159, 'MASTER', 2.7); p.text(x, 170, 'LEVEL', 2.4); p.box(1177, 304, 1234, 324, 0, .35, GLOSS, .4, .1); p.text(x, 314, 'CLIP', 2.0, real('clip_off', (.16, .02, .02), .5, smudge=0), z=.38)
    for y, a, lo, hi, tp in ((230, 20, '-oo', '0', False), (990, 0, 'L', 'R', True), (1314, -30, '-oo', '0', False)): knob(g, *p.at(x, y), 6.6, 16, KNOB, 0, a, 14, .5, skirt=7.9, cap=CROWN); marks(p, x, y, 9.5, lo, hi, tp, dx=34)
    p.ring(x, 230, 11.0, 10.6, INK, .05, 12, -26, 26); names = [str(v) if v >= 0 else '- ' + str(-v) for v in range(15, -28, -3)]; meters(p, root, name, 'L', 1170, 10, names, 1206, (2, 4), True); meters(p, root, name, 'R', 1242, 11, None, 0, (2, 4)); [p.text(a, 859, t, 2.0) for a, t in ((1170, 'L'), (1205, 'dB'), (1242, 'R'))]
    p.text(x, 927, 'BALANCE', 2.4); key(p, 1155, 1091, 1258, 1138, real('djm_cueoff', (.23, .075, .022), .36, smudge=.06), 'CUE'); key(p, 1157, 1176, 1255, 1198, real('djm_fxoff', (.018, .035, .085), .35, smudge=.05), 'BEAT FX', 2.2, 1.2, .3); [p.line((1134, y), (1265, y), w=.2, m=INK_GREY) for y in (1233, 1384)]; p.text(1200, 1251, 'BOOTH MONITOR', 2.35)
    p.text(x, 1403, 'EQ CURVE', 2.4); p.fill(1134, 1416, 1206, 1429, INK, .05, .2); p.text(1170, 1422.5, 'ISOLATOR', 1.9, INK_DARK, z=.08); p.text(1227, 1422, 'EQ', 1.9); p.dot(1196, 1435, .5); p.dot(1215, 1435, .5); slide(p, 1167, 1441, 1244, 1489, .9); p.text(x, 1514, 'CH FADER', 2.4); slide(p, 1167, 1551, 1244, 1600, .5); p.text(x, 1623, 'CROSS FADER', 2.4); slide(p, 1167, 1662, 1244, 1711, .5)
    for a, s in ((1146, ((0, 0), (.45, .15), (.8, .5), (1, 1), (1, 0))), (1187, ((0, 0), (1, 1), (1, 0))), (1230, ((0, 0), (.2, .9), (.35, 1), (1, 1), (1, 0)))): k.face([p.T(a + 31 * u, 1543 - 16 * v, .05) @ Vector() for u, v in reversed(s)], INK)
    for a, s in ((1147, (((0, 0), (8, 16), (20, 16), (28, 0)), ((0, 16), (28, 16)))), (1190, (((0, 0), (7, 10), (14, 14), (21, 15), (28, 16)), ((28, 0), (21, 10), (14, 14), (7, 15), (0, 16)))), (1234, (((0, 0), (28, 16)), ((28, 0), (0, 16)), ((0, 16), (28, 16))))): [p.line(*[(a + u, 1653 - v) for u, v in q], w=.28) for q in s]
    # right: the beat effects
    x = 1430; p.text(1414, 98, 'POWER', 2.4); p.line((1448, 98), (1456, 98), (1456, 81), w=.25); band(p, 1285, 131, 1568, 154, 'SEND/RETURN', 2.5); p.text(1327, 172, '1/4" JACK', 1.9); p.text(1398, 172, 'USB', 1.9); p.dot(1364, 173, .5); p.dot(1378, 173, .5); slide(p, 1338, 182, 1406, 218, .9, .45, False); p.line((1413, 200), (1453, 200), w=.2); p.text(1370, 231, 'RETURN TYPE', 1.9); p.text(1338, 244, 'AUX', 1.9); p.text(1410, 244, 'INSERT', 1.9); p.dot(1364, 245, .5); p.dot(1378, 245, .5); slide(p, 1338, 254, 1406, 290, .9, .45, False); usb(p, L, 1462, 162, 1565, 288)
    p.text(1371, 313, 'LEVEL', 2.4); p.text(1513, 313, 'ON/OFF', 2.4); knob(g, *p.at(1372, 382), 6.6, 16, KNOB, 0, 0, 14, .5, skirt=7.9, cap=CROWN); marks(p, 1372, 382, 9.5, 'MIN', 'MAX', dy=48, dx=46)
    for y, m in ((382, real('djm_onoff', (.022, .05, .13), .28, smudge=.06)), (1840, ONOFF)):
        c = 1514 if y < 1000 else 1429; p.turned(c, y, [(11.6, 0), (11.6, 1.2), (11.2, 1.7), (9.2, 1.6), (9.0, .6)], SOFTB, 64); (L.g if y > 1000 else g).turned([(8.8, .4), (8.7, 2.6), (8.0, 3.5), (5, 3.9), (.01, 4.0)], m, p.T(c, y), 56, False, False)
    band(p, 1291, 444, 1567, 462, 'BEAT FX', 2.1); p.box(1291, 465, 1567, 1060, 0, .5, GLOSS, .4, .15); s = Panel(K, O, Matrix.Translation((0, 0, .52)))
    p.box(1345, 506, 1514, 567, .45, .53, PANE, .3, .01); p.box(1345, 579, 1514, 641, .45, .53, PANE, .3, .01); s.text(1350, 521, 'ECHO', 4.6, OLED, 'LEFT'); s.frame(1354, 540, 1396, 550, .16, OLED, .05, .4); s.text(1375, 545, 'AUTO', 1.35, OLED); s.text(1376, 558, 'QUANTIZE', 1.35, OLED); s.text(1441, 551, '128.0', 4.0, OLED); s.text(1490, 555, 'BPM', 2.0, OLED)
    for i, t in enumerate(('1/2', '3/4', '1')): c = 1380 + i * 50; (s.fill(c - 24, 585, c + 24, 607, OLED, .05, .1) if i == 1 else None); s.text(c, 596, t, 3.2, PANE if i == 1 else OLED, z=.08)
    [s.line((1350, y), (1508, y), w=.15, m=OLED) for y in (583, 609)]; s.text(1429, 617, 'BEAT', 1.3, OLED); s.line((1350, 633), (1508, 633), w=.12, m=OLED); s.fill(1350, 629, 1390, 633, OLED); put(name + '_display', s.ink, Matrix(), root)
    p.text(1430, 689, 'X-PAD', 2.4, z=.54); p.box(1300, 712, 1560, 866, .4, 1.3, SOFTB, .5, .5); p.box(1312, 724, 1548, 852, 1.2, 1.36, GLOSS, .4, .05); q = Panel(K, O, Matrix.Translation((0, 0, 1.36)))
    for i, t in enumerate(('1/16', '1/8', '1/4', '1/2', '3/4', '1', '2', '4')): c, y = 1335 + 62.5 * (i % 4), 752 + 71 * (i // 4); q.text(c, y, t, 3.0); [q.line((c - 26, y + b), (c + 26, y + b), w=.12, m=INK_GREY) for b in (-21, 21)]; [q.line((c + a, y - 21), (c + a, y + 21), w=.12, m=INK_GREY) for a in (-26, 26)]
    q.fill(1322, 784, 1538, 791, INK_GREY); [q.line((c - s_ * -6, 780), (c, 787.5), (c - s_ * -6, 795), w=.4) for c, s_ in ((1309 + 5, 1), (1551 - 5, -1))]; join(k, q.ink)
    for a, b, s_ in ((1308, 1390, -1), (1475, 1553, 1)): p.box(a, 893, b, 930, .4, 2.2, SOFTB, .6, .4); p.tri((a + b) / 2, 911, 3.4, 3.0, INK, s_, 2.24); p.frame(a - 5, 888, b + 5, 935, .14, INK_GREY, .54, 1.2)
    p.text(1429, 911, 'BEAT', 2.5, z=.54); [p.line((1397, y), (1462, y), w=.2, z=.54) for y in (895, 927)]; p.text(1337, 958, 'AUTO', 2.1, z=.54); p.text(1337, 973, '/TAP', 2.1, z=.54); p.text(1522, 958, 'QUANTIZE', 2.1, z=.54); p.text(1522, 973, 'UTILITY', 2.0, INK_GREY, z=.54); round_button(p, 1337, 1007, 3.5, h=2.0, collar=4.7); round_button(p, 1522, 1007, 3.5, RED_L, 2.0, 4.7); p.fill(1495, 1035, 1552, 1051, INK_GREY, .54, .2); p.text(1523, 1043, 'WAKE UP', 1.9, INK_DARK, z=.57)
    p.turned(1430, 995, [(9.1, .4), (9.1, 1.6), (8.2, 2.1), (7.0, 1.6)], SOFTB, 56); p.turned(1430, 995, [(6.9, 1.2), (6.8, 2.6), (6.3, 3.0)], GLOSS, 48); r = Geo(); lens(r, 0, 0, 6.3, 6.3, 5.7, 5.7, 0, 360, PLAY_L, Matrix.Translation((0, 0, 3.05)), 56); r.add(text('TAP', 2.5), PLAY_L, Matrix.Translation((0, -1.25, 3.05))); put(name + '_tap_ring', r, p.T(1430, 995), root)
    p.text(1427, 1077, 'FX FREQUENCY', 2.4)
    for a, t in ((1335, 'LOW'), (1429, 'MID'), (1522, 'HI')): outlined(p, fx, a - 34, 1092, a + 34, 1137, FX_K, t, 2.4)
    arms = [-140 + i * 280 / 13 for i in range(14)]; selector(p, 1430, 1242, -122, [-144 + i * 288 / 13 for i in range(14)][:0] + [-147, -122, -98, -80, -58, -36, -11, 12, 36, 58, 80, 98, 122, 147])
    for y, a, b in ((1174, 'FILTER', 'FLANGER'), (1191, 'TRANS', 'PHASER'), (1210, 'REVERB', 'PITCH'), (1229, 'SPIRAL', 'SLIP ROLL'), (1250, 'PING PONG', 'ROLL'), (1269, 'ECHO', 'VINYL BRAKE'), (1288, 'DELAY', 'HELIX')): d = {1174: 9, 1191: 31, 1210: 46, 1229: 52, 1250: 52, 1269: 47, 1288: 33}[y]; p.text(1430 - d, y, a, 1.95, align='RIGHT', font='condensed' if y != 1174 else 'text'); p.text(1430 + d - (y == 1174) * 7, y, b, 1.95, align='LEFT', font='condensed' if y != 1174 else 'text')
    selector(p, 1430, 1377, -36, (-100, -80, -58, -36, -11, 12, 36, 58)); [p.text(a, y, t, 2.0) for a, y, t in ((1395, 1327, '1'), (1417, 1319, '2'), (1440, 1319, '3'), (1460, 1327, '4'), (1370, 1345, 'MIC'), (1368, 1368, 'A'), (1368, 1387, 'B'))]; p.text(1478, 1345, 'MASTER', 2.0, align='LEFT'); p.text(1337, 1369, 'CROSS', 1.9, font='condensed'); p.text(1337, 1384, 'FADER', 1.9, font='condensed')
    p.text(1430, 1462, 'TIME', 2.5); knob(g, *p.at(1430, 1520), 6.0, 16, KNOB, 0, 0, 14, .5, skirt=7.9, cap=CROWN, line=None); p.text(1430, 1622, 'LEVEL/DEPTH', 2.4); knob(g, *p.at(1430, 1686), 6.0, 16, KNOB, 0, -20, 14, .5, skirt=7.9, cap=CROWN); marks(p, 1430, 1686, 9.5, 'MIN', 'MAX', dx=42); p.text(1429, 1771, 'ON/OFF', 2.5); p.text(1244, 1925, 'PROFESSIONAL MIXER', 2.1); p.text(1427, 1921, 'DJM-900NXS2', 4.0)
    put(name + '_body', p.g, Matrix(), root); put(name + '_print', p.ink, Matrix(), root); put(name + '_lamps', L.g, Matrix(), root); put(name + '_lights', L.ink, Matrix(), root); put(name + '_cues', cues, Matrix(), root); put(name + '_fx', fx, Matrix(), root); root.matrix_world = M; return root

def meters(p, root, name, tag, x, on, names, lx, reds, wide=False):
    """on: how many of the 15 lamps burn, counted from the bottom."""
    p.box(x - 8, 361, x + 8, 842, 0, .3, SOFTB, 1.4, .15); s = Panel(K, O)
    for i in range(15):
        y = 383 + i * 31.1; c = 2 if i < reds[0] else 1 if i < reds[0] + reds[1] else 0; s.fill(x - 4.7, y - 11, x + 4.7, y + 11, (M_G, M_A, M_R)[c] if 15 - i <= on else M_OFF[c], .33, .9)
        if names: p.text(lx + 5 if not wide else lx, y, names[i], 1.75 if not wide else 2.0, INK_GREY if not wide else INK, 'LEFT' if not wide else 'CENTER')
    put(f'{name}_meter_{tag}', s.ink, Matrix(), root)

def cap(name, root, T, turn):
    """A fader's cap: two slopes that meet in a white line."""
    g = Geo(); S = SIDEWAYS; prof = fillet([(-4.6, 3.0, .2), (-3.9, 10.2, .7), (-.9, 8.9, .5), (.9, 8.9, .5), (3.9, 10.2, .7), (4.6, 3.0, .2)], 2); g.rings([(prof, x) for x in (-9.6, 9.6)], KNOB, S); g.slab(19.4, 1.5, 8.7, 9.15, INK, Matrix(), .1, .05, 1); [g.face([Vector((s * 9.66, y, z)) for y, z in ((-.7 * s, 3.2), (.7 * s, 3.2), (.7 * s, 9.1), (-.7 * s, 9.1))], INK) for s in (-1, 1)]; g.slab(4.5, 1.4, 0, 3.2, DARKM, Matrix(), .1, .05, 1)
    o = put(name, g, T, root); o.rotation_euler.z = math.radians(turn); return o

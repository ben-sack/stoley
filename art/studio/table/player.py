"""Pioneer DJ CDJ-2000NXS2, 320 x 414.4 mm, drawn from the maker's plan and side views (looked at, nothing copied from a file). Origin: middle of the panel, on its surface; the body hangs below, front to -Y.

  player(name, M, title, number, remain, seed)       everything under the empty `name`
Parts that shall move or light later, each with its own origin or material: <name>_jog (turns about its Z), <name>_jogdisplay, <name>_wave (runs along X), <name>_overview, <name>_screen,
<name>_cue_ring, <name>_play_ring, <name>_jog_ring, <name>_buttons (lights), <name>_tempo (runs along Y, +-50 mm)."""
from .tools import *

K, O = 4.75, (760, 1025.5)
SIDE = real('cdj_side', (.022, .0225, .024), .46, grain=.35, bump=.16, smudge=.07, dust=.035)
FACE_ = real('cdj_face', (.0085, .0085, .009), .30, 0, brush=1, bump=.10, smudge=.10, dust=.035, coat=.25)
GLOSS = real('cdj_gloss', (.006, .006, .0065), .16, smudge=.09, dust=.03)
SOFTB = real('cdj_soft', (.017, .017, .018), .52, smudge=.10, dust=.02)
RIM = real('cdj_rim', (.020, .0205, .022), .47, smudge=.11, dust=.03)
DARKM = real('cdj_darkmetal', (.11, .11, .115), .30, 1, smudge=.06)
SPUN = real('cdj_spun', (.72, .72, .72), .40, .82, spin=.75, smudge=.05)
SPUN_D = real('cdj_spun_dark', (.070, .070, .073), .26, 1, spin=.8, smudge=.05)
CHROME_ = real('cdj_chrome', (.72, .72, .73), .14, 1, smudge=.04)
DISC = real('cdj_disc', (.0095, .0095, .010), .33, smudge=.12, dust=.035)
PANE = real('cdj_pane', (.0025, .0025, .003), .07, smudge=.05, dust=.02)
RUBBER_ = real('cdj_rubber', (.024, .024, .025), .60, smudge=.10, dust=.03)
WHITE_L, GREEN_L, BLUE_L, RED_L, AMBER_L = (lit(n, c, s) for n, c, s in (('white', (.80, .90, 1), .9), ('green', (.34, .95, 0), .55), ('blue', (0, .12, 1), 1.1), ('red', (1, .004, .002), .9), ('amber', (1, .20, 0), .8)))
CUE_L, PLAY_L, CYAN_L, YELLOW_L, JOG_L = lit('cue', (1, .13, 0), 1.0), lit('play', (0, 1, .02), .75), lit('cyan', (0, .62, 1), .7), lit('yellow', (.95, .72, 0), .55), lit('jog', (.80, .90, 1), .8)
T_W, T_G, T_B = lit('t_white', (.90, .93, .95), 1.0), lit('t_grey', (.42, .46, .50), .7), lit('t_bar', (.012, .05, .26), .9)
WAVES = [lit(f'wave_{i}', c, s) for i, (c, s) in enumerate((((0, .05, .55), 1.0), ((0, .20, .95), 1.1), ((.22, .66, 1), 1.1)))]

def lamp(p, x0, y0, x1, y1, body, m, tm=None, cap=1.9, h=1.5, w=.62):
    """A push button whose edge is lit; its word glows with it."""
    p.box(x0 - 4, y0 - 4, x1 + 4, y1 + 4, .02, .12, GAP, .7, .05); p.box(x0, y0, x1, y1, 0, h, SOFTB, .7, .3); p.frame(x0 + 1.5, y0 + 1.5, x1 - 1.5, y1 - 1.5, w, m, h + .03, .5)
    if body: p.text((x0 + x1) / 2, (y0 + y1) / 2, body, cap, tm or m, z=h + .04)

def round_button(p, x, y, r, m=None, h=1.4, collar=None, dome=GLOSS, lamp_r=0):
    if collar: p.turned(x, y, [(collar, 0), (collar, .7), (collar - .5, 1.0), (r + .35, 1.0), (r + .30, .1)], SOFTB, 40)
    p.turned(x, y, [(r + .25, .05), (r, .05), (r, h - .5), (r - .4, h - .1), (r * .5, h + .1)], dome, 32)
    if m: p.dot(x, y, lamp_r or r * .3, m, h + .16, 20)

def heights(ring):
    """The rim of the jog wheel: a slope with 24 hollows for the finger tips and a pair of small ones between each two."""
    g, k, n, rows = Geo(), 0, 24 * 14, 15; j = g.slot(RIM)
    for a in range(rows + 1):
        r = 103.6 - (103.6 - 84.6) * a / rows; z = 4.2 + 7.0 * min(1, (103.6 - r) / 17.5) ** .8
        for i in range(n):
            t = 2 * math.pi * i / n; d = 0
            for q in (round(t / (math.pi / 12)) * math.pi / 12,): e = math.hypot(r - 94.2, 94.2 * (t - q)) / 8.7; d = 2.1 * (1 - e * e) ** .8 if e < 1 else 0
            for s in (-1, 1):
                u = (math.floor(t / (math.pi / 12)) + .5) * math.pi / 12; e = math.hypot(r - 94.2 - s * 5.2, 94.2 * (t - u)) / 1.9; d = max(d, .6 * (1 - e * e)) if e < 1 else d
            g.v.append(Vector((r * math.cos(t), r * math.sin(t), z - d)))
    for a in range(rows):
        for i in range(n): q = (i + 1) % n; g.f.append([a * n + i, a * n + q, (a + 1) * n + q, (a + 1) * n + i]); g.m.append(j)
    return g

def beats(seed, n, dense):
    """Loudness of a house track, one value per bar of the drawing: a kick on every beat, quieter between, breaks where the kick is gone."""
    r = np.random.default_rng(seed); a = []
    for i in range(n):
        q = (i / dense) % 1; kick = math.exp(-q * 5.2); off = .55 * math.exp(-((q - .5) / .10) ** 2); a.append(min(1, (.82 * kick + off) * r.uniform(.72, 1) + r.uniform(.05, .20)))
    return a

def screen(name, p, root, title, number, remain, seed):
    """Our own drawing of a deck at work: title, running waveform, time, tempo, the whole track."""
    s = Geo(); z = .02; X0, X1 = 412, 1107; p.fill(X0, 193, X1, 219, T_B, z, .1, s); p.text(X0 + 34, 206, title, 3.1, T_W, 'LEFT', z=z + .02, g=s); p.tri(X0 + 16, 206, 2.4, 3.0, T_W, 1, z + .02, s); p.text(X1 - 10, 206, 'STOLEY', 2.3, T_W, 'RIGHT', z=z + .02, g=s)
    p.text(430, 248, 'BEAT', 1.7, T_G, 'LEFT', z=z, g=s)
    for i in range(4): p.fill(490 + i * 34, 240, 518 + i * 34, 256, AMBER_L if i == 1 else T_G, z, .2, s)
    p.text(1100, 248, 'QUANTIZE', 1.7, RED_L, 'RIGHT', z=z, g=s)
    put(name + '_screen', s, Matrix(), root); s = Geo(); mid = 345; cx = 759.5
    w = Geo(); H = beats(seed, 232, 20)
    for i, h in enumerate(H):
        x = X0 + 1.5 + i * 3.0; k = 2 if h > .72 else 1 if h > .34 else 0; p.fill(x, mid - 40 * h, x + 1.9, mid + 40 * h, WAVES[k], z, .02, w)
        if k == 2: p.fill(x, mid - 15 * h, x + 1.9, mid + 15 * h, T_W, z + .01, .02, w)
    for i in range(0, 12): p.fill(X0 + i * 60, 291, X0 + 2 + i * 60, 299 if i % 4 else 304, RED_L if i % 4 == 0 else T_G, z, .01, w); p.fill(X0 + i * 60, 392 if i % 4 else 387, X0 + 2 + i * 60, 400, RED_L if i % 4 == 0 else T_G, z, .01, w)
    put(name + '_wave', w, Matrix(), root); s = Geo(); p.fill(cx - 1.4, 283, cx + 1.4, 407, T_W, z + .03, .05, s)
    p.line((X0, 424), (X1, 424), w=.25, m=T_G, z=z, g=s); p.frame(413, 432, 473, 481, .28, T_W, z, .3, g=s); p.text(443, 443, 'PLAYER', 1.55, T_W, z=z, g=s); p.text(443, 464, str(number), 4.0, T_W, z=z, g=s)
    p.text(491, 440, 'TRACK', 1.55, T_W, 'LEFT', z=z, g=s); p.text(489, 467, f'{number:02d}', 5.0, T_W, 'LEFT', z=z, g=s); p.text(655, 440, 'REMAIN', 1.55, T_W, 'LEFT', z=z, g=s); p.text(653, 467, remain, 5.6, T_W, 'LEFT', z=z, g=s, track=1.0)
    p.text(870, 440, 'TEMPO', 1.55, T_W, 'LEFT', z=z, g=s); p.text(996, 467, '+0.00', 4.6, T_W, 'RIGHT', z=z, g=s); p.frame(1013, 432, 1107, 481, .28, T_W, z, .3, g=s); p.text(1100, 453, '128.0', 4.9, T_W, 'RIGHT', z=z, g=s); p.text(1100, 474, 'BPM', 1.5, T_W, 'RIGHT', z=z, g=s)
    p.frame(562, 446, 627, 460, .25, T_W, z, .3, g=s); p.text(594, 453, 'HOT CUE', 1.35, T_W, z=z, g=s); p.frame(562, 467, 627, 481, .25, RED_L, z, .3, g=s); p.text(594, 474, 'A.CUE', 1.35, RED_L, z=z, g=s)
    p.text(413, 510, 'LOOP', 1.55, AMBER_L, 'LEFT', z=z, g=s); p.frame(413, 534, 473, 558, .28, AMBER_L, z, .3, g=s); p.text(443, 546, '4', 2.6, AMBER_L, z=z, g=s); p.frame(1046, 534, 1107, 558, .28, T_W, z, .3, g=s); p.text(1076, 546, '\u00b110', 2.3, T_W, z=z, g=s); p.text(1107, 510, 'RANGE', 1.55, T_W, 'RIGHT', z=z, g=s)
    r = np.random.default_rng(seed + 5); v = Geo(); full = []
    for i in range(180): q = i / 180; loud = .25 if q < .07 or q > .95 else .38 if .42 < q < .52 or .24 < q < .28 else .85; full.append(loud * r.uniform(.72, 1.05)); p.fill(487 + i * 3.03, 531 - 33 * full[-1], 489.2 + i * 3.03, 531, WAVES[1 if loud > .6 else 0], z, .01, v)
    for x, m in ((520, GREEN_L), (640, CYAN_L), (832, CYAN_L), (932, YELLOW_L)): p.tri(x, 493, 1.4, 1.5, m, 1, z + .02, v)
    done = .18 + .11 * number; p.fill(487, 535, 487 + 545 * done, 538, T_W, z, .02, v); p.fill(487 + 545 * done, 493, 489.5 + 545 * done, 541, T_W, z + .03, .02, v); p.frame(487, 545, 1032, 558, .2, T_G, z, .5, g=v); put(name + '_overview', v, Matrix(), root); put(name + '_readout', s, Matrix(), root)

def player(name, M, title, number=1, remain='03:42.6', seed=1, angle=20):
    root = bpy.data.objects.new(name, None); COL.objects.link(root); p = Panel(K, O); g, k = p.g, p.ink; L = Panel(K, O)                    # L: what is lit
    # the shell: two dark wings with the glossy middle between them, a chamfer along the front, the slot for the disc under a hollow in it
    prof = lambda front: [(-198 + front, -.9), (-197.1 + front, 0), (197.2, 0), (198, -.8), (198, -60), (-198, -60), (-198, -7.5)]
    for a, b in ((0, 211.5), (1308.5, 1520)): u, v = p.at(a, 0)[0], p.at(b, 0)[0]; g.rings([([(y * 1, z) for y, z in fillet([(q[0], q[1], .8) for q in prof(5.8)], 2)], x) for x in (u, v)], SIDE, SIDEWAYS)
    u, v = p.at(213, 0)[0], p.at(1307, 0)[0]; g.rings([([(-190, -.2), (77.4, -.2), (77.4, -30), (-190, -30)], x) for x in (u, v)], FACE_, SIDEWAYS)
    for a, b in ((213, 335), (1185, 1307)): g.rings([([(-198, -7.5), (-191.2, -.2), (-189.8, -.2), (-189.8, -60), (-198, -60)], p.at(x, 0)[0]) for x in (a, b)], SIDE, SIDEWAYS)
    for a, b, s in ((335, 362, 1), (1185, 1158, -1)): x0, x1 = p.at(a, 0)[0], p.at(b, 0)[0]; F_ = [(x0, -198, -7.5), (x1, -193, -7.5), (x1, -190, -.2), (x0, -191.2, -.2)]; g.face([Vector(q) for q in (F_ if s > 0 else F_[::-1])], SIDE)
    p.box(362, 1928, 1158, 1950, -30, -7.5, GAP, .1, .05); p.box(335, 1945, 1185, 1966, -40, -16, SOFTB, .3, .2)
    player_word(k, 8.7, INK, p.T(765, 1874, -.16)); p.text(1408, 1889, 'MULTI PLAYER', 2.1); p.text(1408, 1911, 'CDJ-2000NXS2', 4.0)
    # the display housing, tilted to the player
    tilt = math.radians(10.55); q_ = 1 / math.cos(tilt); H = Matrix.Translation((0, (O[1] - 612) / K, 3.2)) @ Matrix.Rotation(tilt, 4, 'X'); d = Panel(K, (760, 612), H, q_); w0, w1 = d.at(214, 0)[0], d.at(1306, 0)[0]; top = d.at(0, 40)[1]
    d.g.rings([(fillet([(y, z, r) for y, z, r in ((-7.8, -3.0, .4), (-6.6, -1.2, .5), (0, -.25, .3), (.3, 0, .3), (top, 0, .6), (top + 5.6, -9.5, .8), (top + 3, -26, 1), (-6, -14, .5))], 2), x) for x in (w0, w1)], GLOSS, H @ SIDEWAYS)
    a0, a1, b0, b1 = d.at(375, 612), d.at(1145, 153), d.at(397, 580), d.at(1122, 183); o, i_ = [Vector((*q, .02)) for q in ((a0[0], a0[1]), (a1[0], a0[1]), (a1[0], a1[1]), (a0[0], a1[1]))], [Vector((*q, -1.5)) for q in ((b0[0], b0[1]), (b1[0], b0[1]), (b1[0], b1[1]), (b0[0], b1[1]))]
    # the frame lies on the housing: a raised edge round a sunken pane
    lip = [Vector((q.x, q.y, .55)) for q in o]; flat = [Vector((q.x, q.y, .10)) for q in i_]
    for j in range(4): n = (j + 1) % 4; d.g.face([H @ v for v in (o[j], o[n], lip[n], lip[j])], GLOSS); d.g.face([H @ v for v in (lip[j], lip[n], flat[n], flat[j])], real('cdj_bezel', (.013, .013, .014), .28, smudge=.05))
    pane = Geo(); pane.face([H @ Vector((q.x, q.y, .12)) for q in flat], PANE); put(name + '_pane', pane, Matrix(), root); S_ = Panel(K, (760, 612), H @ Matrix.Translation((0, 0, .14)), q_); screen(name, S_, root, title, number, remain, seed)
    e = Panel(K, (760, 612), H, q_)
    for x0, x1, t in ((437, 575, 'BROWSE'), (605, 744, 'TAG LIST'), (777, 914, 'INFO'), (945, 1084, 'MENU')): lamp(e, x0, 86, x1, 119, t, GREEN_L, cap=2.5)
    for y, t, m in ((102, 'rekordbox', WHITE_L), (173, 'LINK', BLUE_L), (244, 'USB', GREEN_L), (314, 'SD', GREEN_L), (384, 'DISC', GREEN_L)): lamp(e, 261, y - 16, 328, y + 16, t, m, cap=2.3 if t != 'rekordbox' else 1.75)
    for a, b in ((126, 145), (197, 216), (268, 286), (338, 356)): d.line((294, a), (294, b), w=.2)
    for x, y, t in ((510, 66, 'SEARCH'), (850, 66, 'LINK INFO'), (1022, 66, 'UTILITY')): d.text(x, y, t, 2.5); d.line((x - 11 * len(t) / 1.9 - 12, y), (x - 11 * len(t) / 1.9, y), w=.7)
    d.text(1236, 74, 'rekordbox', 2.6, INK); d.text(1183, 137, 'BACK', 2.1); d.text(1253, 125, 'TAG TRACK', 2.0); d.text(1253, 137, '/ REMOVE', 2.0); d.text(1190, 478, 'TRACK FILTER', 1.75); d.text(1190, 490, 'EDIT', 1.75); d.text(1265, 478, 'SHORT', 1.9); d.text(1265, 490, 'CUT', 1.9); d.text(1225, 574, 'MP3/AAC/WAV', 2.6); d.text(1225, 591, 'AIFF/FLAC/ALAC', 2.6)
    d.text(249, 476, 'TIME', 2.1); d.text(249, 489, 'MODE', 2.1); d.text(343, 476, 'AUTO', 2.1); d.text(343, 489, 'CUE', 2.1); round_button(d, 296, 479, 3.4, h=1.2); d.text(295, 594, 'QUANTIZE', 2.2); round_button(d, 295, 563, 3.4, RED_L, 1.2, 4.0)
    # browse: four keys behind a rotary with a lit collar
    d.box(1158, 160, 1296, 456, 0, 1.0, SOFTB, 2, .5, 3); [d.line(a, b, w=.35, m=GAP, z=1.03) for a, b in (((1227, 160), (1227, 456)), ((1158, 308), (1296, 308)))]
    d.turned(1225, 308, [(22.8, -8), (22.8, 1.6), (21.6, 2.9), (14.4, 3.3), (14.2, 1.6)], real('cdj_collar', (.05, .05, .052), .22, 1, smudge=.05), 64); e.turned(1225, 308, [(14.2, 1.7), (14.0, 2.0), (12.9, 2.1)], WHITE_L, 48)
    b = Geo(); knob(b, 0, 0, 10.6, 12.5, DARKM, n=16, depth=.5, line=None, taper=.93, cap=SPUN); put(name + '_browse', b, d.T(1225, 308, 0), root)
    # left wing
    p.box(23, 112, 125, 203, 0, 1.0, SOFTB, 1, .3); L.frame(26, 115, 122, 200, .8, WHITE_L, 1.03, 1); p.box(34, 122, 114, 189, 1.0, 1.7, SIDE, .6, .3); p.text(163, 169, 'USB', 2.3); p.text(163, 186, 'STOP', 2.3); p.line((156, 154), (169, 154), w=.7); p.frame(154, 113, 173, 126, .3, INK, .04, .2); p.line((148, 130), (179, 130), w=.4); round_button(p, 162, 222, 3.6, collar=4.9); p.text(74, 218, '5V  2.1A', 1.7)
    p.box(27, 293, 193, 388, 0, .7, SOFTB, .8, .3); p.box(35, 300, 185, 366, .7, 1.2, GLOSS, .5, .2); L.fill(56, 374, 166, 382, WHITE_L, .74); p.text(129, 412, 'SD', 2.3)
    p.text(111, 480, 'HOT CUE', 2.6)
    for i, (y, m) in enumerate(((522, RED_L), (641, CYAN_L), (760, YELLOW_L), (878, BLUE_L))):
        p.box(54, y - 31, 165, y + 31, .02, .15, GAP, .9, .05); p.box(58, y - 27, 161, y + 27, 0, 2.2, SOFTB, .8, .5); L.frame(66, y - 20, 152, y + 20, .5, m, 2.24, .5); p.text(41, y, 'ABCD'[i], 2.4); p.text(178, y, 'EFGH'[i], 2.4)
        for x in (41, 178): p.line((x, y + 32), (x, y + 87 if i < 3 else y + 50), w=.2)
    p.text(119, 953, 'CALL / DELETE', 1.9)
    for x in (47, 171): round_button(p, x, 995, 3.6, BLUE_L, 1.3, 4.7)
    p.box(93, 977, 126, 1013, 0, 1.4, GLOSS, .8, .3); p.text(110, 1038, 'BANK', 2.3); p.line((41, 1030), (41, 1037), (76, 1037), w=.2); p.line((178, 1030), (178, 1037), (144, 1037), w=.2)
    p.text(111, 1076, 'DIRECTION', 2.4); p.box(43, 1092, 124, 1183, .02, .12, GAP, .6, .05); p.box(58, 1112, 109, 1163, 0, 1.6, SOFTB, .6, .4); g.rings([(rrect(9.4, 3.6, .7, 2), 1.6), (rrect(8.4, 2.6, .7, 2), 8.2), (rrect(7.4, 1.8, .6, 2), 8.8)], SOFTB, p.T(82, 1137), False); p.text(173, 1099, 'SLIP', 2.2); p.text(173, 1114, 'REV', 2.2); p.text(173, 1138, 'FWD', 2.2); p.box(146, 1158, 198, 1182, 0, .3, real('cdj_rev', (.22, .012, .010), .4), .4, .1); p.text(172, 1170, 'REV', 2.3, INK_DARK, z=.34)
    for y, t in ((1312, 'TRACK SEARCH'), (1440, 'SEARCH')):
        p.text(111, y - 54, t, 2.5); p.frame(24, y - 39, 197, y + 39, .2, INK_GREY, .04, 8, 8)
        for x, s in ((62, -1), (157, 1)):
            p.turned(x, y, [(7.6, .02), (7.6, .9), (7.1, 1.2), (6.9, 1.2)], SOFTB, 40); disc(g, 6.8, SPUN_D, p.T(x, y, 1.9), 40, .5); p.turned(x, y, [(6.9, 1), (6.8, 1.9)], DARKM, 40); [L.tri(x + s * o_, y, 2.2, 2.4, AMBER_L, s, 2.5) for o_ in (-5, 5)]
            if t[0] == 'T': L.fill(x + s * 11 - 1, y - 6, x + s * 11 + 1, y + 6, AMBER_L, 2.5)
    p.text(109, 1741, 'PLAY/PAUSE', 2.5)
    for y, m, nm in ((1622, CUE_L, 'cue'), (1840, PLAY_L, 'play')):
        p.turned(109, y, [(18.0, .02), (18.0, .6), (17.7, .8)], GAP, 64); r = Geo(); r.turned([(17.6, .7), (17.5, 1.5), (16.9, 2.1), (15.1, 2.5), (14.6, 2.4)], m, Matrix(), 72, False, False); put(f'{name}_{nm}_ring', r, p.T(109, y), root)
        b = Geo(); b.turned([(14.5, 1.6), (14.5, 3.5), (14.0, 4.1), (13.6, 4.1)], CHROME_, Matrix(), 72, False, False); put(f'{name}_{nm}_edge', b, p.T(109, y), root, spin=True); b = Geo(); disc(b, 13.6, SPUN, Matrix.Translation((0, 0, 4.1)), 72, .7, 6); put(f'{name}_{nm}_face', b, p.T(109, y), root, spin=True)
    p.text(108, 1622, 'CUE', 3.6, INK_DARK, z=3.55); p.tri(93, 1840, 3.0, 3.0, INK_DARK, 1, 3.55); p.line((101, 1849), (111, 1831), w=.35, m=INK_DARK, z=3.55); [p.fill(x, 1833, x + 5, 1847, INK_DARK, 3.55) for x in (116, 125)]
    # middle: loops and memory
    p.text(280, 684, 'IN/CUE', 2.5); p.text(401, 684, 'OUT', 2.5); p.text(545, 684, 'RELOOP/EXIT', 2.5); p.text(476, 714, 'LOOP', 2.4); [p.line((a, 737), (b, 737), w=.25) for a, b in ((328, 352), (449, 499), (1011, 1043), (1099, 1132), (1214, 1232))]
    for x in (280, 401): p.turned(x, 737, [(9.0, -.1), (9.0, .9), (8.4, 1.3), (7.3, 1.3), (7.2, .4)], SOFTB, 48); L.turned(x, 737, [(7.0, .3), (6.9, 1.7), (6.2, 2.3), (3, 2.6)], lit('loop', (1, .26, 0), .8), 40)
    for x, w, t in ((280, 82, 'IN ADJUST'), (401, 95, 'OUT ADJUST'), (279, 103, 'LOOP CUTTER')): y = 895 if t[0] == 'L' else 793; p.fill(x - w / 2, y - 9, x + w / 2, y + 9, INK_GREY, -.15, 1); p.text(x, y, t, 2.0, INK_DARK, z=-.12)
    round_button(p, 546, 737, 4.6, AMBER_L, 1.4, 8.2, lamp_r=1.5); p.text(279, 820, '4/8 BEAT', 2.3); round_button(p, 280, 856, 4.6, h=1.6, collar=5.6); p.text(280, 916, 'SLIP', 2.4); round_button(p, 280, 948, 4.4, RED_L, 1.4)
    p.text(1028, 689, 'CUE/LOOP', 2.4); p.text(1028, 714, 'CALL', 2.4); p.text(1171, 689, 'DELETE', 2.4); p.text(1258, 689, 'MEMORY', 2.4); [(round_button(p, x, 737, 4.4), L.tri(x, 737, 2.0, 2.3, AMBER_L, s, 1.6)) for x, s in ((985, -1), (1070, 1))]; round_button(p, 1172, 737, 4.6, collar=6.8); round_button(p, 1258, 737, 4.4); p.text(982, 774, '1/2X', 2.0); p.fill(1006, 765, 1052, 783, INK_GREY, -.15, .5); p.text(1029, 774, 'LOOP', 2.0, INK_DARK, z=-.12); p.text(1070, 774, '2X', 2.0)
    p.text(1190, 806, 'JOG ADJUST', 2.5); knob(g, *p.at(1192, 867), 7.0, 10, SOFTB, 0, 0, 18, .35, cap=SPUN_D, line_w=.7); p.scale(1192, 867, 9.4, n=11); p.text(1143, 910, 'LIGHT', 1.6); p.text(1239, 910, 'HEAVY', 1.6)
    round_button(p, 1258, 1561, 4.4, collar=5.9); p.text(1256, 1607, 'TEMPO', 2.3); p.text(1256, 1622, 'RESET', 2.3)
    for s, t in ((-1, 'REV'), (1, 'FWD')): x = 760 + s * 379; p.text(x, 1710, t, 2.6); p.text(x, 1690, '-' if s < 0 else '+', 3.0); c = ell(0, 0, 113.5, 113.5, 220 if s < 0 else 320, 233.5 if s < 0 else 306.5, 12); pen(k, c, .16, INK, p.T(760, 1282, -.15), w1=1.5)
    # right wing
    p.text(1408, 143, 'STANDBY', 2.0); p.dot(1410, 158, .7, RED); p.text(1408, 189, 'DISC EJECT', 2.5); round_button(p, 1410, 258, 7.4, h=1.8, collar=11.4); L.tri(1410, 254, .1, .1, GREEN_L, 1, 2.0); L.ink.face([L.T(1410, 258, 2.02) @ Vector(q) for q in ((-1.9, -.1, 0), (1.9, -.1, 0), (0, 1.9, 0))], GREEN_L); L.fill(1401, 262, 1419, 266, GREEN_L, 2.0)
    p.text(1408, 471, 'VINYL', 2.5); p.text(1408, 488, 'SPEED ADJUST', 2.5); p.text(1408, 517, 'TOUCH/BRAKE', 2.0); p.text(1408, 648, 'RELEASE/START', 2.0)
    for y, a in ((572, -152), (703, -152)): knob(g, *p.at(1410, y), 6.9, 13, SOFTB, 0, a, 14, .5, skirt=7.6); p.scale(1410, y, 9.6, size=.01, dots=False)
    p.line((1358, 614), (1371, 614), (1371, 630), (1386, 630), w=.3); p.line((1430, 614), (1442, 614), (1457, 630), (1466, 630), w=.3); p.line((1356, 761), (1370, 761), (1370, 745), (1384, 745), w=.3); p.line((1428, 761), (1437, 761), (1452, 745), (1464, 745), w=.3)
    p.box(1319, 788, 1502, 871, 0, .5, GAP, 1.4, .2); p.box(1330, 800, 1391, 824, 0, .9, BLUE_L, .3, .1); p.text(1360, 812, 'VINYL', 2.5, INK_DARK, z=.95); p.box(1330, 836, 1391, 860, 0, .9, real('cdj_cdj', (.12, .19, .03), .4), .3, .1); p.text(1360, 848, 'CDJ', 2.5, INK_DARK, z=.95); p.box(1412, 801, 1482, 858, 0, 1.9, GLOSS, .8, .4); p.text(1447, 822, 'JOG', 2.4, INK_GREY, z=1.94); p.text(1447, 838, 'MODE', 2.4, INK_GREY, z=1.94)
    p.text(1412, 906, 'BEAT SYNC', 2.5); p.text(1424, 930, 'INST. DOUBLES', 2.2); p.frame(1325, 942, 1498, 1024, .2, INK_GREY, .04, 8.5, 8)
    for x, m, t in ((1362, WHITE_L, 'SYNC'), (1457, AMBER_L, 'MASTER')): p.turned(x, 984, [(7.8, .02), (7.8, .9), (7.2, 1.2)], SOFTB, 40); disc(g, 6.8, SPUN_D, p.T(x, 984, 1.9), 40, .3); p.turned(x, 984, [(6.9, 1), (6.8, 1.9)], DARKM, 40); L.fill(x - 25, 973, x + 25, 994, m, 1.95, .5); p.text(x, 984, t, 2.0, INK_DARK, z=1.99)
    p.text(1409, 1042, 'TEMPO', 2.4); p.text(1406, 1060, '\u00b16/\u00b110/\u00b116/WIDE', 1.75); round_button(p, 1410, 1098, 3.4, collar=4.3); p.text(1409, 1158, 'MASTER', 2.4); p.text(1409, 1174, 'TEMPO', 2.4); round_button(p, 1410, 1211, 3.4, RED_L, collar=4.3)
    p.box(1358, 1265, 1461, 1859, .02, .35, SOFTB, 1.4, .15); p.box(1366, 1274, 1453, 1850, .1, .30, real('cdj_well', (.010, .010, .011), .5), 1, .02); p.fill(1405, 1310, 1415, 1814, GAP, .40, .3)
    for i in range(51):
        y = 1325 + i * 9.48; w = 17 if i % 5 == 0 else 13
        for a, b in ((1405 - w * 2.1, 1403), (1417, 1417 + w * 2.0)): p.line((a, y), (b, y), w=.24 if i % 5 else .34, m=INK_GREY if i % 5 else INK, z=.39)
        if i % 2 == 0: p.dot(1343, y, .22, INK, .04, 8)
    p.text(1343, 1325, '-', 2.4); p.text(1343, 1798, '+', 2.4); p.text(1343, 1562, '0', 2.3); L.fill(1314, 1558, 1332, 1566, GREEN_L, .06); p.text(1409, 1833, 'TEMPO', 2.6, z=.4)
    f = Geo(); f.rings([(rrect(17.6, 19.6, .8, 2), .6), (rrect(17.6, 19.6, .8, 2), 4.0), (rrect(16.8, 8.4, .8, 2), 8.6), (rrect(16.2, 7.6, .8, 2), 9.0)], SOFTB, Matrix(), False); f.slab(16.6, 1.1, 8.9, 9.1, INK, Matrix(), .1, .05, 1); put(name + '_tempo', f, p.T(1410, 1562), root)
    # the jog wheel
    J = p.T(760, 1282); s = Geo(); s.turned([(108.4, -.2), (108.4, 1.2), (107.9, 1.9), (103.9, 5.0), (103.4, 4.8), (103.2, 3.0)], CHROME_, Matrix(), 192, False, False); put(name + '_jog_edge', s, J, root, spin=True)
    turn = bpy.data.objects.new(name + '_jog', None); turn.parent = root; turn.matrix_local = Matrix.Translation(J.translation * MM); turn.rotation_euler.z = -math.radians(angle); COL.objects.link(turn); put(name + '_jog_rim', heights(0), Matrix(), turn, 50)
    s = Geo(); s.turned([(84.6, 11.1), (84.4, 12.2), (83.8, 12.5)], SOFTB, Matrix(), 160, False, False); s.turned([(82.9, 12.1), (40.2, 12.1)], DISC, Matrix(), 160, False, False); s.turned([(83.8, 12.5), (82.9, 12.1)], CHROME_, Matrix(), 160, False, False); [s.turned([(r + .10, 12.12), (r - .10, 12.12)], real('cdj_groove', (.020, .020, .021), .28, smudge=0), Matrix(), 160, False, False) for r in np.arange(43, 82, 1.5)]; put(name + '_jog_top', s, Matrix(), turn, 60)
    s = Geo(); s.turned([(83.75, 12.52), (83.2, 12.30), (82.6, 12.16)], JOG_L, Matrix(), 160, False, False); put(name + '_jog_ring', s, J, root)
    s = Geo(); s.turned([(40.2, 12.1), (39.8, 12.02)], CHROME_, Matrix(), 96, False, False); s.turned([(39.8, 12.0), (.01, 12.0)], PANE, Matrix(), 96, False, True); put(name + '_jog_window', s, J, root)
    s, a = Geo(), math.radians(48); dl, dr = lit('jogdots', (.85, .90, .92), .7), RED_L
    for i in range(120):
        t = 2 * math.pi * i / 120
        if abs((t - a + math.pi) % (2 * math.pi) - math.pi) < .13: continue
        for r in np.arange(12.6, 19.4, 1.12): u, v = Vector((math.cos(t), math.sin(t))), Vector((-math.sin(t), math.cos(t))); w = r * .019; s.face([Vector((*(u * (r + e * .42) + v * c * w), 12.05)) for e, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))], dl)
    for o_ in (-.05, .05): u = Vector((math.cos(a + o_), math.sin(a + o_))); meet(s, *(u * 9.6), *(u * 11.6), .5, dr, 12.05)
    for i in range(12): lens(s, 0, 0, 7.9, 7.9, 7.1, 7.1, i * 30 + 2, i * 30 + 27, dl, Matrix.Translation((0, 0, 12.05)), 4)
    s.face([Vector((*q, 12.05)) for q in circle(5.1, 40)], lit('jogmid', (.05, .18, .48), .9)); s.add(text('Vinyl', 2.0), T_W, Matrix.Translation((0, -1.0, 12.09))); put(name + '_jogdisplay', s, J, root)
    for q, nm in ((p, 'body'), (d, 'housing')): put(f'{name}_{nm}', q.g, Matrix(), root); put(f'{name}_print_{nm}', q.ink, Matrix(), root)
    put(name + '_keys', e.g, Matrix(), root); put(name + '_buttons', e.ink, Matrix(), root); put(name + '_lamps', L.ink, Matrix(), root); put(name + '_domes', L.g, Matrix(), root)
    root.matrix_world = M; return root

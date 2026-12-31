"""The pictures of STOLEY-01.
  python ~/Projects/stoley-tools/ah-blender.py art/studio/stoley01/shoot.py -- .review/stoley01 [--draft] [--export] SHOT...
SHOT: hero-alu hero-alu-night front three-quarter side top wire detail back count, beside (joins original and export), finish-alu finish-charcoal finish (joins those two)
--export takes the instrument from art/studio/export/stoley01.glb in place of model.py"""
from stage import *
import model, glb, screen

args = sys.argv[sys.argv.index('--') + 1:]; OUT = args.pop(0) if args else '.'; DRAFT = '--draft' in args; EXPORT = '--export' in args; args = [a for a in args if a not in ('--draft', '--export')]; os.makedirs(OUT, exist_ok=True)
FINISH = 'alu'                                                                     # the finish this module's owner chose
HERO = dict(loc=(-.50, -.68, .47), target=(-.011, -.012, .022), lens=63.5, fstop=16, focus=(-.06, -.08, .04))

def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)

def table():
    """Walnut top, .1 m thick air behind it, plain plaster far away."""
    m = bpy.data.materials.new('walnut'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; T = {}
    for k, f in (('d', 'diffuse'), ('a', 'arm'), ('n', 'nor_gl')): T[k] = nt.nodes.new('ShaderNodeTexImage'); T[k].image = img(f'{C}tex/walnut_veneer/{f}.jpg', k != 'd')
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (1.75, 1.95, 1.75, 1); ga = nt.nodes.new('ShaderNodeGamma'); ga.inputs[1].default_value = 1.75; nt.links.new(T['d'].outputs[0], ga.inputs[0]); nt.links.new(ga.outputs[0], mx.inputs[6]); b.inputs['Coat Weight'].default_value = .35; b.inputs['Coat Roughness'].default_value = .16; nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T['a'].outputs[0], s.inputs[0]); r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = .22; r.inputs['To Max'].default_value = .62; nt.links.new(s.outputs[1], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Roughness'])
    n = nt.nodes.new('ShaderNodeNormalMap'); n.inputs[0].default_value = .5; nt.links.new(T['n'].outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs['Normal'])
    box('table', (2.6, 1.9, .04), (.15, .50, -.02), m, .004, 3, scale=.95, grain='x', offs=(.13, .37)); w = plain('plaster', (.50, .47, .43), .9); box('wall', (6, .02, 3), (0, 1.7, .6), w, 0, scale=None)

def cables():
    """Two leads out of the back, so that it is in use."""
    m = plain('lead', (.012, .012, .012), .45); s = plain('plug', (.02, .02, .02), .35)
    for x, pts in ((-.110, [(0, .175, .040), (0, .22, .036), (.02, .27, .006), (.10, .33, .004), (.26, .37, .004), (.55, .40, .004), (.95, .46, .004)]), (-.080, [(0, .175, .040), (0, .21, .037), (.01, .25, .006), (.06, .30, .004), (.22, .33, .004), (.55, .345, .004), (.95, .40, .004)])):
        pts = [(x + a, b, c) for a, b, c in pts]; tube('lead', pts, .0030, m, res=8); lathe('plug', [(0, 0), (.0052, 0), (.0056, .002), (.0056, .024), (.0042, .030), (.0034, .044), (0, .044)], (x, .1355, .040), s, 28, rot=(-math.pi / 2, 0, 0))

def day(side=1):
    """side -1: the window on the right, for a camera on the right."""
    world((.90, .94, 1), .30); area('window', (-1.25 * side, .75, 1.05), (0, 0, 0), (1.2, 1.4), 30, (1, .94, .86)); area('bounce', (1.3 * side, -.9, .8), (0, 0, 0), (1.4, 1.2), 3.2, (1, .92, .82)); area('ceiling', (.55, 1.15, .95), (.05, 0, .03), (1.6, .7), 9, (1, .95, .89))
def night():
    # a bar-shaped task lamp, front right: from there the rounded edge of each step sends a thin line of light to the camera
    world((.35, .45, .75), .018); area('task', (.46, -.40, .60), (.02, -.02, .03), (.40, .05), 5.2, (1, .66, .38)); area('screen', (.35, 1.1, .70), (.1, 0, .03), (1.3, .9), 3.4, (.80, .84, 1)); area('room', (-1.0, -.7, .8), (0, 0, 0), (1.0, 1.0), .8, (1, .72, .48))

PLAYED = dict(playing=4, pressed=[(3, 3)])
def instrument(f=FINISH, **k):
    k = {**PLAYED, **k}
    if not EXPORT: return model.build(f, **k)
    r = glb.load(); glb.state(r, **k); glb.screen_image(screen.draw(f'{bpy.app.tempdir}/screen.png', step=k['playing'])); return r

def hero(name, light_, f=FINISH, w=1440, h=900, exposure=0, **k):
    clear(); instrument(f, **k); table(); cables(); light_(); scene.render.resolution_x, scene.render.resolution_y = w, h; cam = camera(**HERO); q = 40 if DRAFT else 200
    if name == 'f': cam.data.dof.use_dof = False; caption(cam, [('CHARCOAL' if f == 'charcoal' else 'ALUMINIUM', 1.2, 'expanded'), ('Powder coat, bright edges. Chosen.' if f == 'charcoal' else 'Brushed metal, cream pads.', .8, 'text')], x=.10, y=-.93, color=(.80, .72, .60))
    return lambda path: render(path, w, h, q, 60 if DRAFT else 200 if name.startswith('hero') else 100, exposure=exposure)

def note(s, x, y, z, cap=5, align='CENTER', m=None, rot=None, font='text'):
    me = text(s, cap, font, align, 5); me.transform(Matrix.Scale(MM, 4)); me.materials.append(m or plain('note', (.03, .03, .03), 1, 1)); o = node('note', me, Matrix.Translation((x, y, z)) @ (rot or Matrix()), None); o.visible_shadow = o.visible_glossy = o.visible_diffuse = False; return o
def rule(a, b, m, t=.5, flat='z'):
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); n = d.cross(Vector((0, 0, 1) if flat == 'z' else (1, 0, 0))) * t / 2; g = Geo(); g.face([a - n, b - n, b + n, a + n], m); o = node('rule', g.mesh('rule', uv=0), Matrix(), None); o.visible_shadow = o.visible_glossy = o.visible_diffuse = False

def even(): world((1, 1, 1), .55); area('soft', (-.7, .6, 1.4), (0, 0, 0), (1.4, 1.4), 14); area('soft2', (.9, -.8, 1.2), (0, 0, 0), (1.4, 1.4), 5)

def top():
    """From straight above, every control named with its node."""
    clear(); instrument(pressed=[], playing=None); even(); g = Geo(); g.face([Vector(p) for p in ((-900, -900, -1), (900, -900, -1), (900, 900, -1), (-900, 900, -1))], plain('paper', (.80, .79, .76), .95)); node('paper', g.mesh('paper', uv=0), Matrix(), None); K = plain('k', (.05, .05, .05), 1, 1); R = plain('r', (.55, .04, .02), 1, 1); Z = 90
    def call(s, node_, x, y, tx, ty, side): rule((x, y, Z), (tx, ty, Z), R, .55); a = {'l': 'RIGHT', 'r': 'LEFT', 't': 'CENTER', 'b': 'CENTER'}[side]; dx = {'l': -3, 'r': 3}.get(side, 0); y0 = ty + {'t': 9, 'b': -8}.get(side, .8); note(s, tx + dx, y0, Z, 4.6, a, K, font='expanded'); note(node_, tx + dx, y0 - 6.2, Z, 4.4, a, K)
    P_ = lambda f, x, y: (model.on(f, x, y).translation.x, model.on(f, x, y).translation.y)
    for k, n in enumerate(model.TRACKS): x, y = P_(k, model.LEFT + 1, 15.5); call(f'Track {k}: {n}', f'pad_{k}_00 to pad_{k}_15', x - 2, y, -240, y, 'l')
    x, y = P_(3, model.KNOB_X, 15.5); call('Track level', 'knob_track_0 to _3', x - 6, y - 6, -240, y - 27, 'l'); x, y = P_(0, model.MUTE_X, 15.5); rule((x + 4, y + 3, Z), (x + 14, y + 12, Z), R, .55); call('Mute', 'mute_0 to _3', x + 14, y + 12, x + 14, 172, 't')
    x, y = P_('panel', model.BAR[3], 32.5); call('Display', 'display', x + 36, y, 240, y, 'r'); x, y = P_(0, (model.X[3] + model.X[4]) / 2, 24); call('Steps 1 to 16, in fours', 'pad_track_step', x, y, x, 172, 't')
    x, y = P_('deck', -180, 18); call('Play', 'transport_play', x, y, x, -172, 'b'); x, y = P_('deck', -130.5, 18); call('Stop', 'transport_stop', x, y, x + 4, -172, 'b')
    for n, x, r, q in model.KNOBS: a, b = P_('deck', x, 3.5); call(n.capitalize(), 'knob_' + n.lower(), a, b, a, -172, 'b')
    scene.render.resolution_x, scene.render.resolution_y = 2400, 1700; camera((-.018, 0, 2), (-.018, 0, 0), ortho=.67); return lambda p: render(p, 2400, 1700, 32 if DRAFT else 96, 50 if DRAFT else 100, 'AgX - Base Contrast')

def side():
    """The profile, seen from the right, with sizes."""
    clear(); instrument(pressed=[], playing=None); even(); K = plain('k', (.62, .58, .50), 1, 1); R = plain('r', (.80, .30, .04), 1, 1); V = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))); g = Geo(); g.face([Vector(p) for p in ((-260, -500, -500), (-260, 500, -500), (-260, 500, 500), (-260, -500, 500))], plain('paper', (.045, .044, .042), .95)); node('paper', g.mesh('paper', uv=0), Matrix(), None)
    q = 230; say = lambda s, y, z, cap=5, a='CENTER', f='text': note(s, q, y, z, cap, a, K, V, f)
    def dim(a, b, s, off, up=False):
        if up: rule((q, off, a), (q, off, b), R, .5, 'x'); [rule((q, off - 2.5, z), (q, off + 2.5, z), R, .5, 'x') for z in (a, b)]; say(s, off + (4 if off > 0 else -4), (a + b) / 2 - 2, 5, 'LEFT' if off > 0 else 'RIGHT')
        else: rule((q, a, off), (q, b, off), R, .5, 'x'); [rule((q, y, off - 2.5), (q, y, off + 2.5), R, .5, 'x') for y in (a, b)]; say(s, (a + b) / 2, off - 8 if off < 40 else off + 4)
    rule((q, -170, 0), (q, 170, 0), K, .35, 'x'); dim(-145, 145, '290 mm', -14); dim(0, 75, '75 mm', 160, True); dim(0, model.F['deck'].translation.z + 1, f"{model.F['deck'].translation.z + 1:.1f} mm", -158, True)
    y = [model.F[k].translation.y for k in (3, 2, 1, 0)]; dim(y[0], y[1], f'{model.TREAD} mm', 92); say('each step, 5° to the player', (y[0] + y[1]) / 2, 107, 4); z = model.F[0].translation.z; say(f'{model.RISE} mm riser', -12, 73, 4); rule((q, -8, 71), (q, 13, 56), R, .4, 'x'); rule((q, 58, 90), (q, 68, 67), R, .4, 'x'); say(f"display {math.degrees(model.F['panel'].to_euler().x):.0f}°", 58, 92, 4)
    say('STOLEY-01 from the right. 440 mm wide', -145, 128, 7, 'LEFT', 'expanded'); scene.render.resolution_x, scene.render.resolution_y = 2000, 1000; camera((2, 0, .050), (0, 0, .050), ortho=.42); return lambda p: render(p, 2000, 1000, 32 if DRAFT else 96, 50 if DRAFT else 100, 'AgX - Base Contrast')

def wire():
    """Real edges of the mesh over plain clay."""
    clear(); root = instrument(pressed=[], playing=None); clay = plain('clay', (.55, .54, .52), .8); nt = clay.node_tree; w = nt.nodes.new('ShaderNodeWireframe'); w.use_pixel_size = True; w.inputs[0].default_value = .9 if not DRAFT else .5; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (.55, .54, .52, 1); mx.inputs[7].default_value = (.02, .03, .05, 1); nt.links.new(w.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], nt.nodes['Principled BSDF'].inputs['Base Color'])
    for o in model.everything(root):
        if o.name in ('logo', 'display_demo', 'lettering'): o.hide_render = True
        for q in o.material_slots: q.material = clay
    even(); scene.render.resolution_x, scene.render.resolution_y = 2400, 1500; cam = camera((-.46, -.60, .42), (0, -.005, .02), 62); n = model.tris(model.everything(root)); caption(cam, [(f'{n:,} triangles', 1.3, 'expanded'), ('Lettering is hidden here and counted.', .8, 'text')], y=.74, size=.035)
    return lambda p: render(p, 2400, 1500, 32 if DRAFT else 128, 50 if DRAFT else 100, 'AgX - Base Contrast')

def view(loc, target, lens, side=1, w=1440, h=900):
    clear(); instrument(); table(); day(side); scene.render.resolution_x, scene.render.resolution_y = w, h; camera(loc, target, lens, 16)
    return lambda p: render(p, w, h, 40 if DRAFT else 200, 60 if DRAFT else 150)

def detail():
    clear(); instrument(); table(); day(); scene.render.resolution_x, scene.render.resolution_y = 1440, 900; f = model.on(1, -122, 15.5).translation * MM
    camera((-.238, -.162, .176), f + Vector((-.026, .004, 0)), 46, 16, f); return lambda p: render(p, 1440, 900, 40 if DRAFT else 220, 60 if DRAFT else 150)

def back():
    clear(); instrument(); table(); day(); area('behind', (.6, 1.1, .8), (0, 0, 0), (1, 1), 12); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith('wall')]; scene.render.resolution_x, scene.render.resolution_y = 1440, 900; camera((.36, .62, .26), (0, .1, .03), 60, 16, (0, .133, .04)); return lambda p: render(p, 1440, 900, 40 if DRAFT else 120, 60 if DRAFT else 100)

SHOTS = {'hero-alu': lambda: hero('hero', day, 'alu'), 'hero-alu-night': lambda: hero('hero-night', night, 'alu', exposure=.35), 'hero': lambda: hero('hero', day), 'hero-night': lambda: hero('hero-night', night, exposure=.35), 'finish-alu': lambda: hero('f', day, 'alu', 1200, 900), 'finish-charcoal': lambda: hero('f', day, 'charcoal', 1200, 900), 'front': lambda: view((0, -1.05, .42), (0, -.004, .030), 78), 'three-quarter': lambda: view((.56, -.66, .40), (.006, -.012, .024), 58, -1), 'top': top, 'side': side, 'wire': wire, 'detail': detail, 'back': back}
for s in args if __name__ == '__main__' else ():
    if s == 'count':
        clear(); r = instrument(); all_ = model.everything(r); print('TRIANGLES', model.tris(all_), 'objects', len(all_), 'meshes', len({o.data.name for o in all_ if o.type == 'MESH'}))
        by = {}
        for o in all_:
            if o.type == 'MESH': k = o.name.rstrip('0123456789_'); by[k] = by.get(k, 0) + model.tris([o])
        print(by); lo = [min((o.matrix_world @ Vector(c))[i] for o in all_ if o.type == 'MESH' for c in o.bound_box) for i in range(3)]; hi = [max((o.matrix_world @ Vector(c))[i] for o in all_ if o.type == 'MESH' for c in o.bound_box) for i in range(3)]; print('BOX mm', [round(v * 1000, 2) for v in lo], [round(v * 1000, 2) for v in hi]); continue
    if s == 'finish': sheet([f'{OUT}/finish-alu.png', f'{OUT}/finish-charcoal.png'], f'{OUT}/finish.jpg', 2); continue
    if s == 'beside': d = 'draft-' if DRAFT else ''; sheet([f'{OUT}/{d}{x}{n}.png' for n in ('hero-alu-night', 'hero-alu') for x in ('', 'export-')], f'{OUT}/{d}original-beside-export.jpg', 2, not DRAFT); continue
    SHOTS[s]()(f'{OUT}/{"draft-" if DRAFT else ""}{"export-" if EXPORT else ""}{s}.png')
